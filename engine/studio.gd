extends Node2D

const BG = Color("0c1017")
const PANEL = Color("131923")
const HAIR = Color("273040")
const FG = Color("edf2fc")
const DIM = Color("97a5bb")
const GREEN = Color("6de6c9")
const AMBER = Color("ffc067")
const FRAME = Rect2(231,108,378,672)
const TRACK = Rect2(129,850,622,6)
var dialog
var library=preload("res://engine/library.gd").new()
var board=preload("res://engine/creative_board.gd").new()
var chooser = OptionButton.new()
var host
var catalog
var font = SystemFont.new()
var stage = SubViewport.new()
var canvas = TextureRect.new()
var arcade
var pkg
var sim
var view
var playing = false
var dragging = false
var mode = 0
var time = 0.0
var cursor = 0
var snap
var chosen
var offset = 0
var tab = 0
var asset = 0
var assets = []
var audition=AudioStreamPlayer.new()
var sound_data={}
var sheets = {}
var compare = []
var frame_time = 0.0
var revision = 0
var mouse = Vector2.ZERO
var rate = 1.0
var selection_box = ReferenceRect.new()

func _ready():
	get_window().content_scale_size = Vector2i(1440,900)
	get_window().title = "AGE Studio  •  1.1.0"
	font.font_names = preload("res://engine/runtime_path.gd").fonts()
	stage.size = Vector2i(540,960)
	stage.disable_3d = true
	stage.gui_disable_input = true
	add_child(stage)
	canvas.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	canvas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas.texture = stage.get_texture()
	canvas.position = FRAME.position
	canvas.size = FRAME.size
	add_child(canvas)
	selection_box.editor_only = false
	selection_box.border_color = GREEN
	selection_box.border_width = 2
	selection_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(selection_box)
	add_child(audition)
	chooser.position=Vector2(26,88)
	chooser.size=Vector2(184,43)
	chooser.add_theme_font_override("font",font)
	chooser.add_theme_font_size_override("font_size",16)
	chooser.get_popup().add_theme_font_override("font",font)
	chooser.get_popup().add_theme_font_size_override("font_size",18)
	chooser.fit_to_longest_item=false
	chooser.focus_mode=Control.FOCUS_NONE
	for item in catalog.games:
		chooser.add_item(item.game.title)
	chooser.item_selected.connect(change_project)
	add_child(chooser)
	board.font_ui=font
	board.hide()
	add_child(board)
	dialog = preload("res://engine/dialog.gd").new()
	dialog.studio = self
	add_child(dialog)
	library.studio=self
	library.hide()
	add_child(library)
	switch_game(int(catalog.selected),int(catalog.ms))
	var args = OS.get_cmdline_user_args()
	if args.size()>2:
		if args.size()>3:
			set_mode(int(args[3]))
		await get_tree().process_frame
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		get_tree().quit(get_viewport().get_texture().get_image().save_png(args[2]))

func change_project(index):
	if dialog.ticket or dialog.pending or dialog.creating:
		chooser.select(int(catalog.selected))
		return
	switch_game(index)
	dialog.show_chat(true)

func switch_game(index,stamp=-1,keep_chat=false):
	chooser.show()
	chooser.select(int(index))
	stop_live()
	catalog.selected = index
	pkg = catalog.games[index]
	audition.stop()
	sound_data.clear()
	sheets.clear()
	asset=0
	assets = catalog.sprites.keys()+catalog.textures
	if pkg.game.template=="agent":
		assets=pkg.game.media.sprites.keys()
		for key in pkg.game.media.sounds:
			assets.append("♫ "+key)
	if not keep_chat:
		dialog.reset()
	chosen = null
	offset = 0
	mode = 0
	playing = false
	compare.clear()
	canvas.show()
	if is_instance_valid(view):
		view.free()
	view = host.REGISTRY[pkg.game.template][1].new()
	stage.add_child(view)
	seek(stamp if stamp>=0 else int(pkg.replay.until*0.5),true)

