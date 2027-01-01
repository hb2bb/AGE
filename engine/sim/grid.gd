extends "res://engine/sim/rules.gd"

const DIR = {"left":-1,"right":1,"up":-7,"down":7}
var cells
var tokens
var hp
var walls := {}
var serial := 0
var step := 0
var ready_at := 0
var heading := 0
var crossing := []

func _init(game):
	configure(game)
	cells = column("cell")
	tokens = column("token")
	hp = column("health")
	var board = "".join(game.board)
	for cell in board.length():
		var c = board[cell]
		if c == "@":
			spawn("hero",{"cell":cell,"health":int(game.get("health",1))})
		elif c == "#":
			walls[cell] = true
		elif c != ".":
			create(c,cell)
	var methods = ["move_hero"]
	if "skill" in game.modules:
		methods.append("use_skill")
	if "patrol" in game.modules:
		methods.append("patrol")
	if "spawn" in game.modules:
		methods.append("generate")
	methods.append_array(["collide","finish"])
	schedule(methods)

func create(token,cell):
	serial += 1
	spawn(serial,{"cell":cell,"token":token})

func advance(ms: int, action := ""):
	if result or ms < now:
		return
	var target = mini(ms,int(cfg.goal.duration))
	while not result and (step+1)*cfg.tick <= target:
		step += 1
		super.advance(int(step*cfg.tick),"@tick")
	if result:
		return
	if target == cfg.goal.duration:
		super.advance(target,"")
	elif action:
		super.advance(target,action)
	else:
		now = target

func record(kind,cell):
	resolve_event({"ms":now,"kind":kind,"cell":cell,"hp":hp.hero,"score":score})

func valid(cell,delta):
	var dest = cell+delta
	return dest >= 0 and dest < 63 and not walls.has(dest) and abs(dest%7-cell%7)<=1

func move_hero(action):
	if action == "cast":
		record("cast",cells.hero)
	if not DIR.has(action) or (cfg.movement=="horizontal" and abs(DIR[action])==7):
		return
	if valid(cells.hero,DIR[action]):
		heading=DIR[action]
		cells.hero += heading
		record("move",cells.hero)

func distance(a,b):
	return abs(a%7-b%7)+abs(int(a/7)-int(b/7))

func pulse(radius):
	for id in query(["cell","token"]):
		if distance(cells.hero,cells[id])<=radius and cfg.objects[tokens[id]].effect=="damage":
			despawn(id)

func dash_path(steps):
	var path=[]
	var origin=cells.hero
	if heading!=0:
		for i in steps:
			if not valid(origin,heading):
				break
			origin+=heading
			path.append(origin)
	return path

# Skill-phase functions only return commands. Inspection does not count as a cast.
func skill_hint():
	var intent={}
	if agent_plan and agent_plan.phases.has("skill"):
		var facts=actor_facts()
		for system in agent_plan.phases.skill:
			intent[system.write]=system_value(system,facts)
	return intent

func system_skill():
	var commands=systems_at("skill",false)
	var kind=""
	var start=cells.hero
	if commands.has("dash"):
		crossing=dash_path(commands.dash)
		if crossing.is_empty():
			return
		kind="dash"
	elif commands.has("pulse"):
		if commands.pulse<=0:
			return
		pulse(commands.pulse)
		kind="pulse"
	elif commands.get("guard",0)>0:
		kind="shield"
	else:
		return
	apply_effects(commands)
	ready_at=now+int(cfg.skill.cooldown*cfg.tick)
	systems_at("used")
	record(kind,cells.hero if crossing.is_empty() else crossing.back())
	events.back()["origin"]=start

func use_skill(action):
	if action != "skill" or now < ready_at:
		return
	if cfg.skill.type=="system":
		system_skill()
		return
	ready_at = now+int(cfg.skill.cooldown*cfg.tick)
	if cfg.skill.type == "shield":
		effects.guard = maxi(effects.guard,now+int(cfg.skill.power*cfg.tick))
	else:
		pulse(cfg.skill.power)
	record(cfg.skill.type,cells.hero)

func chase_map():
	var pending = [cells.hero]
	var route = {}
	route[cells.hero] = cells.hero
	while pending:
		var cell = pending.pop_front()
		for d in DIR.values():
			if valid(cell,d) and not route.has(cell+d):
				route[cell+d] = cell
				pending.append(cell+d)
	return route

func patrol(action):
	if action != "@tick":
		return
	var route = {}
	for id in query(["cell","token"]):
		var motion = cfg.objects[tokens[id]].motion
		if motion == "chase":
			if route.is_empty():
				route = chase_map()
			cells[id] = route.get(cells[id],cells[id])
		elif motion != "still":
			var delta = {"fall":7,"rise":-7,"left":-1,"right":1}[motion]
			if valid(cells[id],delta):
				cells[id] += delta
			else:
				despawn(id)

func generate(action):
	if action != "@tick":
		return
	for source in cfg.spawners:
		var elapsed = step-int(source.start)
		if elapsed >= 0 and elapsed%int(source.every)==0:
			var index = int(elapsed/source.every)%source.cells.size()
			create(source.token,int(source.cells[index]))

func collide(_action):
	if crossing.is_empty():
		collide_cell(cells.hero)
	else:
		# Dash cells are strictly monotone, so a pending removal cannot be hit twice.
		for cell in crossing:
			cells.hero=cell
			collide_cell(cell)
			if not hp.hero:
				break
		crossing.clear()

func collide_cell(cell):
	for id in query(["cell","token"]):
		if cells[id] != cell:
			continue
		var rule = cfg.objects[tokens[id]]
		despawn(id)
		match rule.effect:
			"damage":
				systems_at("contact")
				if now < effects.guard:
					record("block",cells.hero)
				else:
					take_damage("hero",rule.value)
					record("hurt",cells.hero)
			"score":
				points(now,rule.value)
				record("collect",cells.hero)
			"heal":
				hp.hero = mini(int(cfg.health),hp.hero+int(rule.value))
				record("heal",cells.hero)
		if hp.hero == 0:
			break

func finish(_action):
	if hp.hero == 0:
		result = "KO"
	elif cfg.goal.type == "score" and score >= cfg.goal.target:
		result = "WIN"
	elif now >= cfg.goal.duration:
		result = "WIN" if cfg.goal.type=="survive" else "TIME"

func report():
	return with_rules({"cell":cells.hero,"score":score,"hp":hp.hero,"result":result,"ms":now,
		"events":events,"ready":ready_at,"protected":effects.guard,"cells":cells.duplicate(),"tokens":tokens.duplicate()})
