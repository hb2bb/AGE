extends Node

const REGISTRY = {
	"agent":[preload("res://engine/agent_host.gd"),preload("res://engine/view/free.gd")],
	"sling":[preload("res://engine/sim/sling.gd"),preload("res://engine/view/sling.gd")],
	"arena":[preload("res://engine/sim/arena.gd"),preload("res://engine/view/arena.gd")],
	"grid":[preload("res://engine/sim/grid.gd"),preload("res://engine/view/grid.gd")],
	"rhythm-boxing":[preload("res://engine/sim/world.gd"),preload("res://engine/view/ring.gd")],
	"lane-flight":[preload("res://engine/sim/flight.gd"),preload("res://engine/view/flight.gd")]
}
const PACK_INPUT={"agent":preload("res://engine/free_input.gd")}
const Media=preload("res://engine/pack_media.gd")
const ArenaInput = preload("res://engine/arena_input.gd")
var controls = ArenaInput.new()
var embedded := false
var lobby
var World
var Ring
const KEYS = {KEY_A:"left", KEY_LEFT:"left", KEY_D:"right", KEY_RIGHT:"right",
	KEY_S:"down", KEY_DOWN:"down", KEY_J:"L", KEY_K:"R"}
var world
var ring
var song
var sounds = {}
var touches = {}
var preview := ""
var revision := 0
var poll_ms := 0
var live := false
var started := -1
var played := 0
var wraps := 0
var previous := 0.0

func _ready():
	if embedded:
		return
	var args = OS.get_cmdline_user_args()
	var mode = "play" if args.is_empty() else args[0]
	var pkg = JSON.parse_string(FileAccess.get_file_as_string(args[1])) if args.size() > 1 else {
		"game":JSON.parse_string(FileAccess.get_file_as_string("res://games/beat-boxing/game.json"))}
	if mode=="studio":
		var studio = load("res://engine/studio.gd").new()
		studio.catalog = pkg
		studio.host = self
		add_child(studio)
		return
	if mode=="watch":
		preview = args[1]
		revision = int(pkg.revision)
		mode = "play"
		get_window().title = "AGE  /  "+pkg.game.title+"  #"+str(revision)
	if mode == "lobby":
		lobby = preload("res://engine/view/lobby.gd").new()
		lobby.games = pkg.catalog
		lobby.selected.connect(open_game)
		add_child(lobby)
		return
	await launch(pkg,mode,args)

func open_game(index):
	lobby.hide()
	get_viewport().set_input_as_handled()
	launch({"game":lobby.games[index]},"play",[])

func clear_game():
	controls = ArenaInput.new()
	live = false
	started = -1
	touches.clear()
	song.stop()
	song.queue_free()
	for sound in sounds.values():
		sound.stop()
		sound.queue_free()
	sounds.clear()
	ring.queue_free()
	world = null
	played = 0
	wraps = 0
	previous = 0

func back():
	clear_game()
	lobby.show()
	lobby.queue_redraw()

func launch(pkg,mode,args):
	World = REGISTRY[pkg.game.template][0]
	Ring = REGISTRY[pkg.game.template][1]
	world = World.new(pkg.game)
	if mode=="simulate":
		simulate(pkg.game)
		get_tree().quit()
		return
	if mode not in ["replay","stepped","plan","sample","preview"]:
		ring = Ring.new()
		ring.world = world
		if PACK_INPUT.has(pkg.game.template):
			controls=PACK_INPUT[pkg.game.template].new()
			ring.controls=controls
		if pkg.game.template=="sling":
			controls=preload("res://engine/sling_input.gd").new()
			ring.controls=controls
		add_child(ring)
		if lobby:
			ring.in_arcade = true
	if mode == "play":
		live = true
		if pkg.game.template=="agent":
			song=AudioStreamPlayer.new()
			add_child(song)
		else:
			setup_song()
		if pkg.game.has("media"):
			for key in pkg.game.media.sounds:
				var stream=AudioStreamPlayer.new()
				stream.stream=Media.sound(pkg.game.media.sounds[key])
				stream.max_polyphony=4
				add_child(stream)
				sounds[key]=stream
		else:
			for key in ["Dodge","GloveHit","PowerHit","Hurt"]:
				sounds[key] = player(key)
		return
	var finish = int(args[2]) if mode in ["capture","sample"] else int(pkg.replay.until)
	if mode=="preview":
		world.frame()
	var probe_at=0
	for item in pkg.replay.inputs:
		if item[0] > finish:
			break
		if ring or mode=="stepped":
			while world.now + 16 < item[0] and not world.result:
				world.advance(world.now + 16)
		world.advance(int(item[0]),item[1])
		if mode=="preview" and item[0]>=probe_at:
			world.frame()
			probe_at=int(item[0])+250
	if mode=="stepped":
		while world.now+16<finish and not world.result:
			world.advance(world.now+16)
	world.advance(finish)
	if mode=="preview":
		world.frame()
	if ring:
		await RenderingServer.frame_post_draw
		var err = get_viewport().get_texture().get_image().save_png(args[3])
		if err != OK:
			get_tree().quit(1)
			return
	if mode=="sample":
		print("AGE_RESULT " + JSON.stringify(world.snapshot()))
	elif mode=="plan":
		print("AGE_RESULT " + JSON.stringify(world.describe()))
	else:
		print("AGE_RESULT " + JSON.stringify(world.outcome()))
	get_tree().quit()

