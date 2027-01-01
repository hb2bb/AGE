extends SceneTree

var errors := []

func _initialize():
	call_deferred("exercise")

func check(value, name):
	if not value:
		errors.append(name)

func click(ui,x,y):
	var event = InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.position = Vector2(x,y)
	event.pressed = true
	ui._input(event)
	event.pressed = false
	ui._input(event)

func exercise():
	var host = load("res://engine/arcade.tscn").instantiate()
	root.add_child(host)
	await process_frame
	var ui = host.get_child(0)
	check(ui.snap.ms==12600,"initial time")
	check(ui.snap.entities[0].components.health==3,"initial actor")
	var original = ui.snap.duplicate(true)
	click(ui,238,851)
	check(ui.snap.ms<6000,"seek backwards")
	ui.seek(12600)
	check(ui.snap==original,"replay identity")
	click(ui,1320,32)
	click(ui,1020,266)
	check(ui.selected_index()==1,"inspector")
	click(ui,420,452)
	check(ui.chosen=="hero","pick hero")
	click(ui,1320,32)
	click(ui,66,843)
	await create_timer(0.15).timeout
	check(ui.time>12600,"play")
	ui.toggle()
	click(ui,590,37)
	check(ui.mode==2,"assets")
	await process_frame
	click(ui,328,35)
	click(ui,1110,580)
	var deadline = Time.get_ticks_msec()+35000
	while ui.dialog.ticket and Time.get_ticks_msec()<deadline:
		await create_timer(0.1).timeout
	check(not ui.dialog.pending.is_empty(),"local preview "+ui.dialog.status+" "+ui.dialog.log_view.get_parsed_text())
	check(ui.mode==3,"side by side")
	await process_frame
	click(ui,1085,580)
	check(ui.dialog.pending.is_empty() and ui.mode==0,"discard")
	for i in ui.catalog.games.size():
		ui.switch_game(i)
		ui.seek(0)
		ui.seek(ui.pkg.replay.until)
		check(ui.snap.has("state"),"read snapshot")
		if ui.pkg.game.template=="agent":
			check(ui.snap.state.result=="WIN","agent win")
			if ui.pkg.game.id=="tide-watch":
				var before=ui.snap.duplicate(true)
				click(ui,112,369)
				deadline=Time.get_ticks_msec()+30000
				while ui.dialog.ticket and Time.get_ticks_msec()<deadline:
					await create_timer(0.1).timeout
				check(ui.dialog.qa.get("mode")=="headless","saved game simulation")
				check(ui.snap==before,"playtest leaves the on-screen replay unchanged")
			ui.set_mode(2)
			await process_frame
			var sounds_at=ui.pkg.game.media.sprites.size()
			click(ui,55,153+sounds_at*60)
			check(ui.audition.stream and ui.audition.stream.get_length()>0,"sound audition")
			await process_frame
			ui.set_mode(0)
		if ui.pkg.game.id=="spark-trail":
			check(ui.snap.state.agent_state.state_charge==1,"charge on win")
			ui.seek(1300)
			check(ui.snap.state.system_calls.sys_dash==1,"rewind systems")
			click(ui,1320,32)
			click(ui,1240,151)
			check(ui.tab==2 and not ui.dialog.chat,"systems tab")
			await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://build/systems.png")
			click(ui,1320,32)
		if ui.pkg.game.template=="sling":
			check(ui.snap.entities.is_empty() and ui.chosen==null and not ui.selection_box.visible,"empty selection after last crystal")
			ui.seek(0)
			check(ui.chosen!=null and ui.selected_index()>=0,"selection restored on rewind")
		await process_frame
		click(ui,459,35)
		await process_frame
		var press = InputEventKey.new()
		press.keycode = KEY_SPACE
		press.pressed = true
		ui._input(press)
		await create_timer(0.15).timeout
		check(ui.arcade.started>=0 and ui.snap.ms>0,"live "+str(i))
		if ui.pkg.game.id=="tide-watch":
			click(ui,231+72*0.7,108+252*0.7)
			await process_frame
			check(ui.arcade.world.state.placed==1,"deploy from mapped click")
			check(ui.arcade.sounds.has("build"),"custom sound binding")
		ui.set_mode(0)
		await process_frame
	await create_timer(0.25).timeout
	print("STUDIO_ERRORS ",errors)
	quit(0 if errors.is_empty() else 1)
