extends RefCounted

var angle := 0
var power := 4
var dragging := false
var pointer := -2
var origin := Vector2.ZERO

func read(e,in_lobby):
	if e is InputEventKey and e.pressed:
		match e.keycode:
			KEY_ESCAPE:
				return "back" if in_lobby else ""
			KEY_A,KEY_LEFT:
				angle=maxi(-30,angle-3)
			KEY_D,KEY_RIGHT:
				angle=mini(30,angle+3)
			KEY_W,KEY_UP:
				power=mini(5,power+1)
			KEY_S,KEY_DOWN:
				power=maxi(1,power-1)
			KEY_J,KEY_SPACE:
				if not e.echo:
					return "fire:%d:%d"%[angle,power]
		return ""
	if not (e is InputEventMouse or e is InputEventScreenTouch or e is InputEventScreenDrag):
		return ""
	if e.device==InputEvent.DEVICE_ID_EMULATION:
		return ""
	var id=e.index if e is InputEventScreenTouch or e is InputEventScreenDrag else -1
	if e is InputEventMouseButton or e is InputEventScreenTouch:
		if e is InputEventMouseButton and e.button_index!=MOUSE_BUTTON_LEFT:
			return ""
		if e.pressed:
			if in_lobby and e.position.x<70 and e.position.y<50:
				return "back"
			if not dragging:
				origin=e.position
				dragging=true
				pointer=id
			return ""
	if not dragging or pointer!=id:
		return ""
	var pull=e.position-origin
	if pull.length()>=12:
		power=clampi(roundi(pull.length()/28.0),1,5)
		angle=clampi(roundi(rad_to_deg(Vector2.UP.angle_to(-pull))),-30,30)
	if e is InputEventMouseButton or e is InputEventScreenTouch:
		dragging=false
		pointer=-2
		if pull.length()<12:
			return "start"
		if pull.y>0:
			return "fire:%d:%d"%[angle,power]
	return ""
