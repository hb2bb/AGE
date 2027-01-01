extends "res://engine/view/canvas.gd"

const SKIN = Color("cd7353")
const SHADE = Color("833b38")
const LABEL = {"L":"<  LEFT","R":"RIGHT  >","D":"DUCK","*":"COUNTER","+":"PUNCH",".":"READY"}
var mint
var red
var gold

func glove(pos,s,side,c,tilt):
	draw_set_transform(pos,tilt,Vector2(s*side,s))
	box(-42,30,85,63,INK)
	box(-36,39,73,47,c.darkened(0.36))
	box(-36,54,73,10,WHITE)
	oval(0,0,60,64,INK)
	oval(0,-2,54,57,c.darkened(0.36))
	oval(6,-14,48,44,c)
	oval(4,-39,29,9,c.lightened(0.39))
	oval(-39,16,26,34,INK)
	oval(-39,15,20,28,c)
	line(Vector2(-27,32),Vector2(-14,16),c.darkened(0.45),5)
	draw_set_transform(Vector2.ZERO)

func rival(pos,hit,wind,strike,note):
	draw_set_transform(pos)
	poly([-134,105,-117,37,-44,1,-33,-38,33,-38,44,1,117,37,134,105,80,184,81,270,-81,270,-80,184],INK)
	poly([-125,99,-110,42,-38,7,-26,-34,26,-34,38,7,110,42,125,99,73,178,75,261,-75,261,-73,178],SHADE)
	for side in [-1,1]:
		draw_set_transform(pos,0,Vector2(side,1))
		oval(107,74,50,52,INK)
		oval(107,74,43,46,SKIN)
		poly([3,65,43,22,88,39,101,103,64,123,4,110],SKIN)
		poly([4,133,65,137,51,159,4,165],SKIN)
		poly([4,173,52,167,45,190,4,204],SKIN)
		line(Vector2(40,33),Vector2(80,47),Color("f9ac70"),6)
	draw_set_transform(pos)
	poly([-82,220,82,220,124,366,107,505,18,505,0,341,-18,505,-107,505,-124,366],INK)
	for side in [-1,1]:
		draw_set_transform(pos,0,Vector2(side,1))
		poly([3,239,73,239,112,361,14,370,3,312],Color("2e2343"))
		poly([58,239,72,239,110,359,93,361],red)
		poly([22,378,105,372,88,518,37,518],SHADE)
	draw_set_transform(pos)
	box(-84,214,168,24,INK)
	box(-80,217,160,17,red)
	box(-25,213,50,26,gold)
	draw_set_transform(pos + Vector2(0,-54-hit*24),hit*0.19)
	for side in [-1,1]:
		oval(side*56,0,16,24,INK)
		oval(side*56,0,11,18,SKIN)
	poly([-65,-65,0,-88,65,-65,58,24,27,59,-27,59,-58,24],INK)
	poly([-57,-59,0,-73,57,-59,51,20,24,51,-24,51,-51,20],SKIN)
	poly([-55,-54,-23,-29,-37,4,-14,45,-28,46,-51,17],SHADE)
	poly([-63,-7,-78,-68,-51,-62,-58,-91,-26,-83,16,-105,12,-88,61,-88,72,-48,58,-10,44,-41,5,-33,-38,-41],INK)
	for side in [-1,1]:
		if hit < 0.3:
			oval(26*side,-7,15,7,WHITE)
			oval(22*side,-7,5,7,INK)
		line(Vector2(9*side,-11+hit*10),Vector2(44*side,-22+hit*12),INK,9)
	poly([1,-9,-9,12,8,12],SHADE)
	oval(0,29,23,7+hit*9,INK)
	box(-15,24,30,5,WHITE)
	draw_set_transform(Vector2.ZERO)
	for side in [-1,1]:
		var active = note == "D" or (side == 1 and note == "L") or (side == -1 and note == "R")
		var power = strike if active else 0.0
		var lift = wind if active else 0.0
		var hand = pos + Vector2(side*(104+lift*38-power*52),37-lift*93+power*49)
		line(pos+Vector2(side*108,92),hand,INK,76)
		line(pos+Vector2(side*108,92),hand,SKIN,63)
		if active and wind > 0:
			draw_arc(hand,70,0,TAU,48,gold,5,true)
		glove(hand,0.95+power*0.76,side,red,-side*0.16)

