extends SceneTree

func _initialize():
	call_deferred("check_live")

func key(code):
	var ev = InputEventKey.new()
	ev.keycode = code
	ev.pressed = true
	Input.parse_input_event(ev)
	Input.flush_buffered_events()
	ev = ev.duplicate()
	ev.pressed = false
	Input.parse_input_event(ev)
	Input.flush_buffered_events()

func gesture(start, finish):
	for pressed in [true,false]:
		var ev = InputEventScreenTouch.new()
		ev.pressed = pressed
		ev.position = root.get_final_transform() * (start if pressed else finish)
		Input.parse_input_event(ev)
		Input.flush_buffered_events()

func check_live():
	var arcade = load("res://engine/arcade.tscn").instantiate()
	root.add_child(arcade)
	await process_frame
	key(KEY_SPACE)
	await create_timer(0.2).timeout
	key(KEY_J)
	key(KEY_K)
	key(KEY_A)
	key(KEY_D)
	key(KEY_S)
	gesture(Vector2(90,200),Vector2(90,200))
	gesture(Vector2(440,200),Vector2(440,200))
	gesture(Vector2(270,200),Vector2(120,200))
	gesture(Vector2(270,200),Vector2(400,200))
	gesture(Vector2(270,200),Vector2(270,400))
	var actions = []
	for e in arcade.world.events:
		actions.append(e.action)
	print([actions,arcade.world.now,arcade.song.stream.get_length()])
	var ok = actions == ["L","R","left","right","down","L","R","left","right","down"] and arcade.world.now > 0 and arcade.song.playing and arcade.sounds.Dodge.playing and arcade.sounds.GloveHit.playing
	arcade.set_process(false)
	arcade.song.stop()
	for sound in arcade.sounds.values():
		sound.stop()
	await create_timer(0.2).timeout
	arcade.queue_free()
	await process_frame
	quit(0 if ok else 1)
