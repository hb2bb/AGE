extends "res://engine/view/canvas.gd"

func ship(x, y, c, t):
	draw_set_transform(Vector2(x,y))
	for side in [-1,1]:
		draw_set_transform(Vector2(x,y),0,Vector2(side,1))
		poly([13,15,32,22,20,83+sin(t*0.036)*15],c)
		poly([15,20,29,22,20,57],WHITE)
		poly([0,-65,18,-19,50,10,54,29,0,11],c.darkened(0.42))
		poly([0,-65,14,-18,45,10,8,0],WHITE)
		poly([0,-35,10,-6,0,10],INK)
		poly([0,-24,5,-8,0,-3],c)
		line(Vector2(49,9),Vector2(49,-9),c,4)
	draw_set_transform(Vector2.ZERO)

func _draw():
	var t = world.now
	var g = world.cfg
	var c = Color(g.palette[0])
	var danger = Color(g.palette[1])
	var sun = Color(g.palette[2])
	for i in 110:
		box(0,i*3,540,3,INK.lerp(Color("912562"),pow(i/110.0,2)))
	for i in 75:
		draw_circle(Vector2((i*293)%540,(i*i*17)%288),1.1,WHITE)
	for i in 48:
		var width = sqrt(96*96-pow(i*4-96,2))
		box(270-width,144+i*4,width*2,4 if i<20 else 3,sun.lerp(danger,i/48.0))
	for i in 22:
		var x = i*26
		var y = 314 - abs(x-270)*0.26 - 40*sin(i*12.3)
		box(x,y,28,360-y,INK)
		for j in 4:
			box(x+4,y+6+j*10,12,2,Color("573a83"))
	box(0,320,540,640,INK)
	poly([219,320,321,320,605,880,-65,880],Color("241839"))
	for i in 4:
		var dx = i-1.5
		line(Vector2(270+dx*34,320),Vector2(270+dx*221,880),c if i in [0,3] else Color("775693"),3)
	for i in 14:
		var p = fmod(i+t*0.003,14)/14
		var y = 320+p*p*560
		var width = 51+p*p*280
		line(Vector2(270-width,y),Vector2(270+width,y),Color("713875"),2)
	for id in world.query(["token","due","lane"]):
		var p = 1.0-(world.column("due")[id]-t)/1500.0
		var x = 270+(world.lanes[id]-1)*(34+136*p*p)
		var y = 320+p*p*410
		var scale_factor = 0.26+p*0.74
		draw_set_transform(Vector2(x,y),0,Vector2.ONE*scale_factor)
		if world.column("token")[id]=="X":
			poly([-63,22,-50,-26,50,-26,63,22],danger)
			box(-48,-15,96,28,INK)
			for j in 4:
				var a = j*23-46
				poly([a,10,a+13,-12,a+22,-12,a+9,10],danger)
		else:
			oval(0,0,47,47,Color(sun,0.16))
			poly([0,-36,27,0,0,36,-27,0],sun)
			poly([0,-27,0,17,-18,0],WHITE)
		draw_set_transform(Vector2.ZERO)
	var x = 270+(world.lanes.ship-1)*170
	if world.events:
		var ev = world.events.back()
		var age = t-ev.ms
		if age < 280 and ev.kind!="move":
			burst(Vector2(x,730),1-age/280.0,danger if ev.kind=="hurt" else sun)
	if world.effects.guard>t:
		draw_arc(Vector2(x,730),72,0,TAU,56,c,4,true)
	if g.has("skin"):
		draw_skin(Vector2(x,730),10)
	else:
		ship(x,730,c,t)
	draw_rules()
	box(0,0,540,103,INK)
	label(g.title.to_upper(),39,mini(24,int(760.0/g.title.length())),WHITE)
	label("SHIELD   "+str(world.shields.ship),79,19,c,115)
	label("GEMS   %02d"%world.score,79,19,sun,425)
	box(0,99,540.0*t/((world.rows.size()-1)*world.period+1500),4,c)
	box(0,868,540,92,INK)
	label("A   /   LEFT                       RIGHT   /   D",922,20,c)
	if not t or world.result:
		box(73,443,394,108,INK)
		label(world.result if world.result else "SPACE / TAP",492,32,WHITE)
		label("COLLECT GOLD   /   AVOID RED",529,17,sun)
	draw_back()
