extends "res://tests/live.gd"

func check_live():
	var arcade = load("res://engine/arcade.tscn").instantiate()
	root.add_child(arcade)
	await process_frame
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("res://build/lobby.png")
	key(KEY_DOWN)
	key(KEY_ENTER)
	await process_frame
	var ok = arcade.world.cfg.template == "lane-flight"
	key(KEY_SPACE)
	await create_timer(0.15).timeout
	gesture(Vector2(95,420),Vector2(95,420))
	ok = ok and arcade.world.lanes.ship == 0
	key(KEY_RIGHT)
	ok = ok and arcade.world.lanes.ship == 1
	key(KEY_ESCAPE)
	await process_frame
	ok = ok and arcade.world == null and arcade.sounds.is_empty() and arcade.lobby.visible
	gesture(Vector2(115,312),Vector2(115,312))
	await process_frame
	ok = ok and arcade.world.cfg.template == "rhythm-boxing" and arcade.started == -1
	key(KEY_SPACE)
	key(KEY_J)
	ok = ok and arcade.world.events.size() == 1
	gesture(Vector2(35,28),Vector2(35,28))
	await create_timer(0.25).timeout
	ok = ok and arcade.lobby.visible and arcade.get_child_count() == 1
	if arcade.lobby.games.size()>2:
		key(KEY_DOWN)
		key(KEY_DOWN)
		key(KEY_ENTER)
		await process_frame
		key(KEY_SPACE)
		key(KEY_W)
		gesture(Vector2(270,490),Vector2(270,370))
		gesture(Vector2(270,856),Vector2(270,856))
		ok = ok and arcade.world.cells.hero == 45 and arcade.world.score == 1 and arcade.world.ready_at > 0
		key(KEY_ESCAPE)
		await create_timer(0.2).timeout
	print("Lobby switching: ",ok)
	quit(0 if ok else 1)
