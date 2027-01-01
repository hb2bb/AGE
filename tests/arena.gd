extends "res://tests/live.gd"

func check_live():
	var arcade = load("res://engine/arcade.tscn").instantiate()
	root.add_child(arcade)
	await process_frame
	key(KEY_SPACE)
	await create_timer(0.1).timeout
	var ok = arcade.world.positions.hero == Vector2(270,492)
	var press = InputEventKey.new()
	press.keycode = KEY_D
	press.pressed = true
	arcade._input(press)
	await create_timer(0.18).timeout
	press.pressed = false
	arcade._input(press)
	ok = ok and arcade.world.positions.hero.x>270 and arcade.world.direction==Vector2.ZERO
	var touch = InputEventScreenTouch.new()
	touch.position = Vector2(250,530)
	touch.pressed = true
	arcade._input(touch)
	var drag = InputEventScreenDrag.new()
	drag.position = Vector2(200,480)
	arcade._input(drag)
	ok = ok and arcade.world.direction.is_equal_approx(Vector2(-1,-1).normalized())
	touch.pressed = false
	arcade._input(touch)
	ok = ok and arcade.world.direction==Vector2.ZERO
	var sim = arcade.World.new(arcade.world.cfg)
	sim.advance(0,"right")
	sim.advance(1200,"stop")
	ok = ok and sim.positions.hero.x<396 and sim.positions.hero.x>390
	ok = ok and not sim.visible_from(sim.center(58),sim.center(62),4)
	sim.navigate_to(sim.center(58))
	var cell = 62
	for _i in 117:
		if cell == 58:
			break
		ok = ok and not sim.walls.has(cell)
		cell = sim.route[cell]
	ok = ok and cell==58
	print("Arena controls, wall, route: ",ok)
	arcade.set_process(false)
	arcade.song.stop()
	for sound in arcade.sounds.values():
		sound.stop()
	await create_timer(0.2).timeout
	quit(0 if ok else 1)

