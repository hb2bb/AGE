extends "res://tests/studio.gd"

func wait_reply(ui):
	var deadline=Time.get_ticks_msec()+30000
	while ui.dialog.ticket and Time.get_ticks_msec()<deadline:
		await create_timer(0.1).timeout
	check(not ui.dialog.ticket,"timeout "+ui.dialog.status)

func exercise():
	var host=load("res://engine/arcade.tscn").instantiate()
	root.add_child(host)
	await process_frame
	var ui=host.get_child(0)
	var initial=ui.pkg.game.id
	var total=ui.catalog.games.size()
	click(ui,122,239)
	check(ui.dialog.creating and ui.dialog.creation_mode==1,"begin in agent mode")
	click(ui,112,369)
	click(ui,112,423)
	check(not ui.dialog.ticket and ui.dialog.qa.is_empty(),"no playtests during concept discussion")
	click(ui,950,578)
	click(ui,1024,419)
	click(ui,1328,797)
	await wait_reply(ui)
	check(ui.mode==1 and ui.pkg.game.scene=="moon-duel","preview "+ui.dialog.log_view.get_parsed_text())
	if errors:
		print(errors)
		quit(1)
		return
	var uid=ui.pkg.game.id
	for text in ["难度改简单一点，换成月夜风格","反击五次通关，改名为《月影》"]:
		ui.dialog.composer.text=text
		click(ui,1328,797)
		await wait_reply(ui)
	check(ui.pkg.game.id==uid and ui.pkg.game.rhythm.attack==220 and ui.pkg.game.title=="月影" and ui.pkg.game.objectives[0].count==5,"refine")
	check(not DirAccess.dir_exists_absolute("res://games/"+uid),"draft isolated")
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://build/creation.png")
	click(ui,1300,580)
	check(ui.mode==0 and ui.playing,"autoplay")
	ui.seek(ui.pkg.replay.until)
	check(ui.snap.state.result=="WIN","winning replay")
	click(ui,1140,36)
	check(not ui.dialog.creating and ui.catalog.games.size()==total and initial==ui.pkg.game.id,"discard")
	if OS.get_environment("AGE_TEST_SAVE")=="1":
		click(ui,122,239)
		click(ui,950,578)
		click(ui,1024,480)
		click(ui,1328,797)
		await wait_reply(ui)
		click(ui,940,580)
		await wait_reply(ui)
		check(not ui.dialog.creating and ui.pkg.game.template=="grid" and FileAccess.file_exists("res://games/"+ui.pkg.game.id+"/design.json"),"save")
	print("DESIGN_ERRORS ",errors)
	quit(int(not errors.is_empty()))
