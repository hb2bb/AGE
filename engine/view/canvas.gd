extends Node2D
const INK = Color("080e20")
const WHITE = Color("fff8e9")
var world
var hints = true
var in_arcade = false

func draw_back():
	if world.cfg.has("objectives"):
		draw_objectives()
	if in_arcade:
		label("<",37,27,WHITE,31)

func draw_objectives():
	var tasks = world.cfg.objectives
	var idx = world.objective
	var msg = "COMPLETE"
	if idx<tasks.size():
		var item = tasks[idx]
		msg = "%d/%d    %s    %d/%d"%[idx+1,tasks.size(),str(item.event).to_upper(),world.progress,item.count]
	if world.cfg.template=="grid" and world.cfg.get("skill",{}).get("type","")=="system" and idx<tasks.size():
		var item=tasks[idx]
		msg="第 %d 阶段    %s    %d / %d"%[idx+1,{"dash":"冲刺","collect":"收集"}.get(item.event,item.event),world.progress,item.count]
	if world.cfg.template=="sling":
		msg="击碎晶石    %d / %d"%[world.broken,tasks[0].count]
	if world.cfg.scene=="moon-duel":
		msg = "挑战完成" if idx>=tasks.size() else "第 %d 阶段    %s    %d / %d"%[idx+1,{"counter":"拔刀反击","uppercut":"三连斩","evade":"闪避","hit":"斩击","hook":"横斩"}[tasks[idx].event],world.progress,tasks[idx].count]
	var y = 132 if world.cfg.template=="grid" else 111
	box(124,y,292,23,INK)
	label(msg,y+17,15,Color(world.cfg.palette[2]))

func box(x,y,w,h,c):
	draw_rect(Rect2(x,y,w,h),c)

func line(a,b,c,width=3):
	draw_line(a,b,c,width,true)

func oval(x,y,w,h,c):
	var points = PackedVector2Array()
	for i in 36:
		var angle = TAU * i / 36
		points.append(Vector2(x + w*cos(angle),y + h*sin(angle)))
	draw_colored_polygon(points,c)

func poly(coords,c):
	var points = PackedVector2Array()
	for i in range(0,coords.size(),2):
		points.append(Vector2(coords[i],coords[i+1]))
	draw_colored_polygon(points,c)

var cjk_font

func label(t,y,size,c,x=270):
	var font = ThemeDB.fallback_font
	if str(t).length()!=str(t).to_utf8_buffer().size():
		if cjk_font==null:
			cjk_font=SystemFont.new()
			cjk_font.font_names=preload("res://engine/runtime_path.gd").fonts()
		font=cjk_font
		size=mini(size,int(510.0/str(t).length()))
	draw_string(font,Vector2(x-266,y),str(t),HORIZONTAL_ALIGNMENT_CENTER,532,size,c)


func burst(center, strength, color):
	for i in 17:
		var d = Vector2.from_angle(i*TAU/17)
		line(center+d*80,center+d*(83+strength*(105 if i%2 else 64)),color,5*strength)

var skins = null

func pose():
	var states = world.cfg.get("animation",{})
	var t = world.now
	for i in range(world.events.size()-1,-1,-1):
		var e = world.events[i]
		var age = t-e.ms
		if age>360:
			break
		if states.has(e.kind) and age<{"hurt":280,"cast":360,"shot":110,"move":160}.get(e.kind,0):
			return states[e.kind]
	if states.has("guard") and world.effects.guard>t:
		return states.guard
	if states.has("move") and world.cfg.template=="arena" and world.direction!=Vector2.ZERO:
		return states.move
	return world.cfg.skin

func draw_skin(pos, size):
	if skins == null:
		skins = JSON.parse_string(FileAccess.get_file_as_string("res://framework/sprites.json"))
	var asset = skins[pose()]
	var rows = asset.frames[int(world.now/asset.frameMs)%asset.frames.size()]
	var p = world.cfg.palette
	var swatches = {"w":WHITE,"i":INK,"a":Color(p[0]),"r":Color(p[1]),"y":Color(p[2])}
	var start = pos-Vector2(rows[0].length(),rows.size())*size*0.5
	for y in rows.size():
		for x in rows[y].length():
			var code = rows[y][x]
			if code!=".":
				box(start.x+x*size,start.y+y*size,size,size,swatches[code])

func cast_area():
	if world.cfg.template=="arena":
		return Rect2(263,874,254,65)
	return Rect2(276,831,241,60) if world.cfg.template=="grid" else Rect2(126,809,288,56)

func draw_rules():
	if not world.rules:
		return
	var rect = cast_area()
	var x = rect.get_center().x
	var y = rect.position.y
	var tint = Color(world.cfg.palette[0])
	var caption = ""
	var hint = "ACTIVE"
	var state = ""
	for name in world.effects:
		if world.effects[name]>world.now:
			state += "GUARD " if name=="guard" else "x2 "
	for index in world.rules.size():
		var rule = world.rules[index]
		if rule.on!="cast":
			continue
		var wait = world.cooldowns.get(index,0)-world.now
		if wait>0:
			caption = "%.1f s"%(wait/1000.0)
			hint = "COOLDOWN"
			tint = tint.darkened(0.66)
		elif rule.has("when") and not world.matches(rule.when):
			caption = "CHARGE"
			hint = "NOT READY"
			tint = tint.darkened(0.66)
		else:
			caption = "CAST [K]"
			hint = "TAP TO CAST"
		break
	draw_rect(rect,INK)
	draw_rect(rect,tint,false,3)
	var key = world.attributes.keys()[0]
	label(key.to_upper()+"  "+str(int(world.attributes[key]))+"   "+caption,y+24,16,WHITE,x)
	label(state if state else hint,y+46,14,Color(world.cfg.palette[2]),x)

var inline_sheets={}

func art(key,pos,width,frame_time=-1,mirror=false,tint=Color.WHITE,angle=0):
	var item=world.cfg.media.sprites[key]
	if not inline_sheets.has(key):
		inline_sheets[key]=ImageTexture.create_from_image(preload("res://engine/pack_media.gd").sheet(item))
		texture_filter=CanvasItem.TEXTURE_FILTER_NEAREST
	var frame=int((world.now if frame_time<0 else frame_time)/item.frameMs)%item.frames.size()
	var size=Vector2(item.frames[0][0].length(),item.frames[0].size())
	var dims=size*width/size.x
	draw_set_transform(pos,angle,Vector2(-1 if mirror else 1,1))
	draw_texture_rect_region(inline_sheets[key],Rect2(-dims/2,dims),Rect2(frame*size.x,0,size.x,size.y),tint)
	draw_set_transform(Vector2.ZERO)

func panel(rect,color,radius=15):
	var style=StyleBoxFlat.new()
	style.bg_color=color
	style.set_corner_radius_all(radius)
	draw_style_box(style,rect)
