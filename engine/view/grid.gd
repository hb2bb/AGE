extends "res://engine/view/canvas.gd"

const HERO = [
	"..ww...ww..","..wpw.wpw..","..wpw.wpw..","..www.www..",
	".wwwwwwwww.","wwwwwwwwwww","wwiwwwwwiww","wppwwwwwppw",
	".wwwwiwwww.","..aaaaaaa..","..wawwwaw..",".www...www."]
const SLIME = [
	"....rrr....","...rrrrr...","..rwwrrrr..",".rwwrrrrrr.",
	".rrrrrrrrr.","rrrirrrirrr","rrrirrrirrr",
	"rpprrrrrppr",".rrrrrrrrr."]
const STAR = [
	".....y.....","....ywy....","....ywy....","yyyywwwyyyy",
	".yywwwwyyy.","..yywwwyy..","..yyyyyyy..","..yyyyyyy..",
	".yyy...yyy.",".y.......y."]
const HEART = ["..rr...rr..",".rwrr.rrrr.","rwwrrrrrrrr","rrrrrrrrrrr",".rrrrrrrrr.","..rrrrrrr..","...rrrrr...","....rrr....",".....r....."]
const METEOR = [".......y..y","....y.yyry.","....yyyyry.","...ywyrry..","..yryrrry..",".rrrrrrry..","rryiiirrr..","ryiippirr..","riipiiirr..",".riiiiir...","..rrrrr...."]
const ROCK = ["...gggggg...","..gllllllg..",".gllggggggg.","gllggggggggg","gggggggggggg","gggggggggggg","gggggggggggg","dggggggggggd","ddggggggggdd",".dddddddddd."]
var colors = {}

func center(cell):
	return Vector2(54+(int(cell)%7)*72,192+int(int(cell)/7)*72)

func sprite(rows,pos,size):
	var start = pos-Vector2(rows[0].length(),rows.size())*size*0.5
	for y in rows.size():
		for x in rows[y].length():
			var code = rows[y][x]
			if code!=".":
				box(start.x+x*size,start.y+y*size,size,size,colors[code])