func stop_live():
	if is_instance_valid(arcade):
		arcade.clear_game()
		arcade.free()
		arcade = null

func set_mode(index):
	if index==3 and not pkg.has("diff"):
		return
	stop_live()
	playing = false
	dragging = false
	audition.stop()
	mode = index
	chooser.visible=index!=2
	chosen = null
	offset = 0
	canvas.visible = mode<2
	view.visible = mode==0
	selection_box.hide()
	if mode==0:
		seek(time,true)
	elif mode==1:
		arcade = host.get_script().new()
		arcade.embedded = true
		stage.add_child(arcade)
		arcade.launch(pkg,"play",[])
		arcade.set_process_input(false)
		sim = arcade.world
		refresh()
	elif mode==3 and compare.is_empty():
		for tag in ["before","after"]:
			var path = "res://build/%s.%s.%d.png"%[pkg.game.id,tag,pkg.diff.ms]
			compare.append(ImageTexture.create_from_image(Image.load_from_file(ProjectSettings.globalize_path(path))))
	queue_redraw()

func seek(ms,reset=false):
	ms = clampi(int(ms),0,int(pkg.replay.until))
	if reset or ms<time:
		sim = host.REGISTRY[pkg.game.template][0].new(pkg.game)
		view.world = sim
		cursor = 0
	time = ms
	var inputs = pkg.replay.inputs
	while cursor<inputs.size() and inputs[cursor][0]<=ms:
		sim.advance(int(inputs[cursor][0]),inputs[cursor][1])
		cursor+=1
	sim.advance(ms)
	view.queue_redraw()
	refresh()

func refresh():
	snap = sim.snapshot()
	dialog.queue_redraw()
	chooser.disabled = dialog.creating or not dialog.ticket.is_empty() or not dialog.pending.is_empty()
	var index = selected_index()
	if index<0:
		index = -1 if snap.entities.is_empty() else 0
		chosen = null if index<0 else snap.entities[index].id
	offset = clampi(offset,0,maxi(0,snap.entities.size()-6))
	selection_box.hide()
	if mode==0 and index>=0:
		var p = locate(snap.entities[index])
		if p!=null:
			selection_box.position = FRAME.position+p*0.7-Vector2(21,21)
			selection_box.size = Vector2(42,42)
			selection_box.show()
	queue_redraw()

func selected_index():
	for i in snap.entities.size():
		if is_same(snap.entities[i].id,chosen):
			return i
	return -1

func locate(row):
	var c = row.components
	if pkg.game.template=="agent":
		return Vector2(c.x,c.y) if typeof(c.get("x")) in [TYPE_INT,TYPE_FLOAT] and typeof(c.get("y")) in [TYPE_INT,TYPE_FLOAT] else null
	if c.has("position"):
		return Vector2(c.position[0],c.position[1])
	if c.has("cell"):
		return view.center(c.cell)
	if c.has("lane"):
		if not c.has("due"):
			return Vector2(270+(c.lane-1)*170,730)
		var p = 1.0-(c.due-sim.now)/1500.0
		return Vector2(270+(c.lane-1)*(34+136*p*p),320+p*p*410)
	if row.id=="rival":
		return Vector2(270,340)
	if row.id=="player":
		return Vector2(93,701)
	return null

func choose_at(point):
	var best = 65.0
	for i in snap.entities.size():
		var pos = locate(snap.entities[i])
		if pos==null:
			continue
		var dist = pos.distance_to(point)
		if dist<best:
			best = dist
			chosen = snap.entities[i].id
			offset = maxi(0,i-2)
	tab = 0
	refresh()

func _process(delta):
	if mode==0 and playing:
		frame_time += delta*1000*rate
		if frame_time>=16:
			seek(time+floor(frame_time))
			frame_time -= floor(frame_time)
			if time>=pkg.replay.until or sim.result:
				playing=false
	elif mode==1:
		sim = arcade.world
		refresh()
	elif mode==2:
		queue_redraw()