# A local controller sends one validated request and waits for the resulting snapshot.
func simulate(game):
	var cursor=0
	while true:
		var snapshot=world.snapshot()
		print("AGE_STEP "+JSON.stringify({"state":snapshot.state,"entities":snapshot.entities,
			"time":world.now,"events":world.events.slice(cursor)}))
		cursor=world.events.size()
		var line=OS.read_string_from_stdin()
		if line.is_empty():
			return
		var query=JSON.parse_string(line)
		if not query is Dictionary:
			return
		if query.get("reset",false):
			world=World.new(game)
			cursor=0
		else:
			world.advance(int(query.ms),query.get("action",""))

func setup_song():
	song = player("Pulse")
	song.volume_db = -10
	song.stream.loop_end = roundi(song.stream.get_length() * song.stream.mix_rate)
	song.stream.loop_mode = AudioStreamWAV.LOOP_FORWARD

func player(key):
	var p = AudioStreamPlayer.new()
	p.stream = load("res://engine/assets/" + key + ".wav")
	p.max_polyphony = 4
	add_child(p)
	return p

func clock_ms():
	if not song.stream:
		return maxi(world.now,Time.get_ticks_msec()-started)
	var pos = song.get_playback_position()
	if pos < previous - 1:
		wraps += 1
	previous = pos
	var clock = pos + wraps * song.stream.get_length() + AudioServer.get_time_since_last_mix() - AudioServer.get_output_latency()
	return maxi(world.now, roundi(clock * 1000) if song.playing else Time.get_ticks_msec() - started)

func poll_preview():
	poll_ms = Time.get_ticks_msec()+250
	var pkg = JSON.parse_string(FileAccess.get_file_as_string(preview))
	if not pkg or int(pkg.revision)<=revision:
		return
	var running = started>=0 and not world.result
	clear_game()
	revision = int(pkg.revision)
	launch(pkg,"play",[])
	get_window().title = "AGE  /  "+pkg.game.title+"  #"+str(revision)
	if running:
		started = Time.get_ticks_msec()
		if song.stream:
			song.play()

func _process(_delta):
	if preview and Time.get_ticks_msec()>=poll_ms:
		poll_preview()
	if not live or started < 0:
		return
	if world.result:
		song.stop()
		return
	world.advance(clock_ms())
	feedback()
	ring.queue_redraw()

func feedback():
	while played < world.events.size():
		var e = world.events[played]
		played += 1
		if world.cfg.has("media"):
			if sounds.has(e.kind):
				sounds[e.kind].pitch_scale=clampf(e.get("pitch",1.0),0.25,3.0)
				sounds[e.kind].play()
			continue
		if world.cfg.template=="sling":
			sounds[{"launch":"Dodge","hit":"GloveHit","break":"PowerHit"}[e.kind]].play()
			continue
		if world.cfg.template=="arena":
			var sound = {"hurt":"Hurt","kill":"GloveHit","cast":"PowerHit","block":"Dodge"}.get(e.kind)
			if sound:
				sounds[sound].play()
			continue
		if e.kind in ["cast","block"]:
			sounds["PowerHit" if e.kind=="cast" else "Dodge"].play()
			continue
		if world.cfg.template == "grid":
			var cue = {"hurt":"Hurt","collect":"GloveHit","heal":"GloveHit","pulse":"PowerHit","shield":"Dodge","dash":"Dodge","block":"Dodge"}.get(e.kind)
			if cue:
				sounds[cue].play()
			continue
		if world.cfg.template == "lane-flight":
			sounds[{"move":"Dodge","collect":"GloveHit","hurt":"Hurt"}[e.kind]].play()
			continue
		var key = "Dodge" if e.action in ["left","right","down"] else "GloveHit"
		if e.kind == "hurt":
			key = "Hurt"
		elif e.grade == 3 or e.damage > 5:
			key = "PowerHit"
		sounds[key].volume_db = 0 if e.kind == "hurt" else [-13,-7,-3,0][e.grade]
		sounds[key].play()

