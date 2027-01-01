extends RefCounted

func read(e,in_lobby=false):
	if e is InputEventKey:
		if e.echo:
			return ""
		if in_lobby and e.keycode==KEY_ESCAPE and e.pressed:
			return "back"
		return ("down:" if e.pressed else "up:")+OS.get_keycode_string(e.keycode).to_lower()
	if e.device==InputEvent.DEVICE_ID_EMULATION:
		return ""
	var kind=""
	if e is InputEventMouseButton or e is InputEventScreenTouch:
		if e is InputEventMouseButton and e.button_index!=MOUSE_BUTTON_LEFT:
			return ""
		kind="press" if e.pressed else "release"
		if in_lobby and e.pressed and e.position.x<70 and e.position.y<50:
			return "back"
	elif e is InputEventScreenDrag or (e is InputEventMouseMotion and e.button_mask&MOUSE_BUTTON_MASK_LEFT):
		kind="drag"
	else:
		return ""
	return "%s:%d:%d"%[kind,clampi(int(e.position.x),0,539),clampi(int(e.position.y),0,959)]