func box(x,y,w,h,c):
	draw_rect(Rect2(x,y,w,h),c)

func text_at(x,y,t,size=16,color=FG,width=400):
	draw_string(font,Vector2(x,y),str(t),HORIZONTAL_ALIGNMENT_LEFT,width,size,color)

func button(x,y,w,h,t,on=false,enabled=true):
	var rect = Rect2(x,y,w,h)
	var color = GREEN if on else (HAIR.lightened(0.08) if rect.has_point(mouse) and enabled else HAIR)
	draw_rect(rect,color)
	draw_string(font,Vector2(x,y+h*0.5+6),t,HORIZONTAL_ALIGNMENT_CENTER,w,16,BG if on else (FG if enabled else Color("566074")))

func stamp(ms):
	return "%02d:%05.2f"%[int(ms/60000),fmod(ms/1000.0,60.0)]

func _draw():
	box(0,0,1440,900,BG)
	box(0,0,1440,72,PANEL)
	box(840,72,600,828,PANEL)
	box(0,71,1440,1,HAIR)
	for j in 3:
		box(25+j*10,27-j*4,7,21+j*4,GREEN)
	text_at(68,45,"AGE Studio",23)
	for i in 4:
		button(227+i*150,17,137,38,["场景回放","实时试玩","美术与音效","修改对比"][i],mode==i,i!=3 or pkg.has("diff"))
	if not dialog.chat:
		draw_set_transform(Vector2(-230,0))
		draw_inspector()
		draw_set_transform(Vector2.ZERO)
	if mode==2:
		draw_assets()
		return
	if mode==3:
		draw_compare()
		return
	for x in range(12,827,22):
		for y in range(93,800,22):
			box(x,y,2,2,Color("202732"))
	box(227,104,386,680,Color("374553"))
	text_at(30,166,pkg.game.template,15,DIM)
	text_at(30,191,"540 × 960",14,DIM)
	if mode<2:
		button(26,217,184,45,"创作中" if dialog.creating else "＋ 新建游戏",not dialog.creating and not dialog.ticket and not dialog.pending,not dialog.ticket and not dialog.pending)
		if not dialog.creating:
			button(26,275,184,43,"我的游戏")
		if pkg.game.template=="agent" and (not dialog.creating or dialog.draft):
			button(26,347,184,43,"无渲染试玩")
			button(26,401,184,43,"画面抽查")
			if not dialog.creating:
				button(26,455,184,43,"项目记忆")
				button(26,509,184,43,"导出美术与音效")
				button(26,563,184,43,"分享游戏")
	text_at(649,121,"项目   /   %02d"%catalog.games.size(),15,DIM)
	if catalog.skipped:
		text_at(649,153,"无效项目  %02d"%catalog.skipped.size(),14,AMBER)
	box(0,803,840,97,PANEL)
	draw_set_transform(Vector2(-252,0))
	if mode==0:
		button(291,826,70,46,"暂停" if playing else "播放",true)
		box(381,850,622,6,HAIR)
		var progress = time/maxf(1,pkg.replay.until)
		box(381,850,622*progress,6,GREEN)
		for item in pkg.replay.inputs:
			box(381+622*item[0]/maxf(1,pkg.replay.until),836,2,8,AMBER)
		draw_circle(Vector2(381+622*progress,853),7,GREEN)
		text_at(381,883,stamp(time)+"   /   "+stamp(pkg.replay.until),14,DIM)
		text_at(642,883,"方向键 ±100 ms     •     点击实体检查",14,DIM)
		button(1014,833,49,36,str(rate)+"×")
	else:
		text_at(300,853,"实时试玩    /    在画面中操作或使用游戏按键",17)
		text_at(300,881,"Esc 返回场景回放",14,DIM)
	draw_set_transform(Vector2.ZERO)


