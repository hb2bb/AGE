extends "res://tests/live.gd"

func check_live():
	var arcade = load("res://engine/arcade.tscn").instantiate()
	root.add_child(arcade)
	await process_frame
	var ok = true
	for index in 2:
		if index == 1:
			key(KEY_DOWN)
		key(KEY_ENTER)
		await process_frame
		key(KEY_SPACE)
		await create_timer(0.1).timeout
		if index == 0:
			key(KEY_K)
		else:
			gesture(Vector2(270,840),Vector2(270,840))
		ok = ok and arcade.world.attributes.energy == 0 and arcade.world.effects.guard > 0
		ok = ok and arcade.world.events.size()==1 and arcade.world.events[0].kind=="cast"
		key(KEY_ESCAPE)
		await create_timer(0.15).timeout
	print("Cast input: ",ok)
	quit(0 if ok else 1)

