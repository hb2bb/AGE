extends Control

const FG=Color("edf2fc")
const DIM=Color("97a5bb")
const GREEN=Color("6de6c9")
const DARK=Color("0c1017")
const PANEL=Color("192431")
const GROUPS=["已保存","草稿","创意方案","历史版本"]
const TYPES=["saved","draft","concept","version"]
var studio
var entries=[]
var rows=[]
var section=0
var page=0
var skipped=0
var picker=FileDialog.new()
var covers={}

func _ready():
	size=Vector2(840,900)
	mouse_filter=Control.MOUSE_FILTER_STOP
	picker.file_mode=FileDialog.FILE_MODE_OPEN_FILE
	picker.access=FileDialog.ACCESS_FILESYSTEM
	picker.filters=PackedStringArray(["*.age ; AGE"])
	picker.title="导入 Agent 游戏"
	picker.file_selected.connect(func(path): studio.dialog.request_backend("import",{"path":path}))
	add_child(picker)

func open():
	var chat=studio.dialog
	if chat.ticket or chat.creating or chat.pending:
		return
	studio.set_mode(0)
	studio.playing=false
	studio.chooser.hide()
	chat.show_chat(true)
	entries.clear()
	covers.clear()
	for i in studio.catalog.games.size():
		var g=studio.catalog.games[i].game
		entries.append({"kind":"saved","index":i,"game":g.id,"title":g.title,"detail":g.get("controls",g.id),"stamp":"Agent 项目" if g.template=="agent" else "内置玩法   /   "+g.template})
	entries.sort_custom(func(a,b): return a.game.begins_with("game-") and not b.game.begins_with("game-"))
	show()
	select_tab(section)
	chat.request_backend("shelf",{})

func receive(data):
	entries.append_array(data.items)
	skipped=int(data.skipped)
	select_tab(section)

func close():
	hide()
	studio.chooser.show()

func select_tab(i):
	section=i
	page=0
	rows=entries.filter(func(row):return row.kind==TYPES[section])
	queue_redraw()

func label(x,y,w,t,sz=16,col=FG,align=HORIZONTAL_ALIGNMENT_LEFT):
	draw_string(studio.font,Vector2(x,y),str(t),align,w,sz,col)

func button(x,y,w,t,on=false):
	var box=Rect2(x,y,w,42)
	draw_rect(box,GREEN if on else PANEL.lightened(.08) if box.has_point(get_local_mouse_position()) else PANEL)
	label(x,y+27,w,t,16,DARK if on else FG,HORIZONTAL_ALIGNMENT_CENTER)

func card(i):
	return Rect2(31+394*(i%2),174+142*int(i/2),379,126)

func _draw():
	draw_rect(Rect2(0,0,840,900),DARK)
	label(32,54,400,"我的游戏",27)
	button(500,23,160,"导入 .age")
	button(680,23,125,"返回工作台")
	for i in 4:
		var n=entries.filter(func(item):return item.kind==TYPES[i]).size()
		button(32+i*197,96,182,GROUPS[i]+"   "+str(n),i==section)
	for i in 8:
		var idx=page*8+i
		if idx>=rows.size():
			break
		var row=rows[idx]
		var box=card(i)
		var x=box.position.x
		var y=box.position.y
		var hover=box.has_point(get_local_mouse_position())
		draw_rect(box,PANEL.lightened(.06) if hover else Color("131c28"))
		var ink=[GREEN,Color("ffc067"),Color("a9b6ff"),Color("79c6ee")][section]
		draw_rect(Rect2(x,y,3,126),ink)
		if section==0:
			var g=studio.catalog.games[int(row.index)].game
			if g.template=="agent" and not g.media.sprites.is_empty():
				var frame=g.media.sprites.values()[0]
				if not covers.has(row.game):
					covers[row.game]=ImageTexture.create_from_image(preload("res://engine/pack_media.gd").sheet(frame))
				var tex=covers[row.game]
				var src=Rect2(0,0,tex.get_width()/frame.frames.size(),tex.get_height())
				var scale_factor=60.0/maxf(src.size.x,src.size.y)
				var extent=src.size*scale_factor
				draw_texture_rect_region(tex,Rect2(Vector2(x+47,y+61)-extent/2,extent),src)
			else:
				label(x+11,y+73,73,"%02d"%(idx+1),28,ink,HORIZONTAL_ALIGNMENT_CENTER)
		else:
			label(x+11,y+73,73,"%02d"%(idx+1),28,ink,HORIZONTAL_ALIGNMENT_CENTER)
		label(x+90,y+37,270,row.title.left(13),19)
		label(x+90,y+68,268,row.detail.replace("\n"," ").left(17),15,DIM)
		label(x+90,y+102,200,row.stamp,14,ink)
		label(x+309,y+102,69,"打开 ›",15,ink)
	if rows.is_empty():
		label(32,429,774,"正在读取…" if studio.dialog.ticket else "暂无"+GROUPS[section],21,DIM,HORIZONTAL_ALIGNMENT_CENTER)
	label(32,778,770,["打开 Agent 项目后，可在左侧无渲染试玩、抽查画面或分享作品。","恢复验证通过的草稿。原项目有变动时会自动创建副本。","每次讨论完成后自动保存在本机。打开后可以继续聊。","选择版本先试玩，保存后才替换当前项目。"][section],16,DIM)
	label(32,850,362,("跳过 %d 条异常记录"%skipped) if skipped else "仅保存在本机",15,DIM)
	button(450,822,110,"上一页")
	label(561,850,127,"%d  /  %d"%[page+1,maxi(1,ceili(rows.size()/8.0))],16,DIM,HORIZONTAL_ALIGNMENT_CENTER)
	button(690,822,115,"下一页")

func handle(e):
	if picker.visible or studio.dialog.ticket:
		return
	if e is InputEventKey and e.pressed and e.keycode==KEY_ESCAPE:
		close()
	if e is InputEventMouseMotion:
		queue_redraw()
	if not (e is InputEventMouseButton and e.pressed and e.button_index==MOUSE_BUTTON_LEFT):
		return
	var p=e.position
	if p.x>=840 or Rect2(680,23,125,42).has_point(p):
		close()
	elif Rect2(500,23,160,42).has_point(p):
		picker.popup_centered_ratio(.72)
	elif Rect2(32,96,773,42).has_point(p):
		select_tab(int((p.x-32)/197))
	elif Rect2(450,822,110,42).has_point(p):
		page=maxi(0,page-1)
	elif Rect2(690,822,115,42).has_point(p):
		if (page+1)*8<rows.size():
			page+=1
	else:
		for i in 8:
			if card(i).has_point(p) and page*8+i<rows.size():
				var row=rows[page*8+i]
				if section==0:
					close()
					studio.change_project(int(row.index))
				else:
					studio.dialog.request_backend("resume",row.duplicate())
				break
	queue_redraw()
