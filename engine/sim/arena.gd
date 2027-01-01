extends "res://engine/sim/field.gd"

var serial := 0
var kills := 0
var shots := 0
var next_wave := 20
var wave := 0
var next_shot := 0
var immunity := 0
var tick := 0
var direction := Vector2.ZERO
var aim := Vector2.UP
var velocities = column("velocity")

func _init(game):
	setup_field(game)
	spawn("hero",{"position":center(58),"radius":15,"health":int(game.player.hp)})
	schedule(["move_player","reinforce","chase","fire","projectiles","contact","finish"])

func advance(ms: int,action := ""):
	if result or ms < now:
		return
	while tick+STEP <= ms and not result:
		tick += STEP
		super.advance(tick)
	if result:
		return
	now = ms
	if action=="cast":
		record("cast",positions.hero)
		evaluate_objectives()
	elif action:
		direction = Vector2(int("right" in action)-int("left" in action),int("down" in action)-int("up" in action)).normalized()

func record(kind,pos,source=null):
	var event = {"ms":now,"kind":kind,"x":roundi(pos.x),"y":roundi(pos.y),"hp":health.hero}
	if source!=null:
		event["source"] = source
		event["variant"] = column("enemy")[source]
	resolve_event(event)

func archetype(id):
	if cfg.has("variants"):
		return cfg.variants[column("enemy")[id]]
	return cfg.enemy

func move_player(_action):
	slide("hero",direction*cfg.player.speed)

func reinforce(_action):
	if now < next_wave:
		return
	var ports = cfg.enemy.ports
	var pos = center(ports[wave%ports.size()])
	wave += 1
	next_wave += int(cfg.enemy.interval)
	if query(["enemy"]).size() < 48:
		serial += 1
		var variant = (wave-1)%cfg.variants.size() if cfg.has("variants") else 0
		var enemy = cfg.variants[variant] if cfg.has("variants") else cfg.enemy
		spawn(serial,{"enemy":variant,"position":pos,"radius":14,"health":int(enemy.hp)})

func chase(_action):
	navigate_to(positions.hero)
	for id in query(["enemy"]):
		var goal = waypoint(id,positions.hero)
		var delta = goal-positions[id]
		slide(id,delta.limit_length(archetype(id).speed*DT)/DT)

func fire(_action):
	if now < next_shot:
		return
	var distance = INF
	var target = null
	for id in query(["enemy"]):
		var d = positions.hero.distance_squared_to(positions[id])
		if d<distance and visible_from(positions.hero,positions[id],4):
			distance = d
			target = id
	if target == null:
		return
	aim = positions.hero.direction_to(positions[target])
	if aim == Vector2.ZERO:
		aim = Vector2.UP
	next_shot = now+int(cfg.weapon.interval)
	var count = int(cfg.weapon.get("pellets",1))
	var extra=systems_at("volley").get("extra_damage",0)
	for i in count:
		serial += 1
		shots += 1
		var angle = deg_to_rad((i-(count-1)*0.5)*cfg.weapon.get("spread",0))
		spawn(serial,{"position":positions.hero,"velocity":aim.rotated(angle)*cfg.weapon.speed,"radius":4,"damage":int(cfg.weapon.damage)+extra})
	record("shot",positions.hero)

func projectiles(_action):
	var targets = query(["enemy"])
	for id in query(["velocity","damage"]):
		var start = positions[id]
		var motion = velocities[id]*DT
		var first = first_contact(start,motion,radii[id],targets)
		var end = start+motion*first.fraction
		if not open_at(end,radii[id]) or not visible_from(start,end,radii[id]):
			despawn(id)
			continue
		positions[id] = end
		var enemy = first.target
		if enemy==null:
			continue
		despawn(id)
		if take_damage(enemy,column("damage")[id]):
			kills += 1
			points(now,1)
			record("kill",positions[enemy],enemy)
			despawn(enemy)
		else:
			record("hit",positions[enemy])

func contact(_action):
	for id in query(["enemy"]):
		if positions[id].distance_to(positions.hero)>radii[id]+radii.hero:
			continue
		despawn(id)
		systems_at("contact")
		if now<effects.guard:
			record("block",positions.hero,id)
		elif now>=immunity:
			immunity = now+650
			take_damage("hero",archetype(id).get("damage",1))
			record("hurt",positions.hero,id)
			if not health.hero:
				break

func finish(_action):
	if not health.hero:
		result = "KO"
	elif now>=cfg.duration:
		result = "WIN"

func report():
	var state = []
	for id in query(["position"]):
		state.append([str(id),positions[id].x,positions[id].y,health.get(id,0)])
	return with_rules({"ms":now,"result":result,"hp":health.hero,"kills":kills,"score":score,
		"shots":shots,"entities":state,"events":events})