func _draw():
	var g = world.cfg
	var t = world.now
	var a = Color(g.palette[0])
	var r = Color(g.palette[1])
	var gold = Color(g.palette[2])
	var survival = g.goal.type=="survive"
	var intent=world.skill_hint()
	var custom=not intent.is_empty()
	var dash=intent.has("dash")
	var trail=world.dash_path(intent.dash) if dash else []
	colors = {"w":WHITE,"p":Color("ffb3c3"),"i":INK,"a":a,"r":r,"y":gold,
		"g":a.darkened(0.54),"l":a.darkened(0.21),"d":a.darkened(0.74)}
	box(0,0,540,960,Color("11132a"))
	for j in 48:
		box((j*103)%539,(j*j*19)%950,3,3,Color("635689"))
	label(g.title.to_upper(),49,mini(30,int(670.0/g.title.length())),WHITE)
	box(18,77,504,55,Color("26233e"))
	if g.has("health"):
		sprite(HEART,Vector2(51,104),3)
		label(str(world.hp.hero),113,23,WHITE,91)
	if not survival:
		sprite(STAR,Vector2(214,104),3)
		label(str(world.score)+" / "+str(int(g.goal.target)),113,22,gold,276)
	else:
		label("SURVIVE",112,20,a)
	label("%02d s"%ceili((g.goal.duration-t)/1000.0),113,22,WHITE,462)
	box(18,132,504*(1-t/g.goal.duration),4,a)
	box(12,150,516,660,Color("484268"))
	for cell in 63:
		var pos = center(cell)
		var col = Color("252641") if cell%2 else Color("2b2d4b")
		if g.movement=="horizontal" and int(cell/7)==int(world.cells.hero/7):
			col = a.darkened(0.69)
		box(pos.x-36,pos.y-36,72,72,col)
		if cell%3==0:
			box(pos.x-23,pos.y+15,4,4,col.lightened(0.1))
			box(pos.x-17,pos.y+10,4,4,col.lightened(0.1))
		if world.walls.has(cell):
			sprite(ROCK,pos,6)
	draw_back()
	if dash and not world.result:
		for tile in trail:
			var pos=center(tile)
			draw_rect(Rect2(pos-Vector2(34,34),Vector2(68,68)),Color(a,0.15))
			draw_rect(Rect2(pos-Vector2(33,33),Vector2(66,66)),a,false,2)
		if trail:
			var dest=center(trail.back())
			var dir=(dest-center(world.cells.hero)).normalized()
			for side in [-1,1]:
				line(dest+dir*29,dest+dir*21+dir.orthogonal()*side*9,a,4)
		for i in range(world.events.size()-1,-1,-1):
			var event=world.events[i]
			var age=t-event.ms
			if age>320:
				break
			if event.kind=="dash":
				var start=center(event.origin)
				var end=center(event.cell)
				var fade=1.0-age/320.0
				line(start,end,Color(a,fade*0.28),35*fade)
				for j in 3:
					var delta=(end-start).normalized().orthogonal()*(j-1)*11
					line(start.lerp(end,1.0-fade)+delta,end+delta,Color(a,fade),3)
				draw_arc(end,32+age*0.16,0,TAU,40,Color(a,fade),3,true)
	var counts = {}
	for id in world.query(["token","cell"]):
		var cell = world.cells[id]
		var pos = center(cell)
		var icon = g.objects[world.tokens[id]].icon
		var rows = {"heart":HEART,"star":STAR,"slime":SLIME,"meteor":METEOR}[icon]
		oval(pos.x,pos.y+22,21,5,Color("151933"))
		if icon=="star":
			oval(pos.x,pos.y,31,31,Color(gold,0.09))
		sprite(rows,pos+Vector2(0,round(sin(t*0.006+cell)*3)),4)
		counts[cell] = counts.get(cell,0)+1
	for cell in counts:
		if counts[cell]>1:
			var pos = center(cell)+Vector2(21,-21)
			draw_circle(pos,12,INK)
			label(str(counts[cell]),pos.y+5,14,WHITE,pos.x)
	var hero = center(world.cells.hero)
	oval(hero.x,hero.y+25,25,6,INK)
	if t < world.effects.guard:
		draw_circle(hero,34,Color(a,0.28))
		draw_arc(hero,34,0,TAU,36,a,3,true)
	var pos_hero = hero+Vector2(0,round(sin(t*0.01)*2))
	if g.has("skin"):
		draw_skin(pos_hero,4)
	else:
		sprite(HERO,pos_hero,4)
	if world.events:
		var e = world.events.back()
		var age = t-e.ms
		if e.kind=="pulse" and age<360:
			draw_arc(center(e.cell),30+age*0.35,0,TAU,48,a,5,true)
		elif e.kind in ["collect","hurt","heal","block"] and age<260:
			var pos = center(e.cell)
			draw_arc(pos,26+age*0.12,0,TAU,32,r if e.kind=="hurt" else gold,3,true)
	if g.has("skill"):
		var wait = maxi(0,world.ready_at-t)
		var left = 24 if world.rules else 85
		var width = 240 if world.rules else 370
		box(left,833,width,57,Color("38395c"))
		box(left,833,width*(1-wait/float(g.skill.cooldown*g.tick)),57,a.darkened(0.56) if wait else a)
		var title = g.skill.type.to_upper()+("   %.1f s"%(wait/1000.0) if wait else "    [J]")
		var ready=wait==0
		if custom:
			var state=world.agent_state()
			var amount="  ·  "+str(state.state_charge) if state.has("state_charge") else ""
			var name="冲刺" if dash else ("脉冲" if intent.has("pulse") else "护盾")
			var enabled=not trail.is_empty() if dash else intent.get("pulse",intent.get("guard",0))>0
			ready=ready and enabled
			if wait>0:
				title=name+"   %.1f s"%(wait/1000.0)
			elif ready:
				title="J   "+name+amount
			else:
				box(left,833,width,57,Color("38395c"))
				title="前方受阻" if dash and intent.dash>0 and world.heading!=0 else "蓄能中"+amount
		label(title,871,22,INK if ready else WHITE,left+width/2)
	draw_rules()
	if dash:
		label("方向键移动蓄能     J 沿高亮方向冲刺",931,18,WHITE)
	else:
		label("ARROWS   /   SWIPE     +     J   SKILL" if g.has("skill") else "ARROWS   /   SWIPE",931,16,WHITE)
	if not t or world.result:
		box(60,384,420,128,INK)
		label(world.result if world.result else "SPACE / TAP",438,32,a)
		var prompt = "DODGE UNTIL TIME RUNS OUT" if survival else "REACH %d POINTS"%g.goal.target
		if dash:
			prompt="移动蓄能，按 J 穿过红色危险格"
		label("TAP TO RETRY" if world.result else prompt,480,18,WHITE)
