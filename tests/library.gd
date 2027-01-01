extends "res://tests/designer.gd"

func exercise():
	var host=load("res://engine/arcade.tscn").instantiate()
	root.add_child(host)
	await process_frame
	var ui=host.get_child(0)
	var count=ui.catalog.games.size()
	click(ui,102,296)
	await wait_reply(ui)
	check(ui.library.visible and ui.library.rows.size()==count,"open library")
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png("res://build/library.png")
	click(ui,288,111)
	check(ui.library.section==1 and not ui.library.rows.is_empty(),"drafts")
	if ui.library.rows:
		var title=ui.library.rows[0].title
		click(ui,110,210)
		await wait_reply(ui)
		check(ui.dialog.draft and ui.mode==1 and ui.pkg.game.title==title,"resume "+ui.dialog.log_view.get_parsed_text())
		click(ui,112,369)
		await wait_reply(ui)
		check(ui.dialog.qa.get("mode")=="headless" and ui.dialog.qa.runs[0].frames==0,"headless playtest")
		click(ui,112,423)
		await wait_reply(ui)
		check(ui.dialog.qa.get("mode")=="visual" and ui.dialog.qa.runs[0].checks>0,"visual comparison")
		click(ui,1140,36)
		check(not ui.dialog.creating and ui.catalog.games.size()==count,"discard preserves source")
	click(ui,102,296)
	await wait_reply(ui)
	click(ui,520,111)
	check(ui.library.section==2 and not ui.library.rows.is_empty(),"concepts")
	if ui.library.rows:
		click(ui,110,210)
		await wait_reply(ui)
		check(ui.dialog.planning() and ui.dialog.rounds>0 and ui.dialog.history,"concept resumed")
		click(ui,1140,36)
	if OS.get_environment("AGE_TEST_IMPORT"):
		ui.dialog.request_backend("import",{"path":OS.get_environment("AGE_TEST_IMPORT")})
		await wait_reply(ui)
		check(ui.dialog.draft and not ui.dialog.editing and ui.pkg.game.id!="tide-watch","import copy")
		click(ui,1140,36)
	print("LIBRARY_ERRORS ",errors)
	quit(int(not errors.is_empty()))
