extends RefCounted
# The only connection between the game VM and Godot. JS never receives engine objects.
var cfg
var now=0
var events=[]
var state={}
var result=""
var io
var fault=""
var systems=["input → simulation.js","update × 60 Hz","emit → assets.js","snapshot → view.js"]

func _init(game):
	cfg=game
	var exe=preload("res://engine/runtime_path.gd").python()
	var proc=OS.execute_with_pipe(exe,["-I","-u",ProjectSettings.globalize_path("res://agent/js_worker.py")],true)
	io=proc.get("stdio")
	var vm={"simulation":game.simulation,"config":game.config}
	if game.has("view"):
		vm.view=game.view
		vm.media={"sprites":game.media.sprites.keys()}
	sync_state({"game":vm})

func _notification(what):
	if what==NOTIFICATION_PREDELETE and io:
		io.close()

func fail(reason):
	fault=str(reason)
	push_error(fault)
	result="ERROR"
	return {}

func request(obj):
	if fault:
		return {}
	if not io:
		return fail("Cannot start game worker")
	io.store_string(JSON.stringify(obj)+"\n")
	io.flush()
	var n=io.get_32()
	if n<=0 or n>950000:
		return fail("Game worker unavailable. Check QuickJS installation.")
	var buf=PackedByteArray()
	while buf.size()<n:
		var chunk=io.get_buffer(n-buf.size())
		if chunk.is_empty():
			return fail("Incomplete game frame")
		buf.append_array(chunk)
	var response=JSON.parse_string(buf.get_string_from_utf8())
	if not response is Dictionary or response.has("error"):
		return fail(response.get("error","invalid game data") if response else "invalid response")
	return response

func sync_state(obj):
	var reply=request(obj)
	if not reply:
		return
	state=reply.state
	now=int(reply.time)
	result=state.get("result","")
	events.append_array(reply.events)
	if events.size()>30000:
		fail("Event history limit")

func advance(ms,action=""):
	if result:
		return
	while now+500<ms and not result:
		sync_state({"ms":now+500})
	if not result:
		sync_state({"ms":int(ms),"action":action})

func frame():
	return request({"draw":true}).get("commands",[])

func summary():
	var info={}
	for key in state:
		if typeof(state[key]) in [TYPE_STRING,TYPE_FLOAT,TYPE_BOOL,TYPE_INT]:
			info[key]=state[key]
	info["result"]=result
	info["ms"]=now
	return info

func outcome():
	var out=summary()
	out["events"]=events
	out["data"]=state
	return out

func describe():
	return {"systems":systems,"sprites":cfg.media.sprites.keys(),"sounds":cfg.media.sounds.keys(),"controls":cfg.controls}

func snapshot():
	var rows=[]
	if state.get("entities") is Array:
		for item in state.entities:
			if item is Dictionary:
				var c=item.duplicate()
				if typeof(c.get("x")) in [TYPE_INT,TYPE_FLOAT] and typeof(c.get("y")) in [TYPE_INT,TYPE_FLOAT]:
					c.position=[c.x,c.y]
				rows.append({"id":str(c.get("id",rows.size())),"components":c})
	if rows.is_empty():
		rows.append({"id":"game","components":summary()})
	return {"ms":now,"state":summary(),"systems":systems,"entities":rows,"events":events.slice(-12)}
