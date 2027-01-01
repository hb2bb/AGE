extends RefCounted

const KEYS = {KEY_A:"left",KEY_LEFT:"left",KEY_D:"right",KEY_RIGHT:"right",KEY_W:"up",KEY_UP:"up",KEY_S:"down",KEY_DOWN:"down"}
const DIRECTIONS = ["right","down-right","down","down-left","left","up-left","up","up-right"]
var held := {}
var finger := -2
var origin := Vector2.ZERO

func movement(delta):
	if delta.length()<12:
		return "stop"
	return DIRECTIONS[posmod(roundi(delta.angle()/(PI/4)),8)]

func read(e, in_lobby):
	if e is InputEventKey and not e.echo:
		if e.keycode==KEY_ESCAPE and e.pressed and in_lobby:
			return "back"
		if e.keycode in [KEY_SPACE,KEY_K] and e.pressed:
			return "cast"
		if not KEYS.has(e.keycode):
			return ""
		if e.pressed:
			held[e.keycode] = KEYS[e.keycode]
		else:
			held.erase(e.keycode)
		var dirs = held.values()
		return movement(32*Vector2(int("right" in dirs)-int("left" in dirs),int("down" in dirs)-int("up" in dirs)))
	if e.device == InputEvent.DEVICE_ID_EMULATION:
		return ""
	if e is InputEventScreenTouch or e is InputEventMouseButton:
		var index = e.index if e is InputEventScreenTouch else -1
		if e.pressed:
			if in_lobby and e.position.y<52 and e.position.x<70:
				return "back"
			if e.position.y>=856:
				return "cast"
			if finger==-2:
				finger = index
				origin = e.position
				return "start"
		elif finger==index:
			finger = -2
			return "stop"
	elif (e is InputEventScreenDrag and finger==e.index) or (e is InputEventMouseMotion and finger==-1):
		return movement(e.position-origin)
	return ""

