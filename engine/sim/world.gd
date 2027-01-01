extends "res://engine/sim/ecs.gd"
var notes: String
var beat: int
var health := {}
var resolved := {}
var cursor := 0
var streak := ""
var last_hit := -2
var uppercuts := 0
var counters := 0

func _init(game: Dictionary):
	cfg = game
	notes = cfg.rhythm.pattern.repeat(int(cfg.rhythm.loops))
	beat = roundi(60000.0 / cfg.rhythm.bpm)
	for id in ["player","rival"]:
		spawn(id, {"health":int(cfg.combat[id])})
	health = column("health")
	schedule(["expire","apply_input"])

func window(note):
	return cfg.rhythm.dodge if note in "LRD" else cfg.rhythm.attack

func emit_event(ms, action, kind, grade, damage, offset):
	if agent_plan:
		run_agents(kind,{"grade":grade,"hp":health.player},ms)
	events.append({"ms":ms, "action":action, "kind":kind, "grade":grade,
		"damage":damage, "offset":offset, "player":health.player, "rival":health.rival})

func damage_to(target, value):
	if take_damage(target, value):
		result = "WIN" if target == "rival" else "KO"

func expire(_action):
	while cursor < notes.length() and now > cursor * beat + window(notes[cursor]):
		var deadline = cursor * beat + int(window(notes[cursor])) + 1
		if not resolved.has(cursor) and notes[cursor] in "LRD":
			damage_to("player", cfg.combat.enemyDamage)
			emit_event(deadline, notes[cursor], "hurt", 0, cfg.combat.enemyDamage, 0)
			if result:
				now = deadline
				return
		cursor += 1
	if now >= notes.length() * beat:
		now = notes.length() * beat
		result = "WIN" if health.player * cfg.combat.rival > health.rival * cfg.combat.player else "TIME"

func apply_input(action):
	if action != "":
		judge(action)

func judge(action):
	var idx = roundi(float(now) / beat)
	var offset = now - idx * beat
	var note = notes[idx] if idx < notes.length() else "."
	var punch = action in ["L","R"]
	var valid = (punch and note in "+*") or {"L":"left","R":"right","D":"down"}.get(note) == action
	if not valid or resolved.has(idx) or abs(offset) > window(note):
		emit_event(now,action,"free",0,0,offset)
		return
	resolved[idx] = true
	var grade = 3 if abs(offset) <= cfg.rhythm.perfect else (2 if abs(offset) <= cfg.rhythm.great else 1)
	if not punch:
		emit_event(now,action,"evade",grade,0,offset)
		return
	var amount = cfg.combat.punch + grade
	var kind = "hit"
	var combo_length = 0
	if note == "*":
		resolved[idx + 1] = true
		counters += 1
		amount += cfg.combat.counterBonus
		kind = "counter"
		streak = ""
	else:
		streak = (streak + action if last_hit == idx - 1 else action).right(3)
		combo_length = streak.length()
		last_hit = idx
		if cfg.combos.has(streak):
			kind = cfg.combos[streak]
			uppercuts += int(kind == "uppercut")
			amount += cfg.combat.comboBonus
			streak = ""
	amount += rule_value("punch",grade,combo_length)
	if agent_plan:
		amount += run_agents("strike",{"grade":grade,"hp":health.player}).get("extra_damage",0)
	damage_to("rival",amount)
	emit_event(now,action,kind,grade,amount,offset)

func report():
	return {"player":health.player, "rival":health.rival, "uppercuts":uppercuts,
		"counters":counters, "events":events, "result":result, "ms":now}
