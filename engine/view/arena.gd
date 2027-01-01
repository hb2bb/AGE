extends "res://engine/view/canvas.gd"

var mint
var red
var gold
var textures := {}

func custom(role,pos):
	if not world.cfg.get("texture",{}).has(role):
		return false
	if not textures.has(role):
		var key = world.cfg.texture[role]
		var asset = JSON.parse_string(FileAccess.get_file_as_string("res://framework/textures/"+key+".json"))
		var bitmap = Image.new()
		if bitmap.load_png_from_buffer(Marshalls.base64_to_raw(asset.png))!=OK:
			push_error("Invalid registered texture")
			return false
		textures[role] = [ImageTexture.create_from_image(bitmap),int(asset.frames),int(asset.frameMs)]
	var item = textures[role]
	var source = item[0].get_size()
	source.x /= item[1]
	var frame = int(world.now/item[2])%item[1]
	var size = source*44.0/maxf(source.x,source.y)
	draw_texture_rect_region(item[0],Rect2(pos-size/2,size),Rect2(frame*source.x,0,source.x,source.y))
	return true

func barrier(p):
	draw_set_transform(p)
	box(-28,-26,56,59,Color("080f20"))
	box(-27,-29,54,51,Color("465770"))
	box(-26,-29,52,4,Color("7089a1"))
	box(-22,-23,44,39,Color("283952"))
	for side in [-1,1]:
		line(Vector2(-18,side*14-4),Vector2(18,-side*14-4),Color("405373"),5)
		for h in [-20,13]:
			box(19*side-2,h,4,4,Color("8296a8"))
	box(-16,23,32,4,Color("192941"))
	for i in 4:
		box(-15+i*8,23,4,3,gold)
	draw_set_transform(Vector2.ZERO)

func bug(id,p,t):
	var enemy = world.archetype(id)
	var base_color = red
	red = Color(enemy.get("color",world.cfg.palette[1]))
	oval(p.x,p.y+9,19,11,Color("0a1021"))
	if not custom("enemy",p):
		draw_set_transform(p,p.direction_to(world.positions.hero).angle())
		for d in [-1,1]:
			for j in 3:
				var x = -11+j*9
				line(Vector2(x,0),Vector2(x-4+sin(t*0.023+j)*3,17*d),red,3)
			poly([3,5*d,8,14*d,19,12*d,12,7*d],red)
		oval(-3,0,15,13,INK)
		oval(-4,0,12,11,red.darkened(0.42))
		poly([-15,0,-7,-10,1,-8,-4,0,1,8,-7,10],red)
		oval(6,0,5,7,red)
		oval(8,0,3,4,WHITE)
		draw_set_transform(Vector2.ZERO)
	if world.health[id] < enemy.hp:
		box(p.x-13,p.y-25,26,4,INK)
		box(p.x-13,p.y-25,26*world.health[id]/enemy.hp,4,red)
	red = base_color

func hero(p,t):
	oval(p.x,p.y+12,24,12,INK)
	if t < world.effects.guard or t < world.immunity:
		var c = mint if t<world.effects.guard else red
		draw_circle(p,32,Color(c,0.16))
		draw_arc(p,32+sin(t*0.025)*2,0,TAU,48,c,3,true)
	draw_set_transform(p,world.aim.angle())
	box(7,-6,29,12,INK)
	box(10,-4,24,8,Color("7d9bb4"))
	box(21,-3,14,5,gold)
	if t < world.next_shot-world.cfg.weapon.interval+85:
		poly([36,-8,56,0,36,8],gold)
	draw_set_transform(Vector2.ZERO)
	if world.cfg.has("skin"):
		draw_skin(p,4)
	elif not custom("hero",p):
		draw_set_transform(p,world.aim.angle())
		for side in [-1,1]:
			oval(-2,14*side,12,7,INK)
			oval(-2,14*side,9,5,mint)
		oval(0,0,17,16,INK)
		oval(-2,0,14,14,WHITE)
		oval(3,0,10,13,Color("245673"))
		oval(6,0,6,10,INK)
		box(7,-7,3,14,mint)
		box(-13,-3,6,6,mint)
		draw_set_transform(Vector2.ZERO)

func _draw():
	var t = world.now
	var g = world.cfg
	mint = Color(g.palette[0])
	red = Color(g.palette[1])
	gold = Color(g.palette[2])
	box(0,0,540,960,INK)
	box(13,123,514,738,Color("43536d"))
	for cell in 117:
		var p = world.center(cell)
		box(p.x-28,p.y-28,56,56,Color("121d31"))
		box(p.x-27,p.y-27,54,54,Color("1b2940") if cell%3 else Color("1e2d44"))
		box(p.x-24,p.y-24,3,3,Color("38445b"))
		if cell in g.enemy.ports:
			draw_arc(p,19,0,TAU,6,Color(red,0.38),2)
			draw_arc(p,11,0,TAU,6,Color(red,0.26),2)
	var hub = world.center(58)
	for rad in [82,90]:
		draw_arc(hub,rad,0,TAU,64,Color("304865"),3,true)
	for side in [-1,1]:
		line(hub+Vector2(100*side,0),hub+Vector2(68*side,0),Color("476078"),3)
		line(hub+Vector2(0,100*side),hub+Vector2(0,68*side),Color("476078"),3)
	for cell in world.walls:
		barrier(world.center(cell))
	var port = world.center(g.enemy.ports[world.wave%g.enemy.ports.size()])
	draw_arc(port,18+6*sin(t*0.02),0,TAU,6,red,3)
	for id in world.query(["enemy"]):
		bug(id,world.positions[id],t)
	for id in world.query(["velocity"]):
		var p = world.positions[id]
		line(p-world.velocities[id]*0.042,p,gold,4)
		draw_circle(p,5,WHITE)
	for i in range(world.events.size()-1,-1,-1):
		var e = world.events[i]
		var age = t-e.ms
		if age>220:
			break
		if e.kind in ["hit","kill","hurt","block"]:
			var p = Vector2(e.x,e.y)
			var c = gold if e.kind=="hit" else red
			for j in 8:
				var d = Vector2.from_angle(j*TAU/8+0.25)
				line(p+d*(age*0.14),p+d*(age*0.14+9),Color(c,1-age/220.0),3)
	hero(world.positions.hero,t)
	box(0,0,540,118,INK)
	label(g.title.to_upper(),42,mini(28,int(680.0/g.title.length())),WHITE)
	label("HP  %02d"%world.health.hero,88,20,mint,74)
	label("KILLS  %02d"%world.kills,88,19,gold,270)
	label("%02d SEC"%ceili((g.duration-t)/1000.0),88,19,WHITE,459)
	box(18,103,504,6,Color("26334d"))
	box(18,103,504*t/g.duration,6,mint)
	label("WASD  /  DRAG",903,18,WHITE,130)
	label("AUTO FIRE",929,15,mint,130)
	draw_rules()
	if not t or world.result:
		box(69,412,402,151,INK)
		box(69,412,402,4,mint)
		label(world.result if world.result else "TAP / SPACE",474,32,mint)
		var hint = "FOLLOW THE OBJECTIVES" if g.has("objectives") else "SURVIVE  %d SECONDS"%int(g.duration/1000)
		label("PLAY AGAIN" if world.result else hint,516,18,WHITE)
	draw_back()