func display(value):
	if value is float:
		return "%.2f"%value
	if value is Array:
		var items = []
		for item in value:
			items.append(display(item))
		return "("+", ".join(items)+")"
	return str(value)

func draw_inspector():
	text_at(1100,115,"ECS 检查器",20)
	text_at(1550,115,stamp(snap.ms),15,GREEN)
	for i in 3:
		button(1100+i*182,136,174,35,["实体","事件","系统"][i],tab==i)
	if tab==0:
		text_at(1100,204,"实体   /   "+str(snap.entities.size()),15,DIM)
		text_at(1540,204,"滚轮浏览",14,DIM)
		for i in range(offset,mini(offset+6,snap.entities.size())):
			var row = snap.entities[i]
			var y = 218+(i-offset)*34
			var c = row.components
			if is_same(row.id,chosen):
				box(1095,y,540,32,Color("213636"))
			text_at(1105,y+22,"# "+str(row.id),15,GREEN if is_same(row.id,chosen) else FG,120)
			var kind = "enemy" if c.has("enemy") else ("projectile" if c.has("velocity") else ("object" if c.has("token") else "actor"))
			text_at(1440,y+22,kind,14,DIM)
		text_at(1100,457,"当前没有实体" if chosen==null else "组件    /    # "+str(chosen),16,GREEN)
		var idx = selected_index()
		if idx>=0:
			var row = snap.entities[idx].components
			var y = 490
			for key in row:
				text_at(1100,y,key,15,DIM,210)
				text_at(1330,y,display(row[key]),15,FG,300)
				y+=29
	elif tab==1:
		text_at(1100,207,"最近事件",16,DIM)
		for j in snap.events.size():
			var item = snap.events[snap.events.size()-1-j]
			var y = 246+j*38
			text_at(1100,y,stamp(item.ms),15,DIM)
			text_at(1210,y,item.kind,16,AMBER)
			if item.has("source"):
				text_at(1490,y,"#"+str(item.source),14,DIM)
	else:
		text_at(1100,207,"系统执行顺序",16,DIM)
		var agents=snap.get("agent_systems",[])
		var gap=23 if agents else 41
		for j in snap.systems.size():
			text_at(1100,237+j*gap,"%02d"%int(j+1),16,GREEN)
			text_at(1149,237+j*gap,snap.systems[j],16)
		if agents:
			var top=239+snap.systems.size()*gap
			text_at(1100,top,"自定义系统",14,AMBER)
			text_at(1288,top,"触发阶段",14,AMBER)
			text_at(1390,top,"写入字段",14,AMBER)
			text_at(1550,top,"次数",14,AMBER)
			text_at(1601,top,"末值",14,AMBER)
			for j in agents.size():
				var row=agents[j]
				var y=top+24+j*24
				text_at(1100,y,row.name,14,FG,172)
				text_at(1288,y,row.phase,14,DIM,94)
				text_at(1390,y,row.write,14,FG,154)
				text_at(1550,y,str(row.calls),14,GREEN,48)
				text_at(1601,y,str(row.get("value","–")),14,GREEN,40)
	box(1100,641,540,1,HAIR)
	text_at(1100,679,"对局状态",17)
	var field_index = 0
	for key in snap.state:
		if key=="ms" or snap.state[key] is Dictionary:
			continue
		var x=1100+275*(field_index%2)
		var y=716+int(field_index/2)*29
		text_at(x,y,key,15,DIM,154)
		var v = str(snap.state[key])
		text_at(x+157,y,v if v else "进行中",15,FG,102)
		field_index+=1

func draw_compare():
	for i in 2:
		text_at(43+i*388,169,["修改前","修改后"][i],18,GREEN if i else FG)
		draw_texture_rect(compare[i],Rect2(43+i*388,186,351,624),false)
	text_at(43,857,"同一回放时刻    /    "+stamp(pkg.diff.ms),17)
	text_at(408,857,"变化 %.3f%%"%pkg.diff.percent,17,GREEN)
	text_at(628,857,"已保存" if pkg.diff.saved else "预览中",17,AMBER)

