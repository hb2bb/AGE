extends "res://engine/sim/rules.gd"

const LEAD := 1500
var period: int
var rows: Array
var next := 0
var crossing := 0
var lanes
var shields

func _init(game):
	configure(game)
	period = int(game.track.interval)
	rows = game.track.rows
	spawn("ship", {"lane":1, "health":int(game.track.shields)})
	lanes = column("lane")
	shields = column("health")
	schedule(["launch","cross","steer"])
	advance(0)

func advance(ms: int, action := ""):
	if result or ms < now:
		return
	# Resolve each crossing before allowing later rows to spawn.
	while crossing < rows.size() and crossing*period+LEAD <= ms:
		var due = crossing*period+LEAD
		crossing += 1
		super.advance(due)
		if result:
			return
	super.advance(ms,action)

func launch(_action):
	while next < rows.size() and next*period <= now:
		for lane in 3:
			var token = rows[next][lane]
			if token != ".":
				spawn(next*3+lane, {"lane":lane, "due":next*period+LEAD, "token":token})
		next += 1

func record(ms, kind):
	resolve_event({"ms":ms,"kind":kind,"lane":lanes.ship,"score":score,"shields":shields.ship})

func cross(_action):
	for id in query(["due","lane","token"]):
		var due = column("due")[id]
		if due > now:
			break
		despawn(id)
		if result or lanes[id] != lanes.ship:
			continue
		if column("token")[id] == "X":
			systems_at("contact")
			if due < effects.guard:
				record(due,"block")
			else:
				take_damage("ship",1)
				record(due,"hurt")
			if shields.ship == 0:
				result = "CRASH"
				now = due
		else:
			points(due,1)
			record(due,"collect")
	var end = (rows.size()-1)*period+LEAD
	if not result and now >= end:
		now = end
		result = "CLEAR"

func steer(action):
	if action == "cast":
		record(now,"cast")
	if action in ["left","right"]:
		var target = clampi(lanes.ship + (-1 if action == "left" else 1),0,2)
		if target != lanes.ship:
			lanes.ship = target
			record(now,"move")

func report():
	var objects = []
	for id in query(["due","token","lane"]):
		objects.append([id,lanes[id],column("token")[id],column("due")[id]])
	return with_rules({"entities":objects,"lane":lanes.ship,"score":score,"shields":shields.ship,"events":events,"result":result,"ms":now})
