extends "res://tests/live.gd"

func check_live():
	var host = load("res://engine/arcade.tscn").instantiate()
	root.add_child(host)
	await process_frame
	key(KEY_SPACE)
	await create_timer(0.18).timeout
	var first = host.world
	var ok = host.revision==1 and first.now>0
	var file = FileAccess.open(OS.get_cmdline_user_args()[1],FileAccess.WRITE)
	file.store_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[2]))
	file.close()
	await create_timer(0.58).timeout
	ok = ok and host.revision==2 and host.world!=first and host.world.cfg.id=="fox-garden" and host.world.now>0
	ok = ok and host.get_child_count()==6 and host.world.score==0
	host.clear_game()
	await create_timer(0.2).timeout
	print("Reload in same process: ",ok)
	quit(0 if ok else 1)

