extends "res://engine/sim/ecs.gd"

var score := 0
var reward_index := 0
var attributes := {}
var effects := {"guard":0,"double":0}
var cooldowns := {}
var rules := []
var can_cast := false

func configure(game):
	cfg = game
	if game.has("logic"):
		attributes = game.logic.attributes.duplicate()
		rules = game.logic.rules
		for rule in rules:
			if rule.on == "cast":
				can_cast = true

func points(ms, amount):
	reward_index += 1
	score += int(amount) * (2 if ms < effects.double else 1) + rule_value("reward",reward_index,int(ms<effects.double))

func matches(condition):
	var current = attributes[condition.attribute]
	match condition.op:
		"eq": return current == condition.value
		"lte": return current <= condition.value
		_: return current >= condition.value

func actor_facts():
	var actor=agent_plan.actor
	var facts={"hp":_columns.health[actor],"score":score,"guarded":int(now<effects.guard)}
	if actor=="ship":
		facts["lane"]=_columns.lane[actor]
	if cfg.template=="grid":
		var cell=_columns.cell[actor]
		facts["col"]=cell%7
		facts["row"]=int(cell/7)
	return facts

func systems_at(phase,commit=true):
	if not agent_plan or not agent_plan.phases.has(phase):
		return {}
	var out=run_agents(phase,actor_facts())
	if commit:
		apply_effects(out)
	return out

func apply_effects(out):
	if out.get("guard",0)>0:
		effects.guard=maxi(effects.guard,now+100*out.guard)
	if out.get("double_score",0)>0:
		effects.double=maxi(effects.double,now+100*out.double_score)

func resolve_event(event):
	var ms = event.ms
	var applied = []
	for index in rules.size():
		var rule = rules[index]
		if rule.on != event.kind or ms < cooldowns.get(index,0):
			continue
		if rule.has("when") and not matches(rule.when):
			continue
		for action in rule.actions:
			if action.has("add"):
				attributes[action.add] = clampi(int(attributes[action.add]+action.value),0,9999)
			elif action.has("status"):
				effects[action.status] = maxi(effects[action.status], ms+int(action.ms))
			else:
				score += int(action.bonus)
		cooldowns[index] = ms+int(rule.get("cooldown",0))
		applied.append(index)
	if event.kind=="cast" and applied.is_empty():
		return
	if applied:
		event["rules"] = applied
		event["attributes"] = attributes.duplicate()
		event["effects"] = effects.duplicate()
	event["score"] = score
	events.append(event)
	systems_at(event.kind)

func with_rules(data):
	if rules:
		data["attributes"] = attributes.duplicate()
		data["effects"] = effects.duplicate()
		data["cooldowns"] = cooldowns.duplicate()
	return data