func draw_assets():
	text_at(23,116,"美术与音效",20)
	for i in range(offset,mini(offset+11,assets.size())):
		button(20,139+(i-offset)*60,228,47,assets[i],asset==i)
	if not assets:
		return
	draw_set_transform(Vector2(13,97),0,Vector2(0.81,0.81))
	var key = assets[asset]
	var custom=pkg.game.template=="agent"
	if custom and key.begins_with("♫ "):
		var stream=audio_asset(key)
		var bytes=stream.data
		text_at(372,202,key,24,GREEN)
		text_at(372,252,"24 kHz   /   %d ms    ·    点击音效名称试听"%roundi(stream.get_length()*1000),18)
		for i in 520:
			var v=bytes.decode_s16(2*int(i*bytes.size()/1040.0))/32768.0
			draw_line(Vector2(373+i,473),Vector2(373+i,473+v*210),GREEN)
		draw_set_transform(Vector2.ZERO)
		return
	var pixel = not custom and catalog.sprites.has(key)
	var info
	var count
	if custom:
		if not sheets.has(key):
			var sprite=pkg.game.media.sprites[key]
			sheets[key]={"sheet":ImageTexture.create_from_image(preload("res://engine/pack_media.gd").sheet(sprite)),"frameMs":sprite.frameMs,"frames":sprite.frames.size()}
		info=sheets[key]
		count=info.frames
	elif pixel:
		info = catalog.sprites[key]
		count = info.frames.size()
	else:
		if not sheets.has(key):
			var data = JSON.parse_string(FileAccess.get_file_as_string("res://framework/textures/"+key+".json"))
			var image = Image.new()
			image.load_png_from_buffer(Marshalls.base64_to_raw(data.png))
			data["sheet"] = ImageTexture.create_from_image(image)
			sheets[key] = data
		info = sheets[key]
		count = int(info.frames)
	var idx = int(Time.get_ticks_msec()/info.frameMs)%count
	for x in 20:
		for y in 20:
			box(372+x*30,168+y*30,30,30,Color("192332") if (x+y)%2 else Color("212e40"))
	text_at(372,132,key,23)
	if pixel:
		var palette = pkg.game.palette
		var colors = {"w":FG,"i":BG,"a":Color(palette[0]),"r":Color(palette[1]),"y":Color(palette[2])}
		var rows = info.frames[idx]
		for y in rows.size():
			for x in rows[y].length():
				if rows[y][x]!=".":
					box(672+(x-rows[y].length()*0.5)*36,468+(y-rows.size()*0.5)*36,36,36,colors[rows[y][x]])
	else:
		var sz = info.sheet.get_size()
		sz.x/=count
		var size = sz*(480.0/maxf(sz.x,sz.y))
		draw_texture_rect_region(info.sheet,Rect2(Vector2(672,468)-size/2,size),Rect2(idx*sz.x,0,sz.x,sz.y))
	text_at(372,824,"%02d / %02d     %d ms     "%[idx+1,count,info.frameMs]+("像素帧" if pixel or custom else "PNG 图集"),19,GREEN)
	draw_set_transform(Vector2.ZERO)

func audio_asset(key):
	if not sound_data.has(key):
		sound_data[key]=preload("res://engine/pack_media.gd").sound(pkg.game.media.sounds[key.substr(2)])
	return sound_data[key]