func _input(e):
	if not live:
		return
	var action = ""
	if PACK_INPUT.has(world.cfg.template):
		action=controls.read(e,lobby!=null)
		if (world.result or started<0) and (action.begins_with("up:") or action.begins_with("drag:") or action.begins_with("release:")):
			return
		if world.result and action!="back":
			action="start" if action else ""
		ring.queue_redraw()
		if action=="back":
			back()
			return
		if not action:
			return
	elif world.cfg.template=="sling":
		action=controls.read(e,lobby!=null)
		ring.queue_redraw()
		if action=="back":
			back()
			return
		if not action:
			return
	elif world.cfg.template=="arena":
		action = controls.read(e, lobby!=null)
		if action=="back":
			back()
			return
		if action=="" or (world.result and (action=="stop" or e is InputEventScreenDrag or e is InputEventMouseMotion or (e is InputEventKey and not e.pressed))):
			return
	elif e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_ESCAPE and lobby:
			back()
			return
		if e.keycode == KEY_H:
			ring.hints = not ring.hints
			ring.queue_redraw()
		if e.keycode == KEY_K and world.cfg.has("logic") and world.can_cast:
			action = "cast"
		elif world.cfg.template == "grid":
			action = {KEY_W:"up", KEY_UP:"up", KEY_J:"skill",KEY_SPACE:"skill"}.get(e.keycode,KEYS.get(e.keycode,""))
			if not action:
				return
		else:
			if e.keycode != KEY_SPACE and not KEYS.has(e.keycode):
				return
			action = KEYS.get(e.keycode,"")
	elif e is InputEventScreenTouch or e is InputEventMouseButton:
		if e.device == InputEvent.DEVICE_ID_EMULATION:
			return
		var id = e.index if e is InputEventScreenTouch else -1
		if e.pressed:
			touches[id] = e.position
			return
		if not touches.has(id):
			return
		var origin = touches[id]
		touches.erase(id)
		var d = e.position - origin
		if lobby and origin.x < 70 and origin.y < 50 and d.length() < 32:
			back()
			return
		if world.cfg.has("logic") and world.can_cast and d.length()<32 and ring.cast_area().has_point(origin):
			action = "cast"
		elif world.cfg.template == "grid":
			if d.length()<32 and origin.y>=813:
				action = "skill"
			else:
				if d.length()<32:
					d = origin-ring.center(world.cells.hero)
				action = ("left" if d.x<0 else "right") if abs(d.x)>abs(d.y) or world.cfg.movement=="horizontal" else ("up" if d.y<0 else "down")
		elif d.length() < 32:
			action = "L" if origin.x < 270 else "R"
		elif abs(d.x) > abs(d.y):
			action = "left" if d.x < 0 else "right"
		elif d.y > 0:
			action = "down"
		else:
			return
	else:
		return
	if started < 0 or world.result:
		if world.result and world.cfg.template=="arena":
			controls = ArenaInput.new()
			action = controls.read(e, lobby!=null)
		if world.result or not PACK_INPUT.has(world.cfg.template):
			world = World.new(world.cfg)
		ring.world = world
		played = 0
		wraps = 0
		previous = 0
		started = Time.get_ticks_msec()
		if song.stream:
			song.play()
		if (world.cfg.template=="sling" and action.begins_with("fire:")) or (PACK_INPUT.has(world.cfg.template) and action!="start"):
			world.advance(0,action)
			feedback()
		if world.cfg.template=="arena" and action not in ["start","cast"]:
			world.advance(0,action)
	elif action and action!="start":
		if world.cfg.template == "lane-flight":
			action = {"L":"left","R":"right"}.get(action,action)
		world.advance(clock_ms(),action)
		feedback()
		if world.result:
			song.stop()
	ring.queue_redraw()
