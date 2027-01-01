extends "res://tests/live.gd"

func check_live():
	var arcade = load("res://engine/arcade.tscn").instantiate()
	root.add_child(arcade)
	await process_frame
	key(KEY_A)
	key(KEY_W)
	var ok=arcade.controls.angle==-3 and arcade.controls.power==5
	key(KEY_SPACE)
	ok=ok and arcade.world.shots==1 and arcade.world.events[0].angle==-3
	gesture(Vector2(270,630),Vector2(303,738))
	ok=ok and arcade.world.shots==1 and arcade.controls.angle==-17
	arcade.world.advance(1800)
	gesture(Vector2(270,630),Vector2(303,738))
	ok=ok and arcade.world.shots==2 and arcade.world.events.back().power==4
	print("SLING_INPUT ",ok)
	arcade.set_process(false)
	# Let the audio thread start queued streams before scheduling teardown.
	await create_timer(0.12).timeout
	arcade.clear_game()
	await create_timer(0.25).timeout
	quit(0 if ok else 1)