func _input(e):
	if dialog==null:
		return
	if library.visible:
		library.handle(e)
		return
	if board.visible:
		if e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT and board.ACTION.has_point(e.position):
			dialog.board_action()
		else:
			dialog.handle(e)
		return
	if mode<2 and e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT and Rect2(26,217,184,45).has_point(e.position):
		dialog.begin_design()
		return
	if mode<2 and e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT:
		if Rect2(26,275,184,43).has_point(e.position) and not dialog.creating:
			library.open()
			return
		if pkg.game.template=="agent" and not dialog.ticket and not dialog.pending:
			for i in 5:
				if Rect2(26,347+i*54,184,43).has_point(e.position) and (not dialog.creating or (i<2 and dialog.draft)):
					dialog.show_chat(true)
					dialog.request_backend(["playtest","playtest","memory","export-media","share"][i],{"game":pkg.game.id,"draft":dialog.draft,"visual":i==1})
					return
	if not (dragging and e is InputEventMouse) and dialog.handle(e):
		return
	if e is InputEventKey:
		if mode==1:
			if e.keycode==KEY_ESCAPE:
				set_mode(0)
			else:
				arcade._input(e)
			return
		if mode==0 and e.pressed:
			if e.keycode==KEY_SPACE:
				toggle()
			if e.keycode in [KEY_LEFT,KEY_RIGHT]:
				playing=false
				seek(time+(-100 if e.keycode==KEY_LEFT else 100))
		return
	if not (e is InputEventMouse or e is InputEventScreenTouch or e is InputEventScreenDrag):
		return
	mouse=e.position
	dialog.queue_redraw()
	queue_redraw()
	if mode==1 and (FRAME.has_point(mouse) or (dragging and (e is InputEventMouseMotion or (e is InputEventMouseButton and not e.pressed)))):
		if e is InputEventMouseButton:
			dragging=e.pressed
		var mapped = e.duplicate()
		mapped.position = (mouse-FRAME.position)/0.7
		arcade._input(mapped)
		return
	if mode==0 and dragging:
		seek((mouse.x-129)/622*pkg.replay.until)
		if e is InputEventMouseButton and not e.pressed:
			dragging=false
		return
	if not (e is InputEventMouseButton and e.pressed):
		return
	if e.button_index in [MOUSE_BUTTON_WHEEL_DOWN,MOUSE_BUTTON_WHEEL_UP]:
		var dy = 1 if e.button_index==MOUSE_BUTTON_WHEEL_DOWN else -1
		if mode==2:
			offset=clampi(offset+dy,0,maxi(0,assets.size()-11))
		elif mouse.x<840:
			return
		elif mouse.x>840:
			offset=clampi(offset+dy,0,maxi(0,snap.entities.size()-6))
		return
	if e.button_index!=MOUSE_BUTTON_LEFT:
		return
	for i in 4:
		if Rect2(227+i*150,17,137,38).has_point(mouse):
			set_mode(i)
			return
	if mode==2:
		for i in range(offset,mini(offset+11,assets.size())):
			if Rect2(20,139+(i-offset)*60,228,47).has_point(mouse):
				asset = i
				if pkg.game.template=="agent" and assets[i].begins_with("♫ "):
					audition.stream=audio_asset(assets[i])
					audition.play()
		return
	var side = mouse+Vector2(230,0)
	for i in 3:
		if Rect2(1100+i*182,136,174,35).has_point(side):
			tab=i
	if tab==0 and Rect2(1095,218,540,204).has_point(side):
		var idx = offset+int((mouse.y-218)/34)
		if idx<snap.entities.size():
			chosen=snap.entities[idx].id
			refresh()
	if mode!=0:
		return
	if FRAME.has_point(mouse):
		choose_at((mouse-FRAME.position)/0.7)
		dialog.show_chat(false)
	elif Rect2(39,826,70,46).has_point(mouse):
		toggle()
	elif Rect2(762,833,49,36).has_point(mouse):
		rate = 2.0 if rate==1.0 else (0.5 if rate==2.0 else 1.0)
	elif TRACK.grow(16).has_point(mouse):
		playing=false
		dragging=true
		seek((mouse.x-129)/622*pkg.replay.until)

func toggle():
	if time>=pkg.replay.until or sim.result:
		seek(0,true)
		playing=true
	else:
		playing=not playing
	queue_redraw()