func _draw():
	var g = world.cfg
	mint = Color(g.palette[0])
	red = Color(g.palette[1])
	gold = Color(g.palette[2])
	var t = world.now
	var b = world.beat
	var n = floori(float(t)/b)
	var phase = float(t%b)/b
	var idx = n
	if idx < world.notes.length() and (world.notes[idx] == "." or world.resolved.has(idx) or t-idx*b > world.window(world.notes[idx])):
		idx += 1
	var note = world.notes[idx] if idx < world.notes.length() and not world.resolved.has(idx) else "."
	var wind = phase if idx > n else 0.0
	var strike = 1.0-phase*2 if idx == n else 0.0
	var e = world.events.back() if world.events.size() else null
	var age = t-e.ms if e else 9999
	var hit = 0.0
	var slide = Vector2.ZERO
	var shake = Vector2.ZERO
	var gloves = [Vector2(93,701),Vector2(447,701)]
	for i in range(world.events.size()-1,-1,-1):
		var ev = world.events[i]
		var dt = t-ev.ms
		if dt > 4*b:
			break
		var upper = ev.kind == "uppercut"
		var duration = b*g.impact.uppercutBeats if upper else 290.0
		var freeze = g.impact.stopMs if ev.grade == 3 and ev.damage > 0 else 0.0
		var contact = duration * (0.085 if upper else 0.30)
		var elapsed = dt if dt < contact else contact + maxf(0,dt-contact-freeze)*(duration-contact)/(duration-contact-freeze)
		var p = clampf(elapsed/duration,0,1)
		var strength = ev.grade/3.0
		var recoil = clampf(1.0-(dt-(g.impact.stopMs if ev.grade == 3 else 0))/210.0,0,1)
		if ev.kind == "hurt" or (ev.grade == 3 and ev.damage > 0):
			shake += Vector2(sin(dt*0.21),cos(dt*0.34))*8*g.impact.shake*recoil
		if ev.kind == "hurt":
			continue
		if ev.action in ["L","R"]:
			hit = maxf(hit,recoil*strength)
			var k = int(ev.action == "R")
			var side = 2*k-1
			if upper:
				gloves[k] += Vector2(-side*105,-428+150*p)*minf(1,p*12)*smoothstep(1.0,0.25,p)
			else:
				gloves[k] += Vector2(-side*(153 if ev.kind == "hook" else 99),-327)*sin(pow(p,0.6)*PI)
		else:
			slide += {"down":Vector2(0,-105),"left":Vector2(95,0),"right":Vector2(-95,0)}[ev.action]*sin(p*PI)
	var duel = g.scene=="moon-duel"
	if duel:
		draw_duel(t,phase,note,wind,strike,hit,shake+slide,e,age)
	else:
		box(0,0,540,960,INK)
		for i in 16:
			box(0,110+i*32,540,32,INK.lerp(Color("274273"),i/16.0))
		for side in [-1,1]:
			var x = 270+side*216
			poly([x-28,114,x+28,114,x+139,550,x-135,550],Color(0.4,0.8,1,0.06))
			for i in 4:
				oval(x-33+i*22,132,8,5,WHITE)
		for i in 40:
			oval(i*15,440+sin(i*15)*19,13,28,INK)
		for y in [465,513,561]:
			line(Vector2(0,y),Vector2(540,y),red if y==465 else WHITE,6)
		poly([0,592,540,592,540,860,0,860],Color("233961"))
		for i in 9:
			line(Vector2(270+(i-4)*60,592),Vector2(270+(i-4)*162,860),Color("34517a"))
		rival(Vector2(270,382+sin(phase*TAU)*5)+shake+slide,hit,wind,strike,note)
		if hit > 0:
			burst(Vector2(270,330),hit,gold)
		for k in 2:
			glove(gloves[k]+shake,1.46,k*2-1,mint,(k*2-1)*0.23)
	box(0,0,540,105,INK)
	label(g.title.to_upper(),39,mini(24,int(760.0/g.title.length())),WHITE)
	for k in 2:
		var key = ["player","rival"][k]
		var x = 20+k*260
		box(x,55,240,11,Color("304264"))
		box(x,55,240.0*world.health[key]/g.combat[key],11,mint if not k else red)
		label(("YOU   " if not k else "RIVAL   ")+str(world.health[key]),91,16,WHITE,x+120)
	var cue = LABEL[note]
	if duel:
		cue = {"L":"左闪   A","R":"右闪   D","D":"下蹲   S","*":"拔刀   J / K","+":"连斩   J K J",".":"凝神"}[note]
	if not t or world.result:
		cue = world.result if world.result else ("点击或空格开始" if duel else "SPACE / TAP")
	if hints or not t or world.result:
		box(113,149,314,60,INK)
		label(cue,191,32+int(4*(1-phase)),gold if note in "LRD*" else mint)
	if age < 370:
		box(105,536,330,52,INK)
		var msg = ["FREE","GOOD","GREAT","PERFECT"][e.grade]
		if e.kind in ["uppercut","counter","hook","hurt"]:
			msg = e.kind.to_upper()
		if duel:
			msg={"counter":"拔刀反击","hurt":"受击","uppercut":"三连斩","hook":"横斩"}.get(e.kind,["空挥","命中","精准","完美"][e.grade])
		label(msg+("  -"+str(int(e.damage)) if e.damage else ""),573,30,gold if e.grade == 3 else WHITE)
	box(0,795,540,165,INK)
	line(Vector2(0,841),Vector2(540,841),Color("384565"))
	for i in range(maxi(0,n-3),mini(n+5,world.notes.length())):
		var x = 270+(i-n-phase)*90
		var a = world.notes[i] if not world.resolved.has(i) else "."
		oval(x,841,18,18,Color("24314c") if a=="." else (mint if a=="+" else gold))
		if hints and a!=".":
			label(a,848,19,INK,x)
	draw_arc(Vector2(270,841),23+6*(1-phase),0,TAU,48,WHITE,3,true)
	label("J   左斩                         右斩   K" if duel else "J   LEFT FIST                 RIGHT FIST   K",902,18,mint)
	label("A / D  闪身        S  下蹲        H  提示" if duel else "A / D   DODGE      S   DUCK      H   HINTS",937,16,WHITE)
	draw_back()

