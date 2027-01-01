extends RefCounted

var cfg: Dictionary
var now := 0
var result := ""
var events := []
var _columns := {}
var _entities := {}
var _pending := []
var _systems := []
var objective := 0
var progress := 0
var _event_cursor := 0
var agent_plan := {}
var agent_trace := []

func column(key):
	if not _columns.has(key):
		_columns[key] = {}
	return _columns[key]

func spawn(id, components):
	_pending.append([id, components])

func despawn(id):
	_pending.append([id, null])

func _flush():
	for cmd in _pending:
		var id = cmd[0]
		if cmd[1] == null:
			_entities.erase(id)
			for values in _columns.values():
				values.erase(id)
		else:
			assert(not _entities.has(id))
			_entities[id] = true
			for key in cmd[1]:
				column(key)[id] = cmd[1][key]
	_pending.clear()

func take_damage(id, amount):
	var hp = column("health")
	hp[id] = maxi(0, hp[id] - int(amount))
	return hp[id] == 0

func query(keys):
	var ids = []
	for id in _entities:
		var matches = true
		for key in keys:
			if not _columns.has(key) or not _columns[key].has(id):
				matches = false
				break
		if matches:
			ids.append(id)
	return ids

func schedule(systems):
	_flush()
	if cfg.has("agent_systems"):
		agent_plan=cfg.agent_systems
		var actor=agent_plan.actor
		if actor=="launcher":
			spawn(actor,{})
			_flush()
		assert(_entities.has(actor))
		for field in agent_plan.fields:
			column(field)[actor]=0
		for phase in agent_plan.phases:
			for system in agent_plan.phases[phase]:
				system = system.duplicate()
				system.erase("values")
				system.erase("sizes")
				system["calls"]=0
				agent_trace.append(system)
	for method in systems:
		assert(has_method(method))
		_systems.append(method)

func describe():
	var counts = {}
	for key in _columns:
		counts[key] = _columns[key].size()
	var description = {"template":cfg.template,"systems":_systems.duplicate(),"modules":cfg.modules,
		"components_at_replay_end":counts,"entity_count":_entities.size(),"ms":now}
	if agent_plan:
		description["agent_systems"]=agent_trace.duplicate(true)
	return description

# One bounded traversal per semantic event. No arbitrary dispatch or structural writes.
func system_value(system,facts):
	var index=0
	for i in system.reads.size():
		var field=system.reads[i]
		var value=_columns[field][agent_plan.actor] if field.begins_with("state_") else facts[field]
		var width=int(system.sizes[i])
		index=index*width+clampi(value,0,width-1)
	return int(system.values[index])

func run_agents(phase,facts,stamp=-1):
	var outputs={}
	if not agent_plan or not agent_plan.phases.has(phase):
		return outputs
	var actor=agent_plan.actor
	for system in agent_plan.phases[phase]:
		var answer=system_value(system,facts)
		if system.write.begins_with("state_"):
			column(system.write)[actor]=answer
		else:
			outputs[system.write]=answer
		for row in agent_trace:
			if row.name==system.name:
				row.calls+=1
				row["last_ms"]=now if stamp<0 else stamp
				row["value"]=answer
				break
	return outputs

func agent_state():
	var fields={}
	if agent_plan:
		for key in agent_plan.fields:
			fields[key]=_columns[key][agent_plan.actor]
	return fields

func snapshot():
	var data = describe()
	var entities = []
	for id in _entities:
		var components = {}
		for key in _columns:
			if _columns[key].has(id):
				var value = _columns[key][id]
				components[key] = [value.x,value.y] if value is Vector2 else value
		entities.append({"id":id,"components":components})
	data["entities"] = entities
	var summary = outcome()
	for key in ["events","entities","tokens","cells"]:
		summary.erase(key)
	data["state"] = summary
	data["events"] = events.slice(maxi(0,events.size()-10))
	return data.duplicate(true)

# Pure functions are compiled by the host. The simulation cannot execute guest scripts.
func rule_value(key, first, second, fallback=0):
	var tables=cfg.get("tables",{})
	if not tables.has(key):
		return fallback
	var rows=tables[key]
	var row=rows[clampi(first,0,rows.size()-1)]
	return int(row[clampi(second,0,row.size()-1)])

func evaluate_objectives():
	if not cfg.has("objectives"):
		return
	while _event_cursor < events.size() and objective < cfg.objectives.size():
		var event = events[_event_cursor]
		_event_cursor += 1
		var current = cfg.objectives[objective]
		if current.event != event.kind:
			continue
		progress += 1
		if progress >= current.count:
			progress = 0
			objective += 1
	if result not in ["KO","CRASH"]:
		if objective == cfg.objectives.size():
			result = "WIN"
		elif result in ["WIN","CLEAR"]:
			result = "TIME"

func outcome():
	var data = call("report")
	if agent_plan:
		data["agent_state"]=agent_state()
		data["system_calls"]={}
		for row in agent_trace:
			data.system_calls[row.name]=row.calls
	if cfg.has("objectives"):
		data["objective"] = objective
		data["progress"] = progress
	return data

func advance(ms: int, action := ""):
	if result or ms < now:
		return
	now = ms
	for method in _systems:
		call(method, action)
		_flush()
		if result:
			break
	evaluate_objectives()
