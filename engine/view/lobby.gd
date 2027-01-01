extends "res://engine/view/canvas.gd"

signal selected(index)
var games = []
var cursor = 0

func _draw():
	box(0,0,540,960,INK)
	label("A G E    /    A R C A D E",98,26,WHITE)
	label("LOCAL COLLECTION     +     %02d"%games.size(),147,16,Color("9baac3"))
	for i in range(cursor/2*2,mini(cursor/2*2+2,games.size())):
		var game = games[i]
		var y = 210+i%2*290
		var accent = Color(game.palette[0])
		var flight = game.template=="lane-flight"
		box(28,y,484,252,accent if i==cursor else Color("373155"))
		box(31,y+3,478,246,Color("171934"))
		for j in 9:
			line(Vector2(338+j*18,y+132),Vector2(300+j*18,y+235),accent.darkened(0.72),8)
		draw_set_transform(Vector2(390,y+195))
		if game.template=="agent":
			var sprites=game.media.sprites
			if sprites:
				var first=sprites.values()[0]
				var img=preload("res://engine/pack_media.gd").sheet(first)
				var w=first.frames[0][0].length()
				var h=first.frames[0].size()
				var size=Vector2(w,h)*84.0/maxi(w,h)
				draw_texture_rect_region(ImageTexture.create_from_image(img),Rect2(-size/2,size),Rect2(0,0,w,h))
			else:
				draw_circle(Vector2.ZERO,32,accent)
		elif game.template=="grid":
			if game.goal.type=="score":
				poly([0,-47,13,-14,48,-14,20,8,29,41,0,21,-29,41,-20,8,-48,-14,-13,-14],Color(game.palette[2]))
				poly([-8,-10,0,-30,0,0,-24,-10],WHITE)
			else:
				poly([0,-44,40,-30,34,15,0,44,-34,15,-40,-30],accent)
				poly([0,-34,29,-24,24,10,0,32,-24,10,-29,-24],INK)
				line(Vector2(-13,0),Vector2(-4,10),accent,6)
				line(Vector2(-4,10),Vector2(16,-12),accent,6)
		elif game.template=="arena":
			draw_arc(Vector2.ZERO,33,0,TAU,40,accent,6)
			for dir in [Vector2.UP,Vector2.RIGHT,Vector2.DOWN,Vector2.LEFT]:
				line(dir*18,dir*46,WHITE,4)
			draw_circle(Vector2.ZERO,9,Color(game.palette[1]))
		elif flight:
			poly([-20,10,0,46,20,10],Color(game.palette[2]))
			poly([0,-50,50,24,0,10,-50,24],accent)
			poly([0,-34,0,10,-50,24],WHITE)
			poly([0,-22,10,6,-10,6],INK)
		elif game.template=="sling":
			poly([-36,-10,0,-48,36,-10,0,38],accent)
			poly([0,-48,36,-10,0,38],accent.darkened(0.45))
			line(Vector2(-36,-10),Vector2(36,-10),WHITE,3)
		elif game.scene=="moon-duel":
			oval(0,-8,37,37,Color(game.palette[2]))
			poly([-52,8,0,-24,52,8,28,10,23,45,-23,45,-28,10],INK)
			line(Vector2(-52,8),Vector2(52,8),accent,3)
			line(Vector2(-14,15),Vector2(14,15),Color(game.palette[1]),3)
		else:
			box(-23,10,48,31,Color(game.palette[1]))
			box(-23,24,48,7,WHITE)
			oval(0,-11,39,36,Color(game.palette[1]))
			oval(-9,-29,15,5,WHITE)
			oval(-30,3,18,21,INK)
			oval(-30,3,14,17,Color(game.palette[1]))
		draw_set_transform(Vector2.ZERO)
		var category = "ARENA" if game.template=="arena" else ("FLIGHT" if flight else "BOXING")
		if game.template=="agent":
			category="AGENT"
		elif game.template=="sling":
			category = "SLING"
		elif game.scene=="moon-duel":
			category = "DUEL"
		elif game.template=="grid":
			category = "SURVIVAL" if game.goal.type=="survive" else "COLLECT"
		label("%02d    /    "%(i+1)+category,y+51,18,accent)
		label(game.title.to_upper(),y+120,mini(39,int(620.0/game.title.length())),WHITE)
		box(54,y+169,188,55,accent)
		label("PLAY    >",y+205,20,INK,148)
	label("<   PREV              NEXT   >" if games.size()>2 else "UP / DOWN     SELECT       ENTER     PLAY",846,17,WHITE)
	label("UP / DOWN     SELECT      ENTER     PLAY" if games.size()>2 else "ESC     RETURN TO ARCADE",889,16,Color("9baac3"))

func _input(e):
	if not visible:
		return
	if e is InputEventKey and e.pressed and not e.echo:
		if e.keycode in [KEY_UP,KEY_DOWN]:
			cursor = posmod(cursor+(1 if e.keycode==KEY_DOWN else -1),games.size())
			queue_redraw()
		elif e.keycode in [KEY_ENTER,KEY_SPACE]:
			selected.emit(cursor)
	elif (e is InputEventScreenTouch or e is InputEventMouseButton) and not e.pressed and e.device != InputEvent.DEVICE_ID_EMULATION:
		if e.position.y >= 800 and games.size()>2:
			cursor = posmod(cursor/2 + (1 if e.position.x>=270 else -1),(games.size()+1)/2)*2
			queue_redraw()
			return
		for i in 2:
			var index = cursor/2*2+i
			if index < games.size() and Rect2(28,210+i*290,484,252).has_point(e.position):
				cursor = index
				selected.emit(index)
				break
