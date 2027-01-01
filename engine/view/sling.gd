extends "res://engine/view/canvas.gd"

var controls

func gem(pos,hp,tint):
	draw_set_transform(pos)
	var dark=tint.darkened(0.54)
	oval(0,0,36,36,Color(tint,0.09))
	poly([-27,-9,-13,-28,13,-28,27,-9,22,12,0,29,-22,12],dark)
	poly([-27,-9,-13,-28,13,-28,27,-9,0,5],tint)
	poly([-13,-28,13,-28,0,-10],WHITE)
	poly([-27,-9,0,-10,-11,10],tint.lightened(0.4))
	poly([27,-9,0,-10,11,11],tint.darkened(0.18))
	poly([0,-10,11,11,0,29,-11,10],tint)
	line(Vector2(-25,-9),Vector2(25,-9),WHITE,1.4)
	if hp<4:
		line(Vector2(-9,-26),Vector2(4,-1),INK,3)
		line(Vector2(4,-1),Vector2(-9,14),INK,3)
	draw_set_transform(Vector2.ZERO)

func _draw():
	var g=world.cfg
	var t=world.now
	var cyan=Color(g.palette[0])
	var rose=Color(g.palette[1])
	var gold=Color(g.palette[2])
	var pivot=world.ORIGIN
	box(0,0,540,960,INK)
	for j in 67:
		box(0,100+j*11,540,11,INK.lerp(cyan.darkened(0.6),j/77.0))
	for j in 56:
		var x=fmod(j*193.4,540)
		var y=140+fmod(j*39.6,569)
		oval(x,y,1.4,1.4,Color(WHITE,0.28+0.2*sin(j+t/780.0)))
	for j in 5:
		oval(370,229,91-j*9,91-j*9,Color(gold,0.06))
	oval(370,229,51,51,gold)
	oval(352,215,48,48,INK.lerp(cyan.darkened(0.6),0.135))
	for i in 3:
		for j in 8:
			var x=j*90-45
			var y=504+i*75+sin(1.2*j+i*3.4)*68
			poly([x-108,796,x,y,x+97,796],INK.lerp(cyan,0.18-i*0.065))
	for id in world.query(["tower"]):
		var pos=world.positions[id]
		if world.levels[id]==0:
			oval(pos.x,pos.y+35,49,10,INK)
			oval(pos.x,pos.y+31,46,6,cyan.darkened(0.4))
			oval(pos.x,pos.y+29,36,2,cyan)
		gem(pos,world.health[id],rose if world.levels[id]==0 else cyan)
	var angle=controls.angle if controls else 0
	var power=controls.power if controls else 4
	if not controls:
		for i in range(world.events.size()-1,-1,-1):
			var item=world.events[i]
			if item.kind=="launch":
				angle=item.angle
				power=item.power
				break
	var pulled=controls!=null and controls.dragging
	var vel=world.impulse(angle,power)
	var anchor=pivot-vel.normalized()*(power*17 if pulled else 10)
	if world.projectile==null and not world.result:
		for i in range(1,26):
			var dt=i*0.031
			var p=pivot+vel*dt+Vector2.DOWN*world.GRAVITY*0.5*dt*(dt+world.DT)
			if p.y>160:
				draw_circle(p,3.5,Color(gold,1-i/29.0))
	box(0,782,540,178,INK)
	line(Vector2(0,782),Vector2(540,782),cyan,3)
	for side in [-1,1]:
		var end=pivot+Vector2(side*48,-4)
		line(Vector2(270,780),end,INK,26)
		line(Vector2(270,780),end,gold.darkened(0.34),14)
		line(end,anchor,rose,6)
		draw_circle(end,13,gold)
		draw_circle(end,6,INK)
	if world.projectile!=null or not world.result:
		var orb=world.positions[world.projectile] if world.projectile!=null else anchor
		draw_circle(orb,22,Color(gold,0.18))
		draw_circle(orb,14,gold)
		draw_circle(orb-Vector2(3,5),5,WHITE)
	for i in range(world.events.size()-1,-1,-1):
		var e=world.events[i]
		var dt=t-e.ms
		if dt>440:
			break
		if e.kind=="break":
			var p=Vector2(e.x,e.y)
			for j in 13:
				var a=Vector2.from_angle(j*TAU/13)
				draw_circle(p+a*(26+dt*0.19)+Vector2.DOWN*dt*dt*0.00045,6*(1-dt/440.0),gold if j%2 else cyan)
			label("+%d"%(100+e.bonus),p.y-30-dt*0.13,22,WHITE,p.x)
	label(g.title,44,26,WHITE)
	label("剩余 %d 发"%[g.ammo-world.shots],87,19,cyan,85)
	label("%05d"%world.score,87,23,WHITE)
	label("%02d 秒"%ceili((g.duration-t)/1000.0),87,19,gold,462)
	label("角度  %d°"%angle,830,20,WHITE,123)
	for i in 5:
		box(302+i*32,814,25,14,gold if i<power else Color("283552"))
	label("向下拖动蓄力，松手击碎底部晶石",883,21,WHITE)
	label("A / D 调角度     W / S 调力度     空格发射",930,17,cyan)
	draw_back()
	if world.result:
		box(55,430,430,138,INK)
		box(55,430,430,4,gold)
		label("晶塔已击碎" if world.result=="WIN" else "挑战结束",495,31,gold)
		label("点击或按空格再来一局",539,19,WHITE)