func blade(origin,angle,s,c):
	draw_set_transform(origin,angle,Vector2(s,s))
	poly([-7,-1,-6,-123,-2,-188,8,-223,6,-154,7,0],c)
	line(Vector2(5,-6),Vector2(4,-173),WHITE,2)
	box(-21,-5,42,8,gold)
	box(-7,3,14,62,INK)
	for j in 6:
		poly([-6,5+j*9,6,10+j*9,6,14+j*9,-6,9+j*9],red)
	draw_set_transform(Vector2.ZERO)

func draw_duel(t,phase,note,wind,strike,hit,slide,e,age):
	var haze = INK.lerp(mint,0.42)
	var sky = INK.lerp(red,0.13)
	box(0,0,540,960,INK)
	for i in 65:
		box(0,105+i*8,540,8,sky.lerp(haze,i/65.0))
	for j in 6:
		oval(300,354,170-j*10,170-j*10,Color(mint,0.036))
	oval(300,354,111,111,gold.lightened(0.55))
	for j in 4:
		var y = 335+j*45
		var x = 100+fmod(j*167+t*0.008,360)
		oval(x,y,137,5,Color(haze,0.57))
		oval(x-40,y+11,89,2,Color(haze,0.6))
	for j in 3:
		var c = haze.lerp(INK,0.33+j*0.24)
		for i in 9:
			var x = i*86-80
			var y = 442+j*68+sin(i*19.2+j*43.5)*54
			poly([x-118,656,x,y,x+148,656],c)
	for side in [-1,1]:
		draw_set_transform(Vector2(270,0),0,Vector2(side,1))
		var wood = INK.lerp(red,0.55)
		box(186,260,20,419,wood)
		box(201,260,7,419,wood.darkened(0.4))
		box(0,300,237,12,wood)
		box(0,254,224,19,wood)
		poly([0,240,165,240,260,224,238,248,181,259,0,259],INK)
		box(182,589,30,83,INK)
		line(Vector2(222,311),Vector2(222,349),INK,2)
		oval(222,364,13,19,red)
		box(212,343,20,5,INK)
		box(213,381,18,6,INK)
		draw_set_transform(Vector2.ZERO)
	box(0,650,540,148,sky)
	for i in 11:
		line(Vector2(0,653+i*14),Vector2(540,653+i*14),INK,3)
	oval(270,694,158,15,INK)
	var lean = -0.14*hit+0.16*maxf(0,strike) if note in "LRD" else -0.14*hit
	var pos = Vector2(270,457+sin(phase*TAU)*3-23*hit)+slide*0.64
	var robe = Color("19213c")
	draw_set_transform(pos,lean)
	poly([-44,99,-87,220,-112,237,-47,237,0,150,44,239,110,239,73,215,42,102],INK)
	poly([-44,63,-100,199,-24,211,3,173,20,212,103,206,46,73],robe)
	for i in range(-2,3):
		poly([i*14,71,i*37,199,i*37+12,202],INK)
	poly([-29,-45,-84,-11,-113,65,-64,96,-43,73,44,73,112,49,79,-10,28,-45],INK)
	poly([-29,-38,-75,-9,-94,56,-54,74,-48,39,37,57,62,-15,22,-36],robe)
	poly([-40,-26,3,28,43,-34,13,43,-4,43],haze)
	box(-52,62,102,16,red.darkened(0.24))
	poly([-30,-91,31,-91,26,-27,0,-9,-25,-25],INK)
	poly([-21,-61,-3,-57,-7,-54,-22,-57],red)
	poly([21,-61,3,-57,7,-54,22,-57],red)
	poly([-29,-39,26,-31,38,-16,-13,-7,-42,-20],red)
	poly([-27,-29,-102,-50,-162,-33,-113,-34,-74,-13],red)
	poly([-107,-68,-6,-128,106,-68,55,-59,-75,-59],INK)
	poly([-107,-68,-6,-128,106,-68,0,-79],haze)
	for i in range(-4,5):
		line(Vector2(-6,-126),Vector2(i*22,-79+abs(i)*2),robe,2)
	line(Vector2(-107,-68),Vector2(106,-68),gold,3)
	draw_set_transform(Vector2.ZERO)
	var power=wind if note in "LRD*" else 0.0
	var swing=clampf(strike,0,1) if note in "LRD" else 0.0
	var side= -1 if note=="R" else 1
	var hand=pos+Vector2(side*(38+power*74),50-power*82)
	blade(hand,side*(0.94-1.33*power+0.94*swing),0.94+swing*0.42,red if power>0 else WHITE)
	oval(hand.x,hand.y+14,17,14,INK)
	if note=="*":
		draw_arc(pos,76-36*wind,0,TAU,48,gold,4,true)
		line(pos-Vector2(16,0),pos+Vector2(16,0),gold,3)
		line(pos-Vector2(0,16),pos+Vector2(0,16),gold,3)
	for i in 25:
		var x=fmod(154*i+t*0.045,580)-20
		var y=212+fmod(i*81+t*(0.027+i%4*0.01),575)
		oval(x,y,4,2,red.lightened(0.45))
	var slash=0.0
	if e and e.action in ["L","R"] and e.kind!="hurt":
		var span=world.beat*world.cfg.impact.uppercutBeats if e.kind=="uppercut" else 390.0
		slash=sin(PI*clampf(age/span,0,1))*(1 if e.action=="L" else -1)
	blade(Vector2(475-slash*315,777-127*abs(slash)),-0.85+slash*2.16,1.42,mint)
	if hit>0:
		poly([0,621,291,447-16*hit,540,305,266,477+10*hit],Color(WHITE,hit))
		burst(pos,hit,gold)
