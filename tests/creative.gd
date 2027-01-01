extends "res://tests/designer.gd"

func exercise():
	if not OS.get_environment("AGE_CODEX").ends_with("creative-fixture.cmd"):
		quit(1)
		return
	var host=load("res://engine/arcade.tscn").instantiate()
	root.add_child(host)
	await process_frame
	var ui=host.get_child(0)
	var initial=ui.catalog.games.size()
	var orig=ui.pkg.game.id
	var chat=ui.dialog
	check(chat.generation_command("开始制作") and chat.generation_command("按这个方案直接生成游戏吧"),"start")
	check(not chat.generation_command("可以开始制作吗？") and not chat.generation_command("先不要生成游戏"),"stay in discussion")
	click(ui,122,239)
	check(ui.board.visible,"creative board")
	click(ui,1140,36)
	check(not ui.board.visible,"return")
	for message in ["我想做一个声波探路的游戏","我选第二个，不限制时间。音效像水滴。"]:
		chat.composer.text=message
		click(ui,1328,797)
		await wait_reply(ui)
		check(chat.planning() and ui.board.visible and ui.pkg.game.id==orig,"discussion isolated")
		check(ui.catalog.games.size()==initial and not chat.draft,"no draft")
	check(chat.rounds==2 and chat.brief.get("title")=="回声环" and chat.brief.has("audio"),"merge "+chat.log_view.get_parsed_text())
	if errors:
		print(errors)
		quit(1)
		return
	click(ui,711,835)
	check(chat.rounds==1 and not chat.brief.has("audio") and chat.history.size()==2,"undo turn")
	check("时间" in chat.composer.text,"restore message")
	click(ui,1328,797)
	await wait_reply(ui)
	check(chat.brief.has("audio") and chat.rounds==2,"resubmit after undo")
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://build/creative.png")
	chat.composer.text="把波纹改为青色"
	click(ui,1310,578)
	await wait_reply(ui)
	check(not ui.board.visible and chat.draft and ui.pkg.game.title=="回声环" and ui.mode==1,"preview "+chat.log_view.get_parsed_text())
	if errors:
		print(errors)
		quit(1)
		return
	var uid=ui.pkg.game.id
	var before=chat.history.duplicate(true)
	var token=chat.draft
	chat.composer.text="本地错误测试"
	click(ui,1328,797)
	await wait_reply(ui)
	check(chat.draft==token and ui.pkg.game.id==uid and chat.composer.text=="本地错误测试","retry holds draft and message")
	check(chat.history==before and not "Command [" in chat.log_view.get_parsed_text(),"no duplicate retry history")
	chat.composer.text=""
	check(not DirAccess.dir_exists_absolute("res://games/"+uid),"preview before save")
	click(ui,413,290)
	check(ui.arcade.world.state.pulse==3,"manual input")
	click(ui,413,290)
	check(ui.arcade.world.result=="WIN","finish")
	if OS.get_environment("AGE_TEST_SAVE")=="1":
		click(ui,940,580)
		await wait_reply(ui)
		check(not chat.creating and FileAccess.file_exists("res://games/"+uid+"/assets.js"),"save")
		chat.composer.text="改名为声波港"
		click(ui,1328,797)
		await wait_reply(ui)
		check(chat.editing and ui.pkg.game.title=="声波港","edit preview")
		click(ui,940,580)
		await wait_reply(ui)
		check(not chat.creating and ui.catalog.games.size()==initial+1 and ui.pkg.game.id==uid,"edit in place")
	else:
		click(ui,1140,36)
		check(not chat.creating and ui.catalog.games.size()==initial and ui.pkg.game.id==orig,"discard")
	print("CREATIVE_ERRORS ",errors)
	quit(int(not errors.is_empty()))
