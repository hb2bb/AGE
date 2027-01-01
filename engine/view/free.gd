extends "res://engine/view/canvas.gd"
var controls

func _draw():
	if not world:
		return
	for a in world.frame():
		match a[0]:
			"rect":
				if a[6]>0:
					panel(Rect2(a[1],a[2],a[3],a[4]),Color(a[5]),int(a[6]))
				else:
					box(a[1],a[2],a[3],a[4],Color(a[5]))
			"circle":draw_circle(Vector2(a[1],a[2]),a[3],Color(a[4]),true,-1,true)
			"line":line(Vector2(a[1],a[2]),Vector2(a[3],a[4]),Color(a[5]),a[6])
			"text":label(a[1],a[3],int(a[4]),Color(a[5]),a[2])
			"poly":poly(a[1],Color(a[2]))
			"sprite":
				var t=a[8]*world.cfg.media.sprites[a[1]].frameMs
				art(a[1],Vector2(a[2],a[3]),a[4],t,a[6],Color(1,1,1,a[7]),a[5])
	if world.fault:
		box(0,390,540,130,INK)
		label("运行错误",430,22,WHITE)
		label(world.fault.left(50),478,16,WHITE)
	draw_back()
