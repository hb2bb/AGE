extends "res://tests/live.gd"

var problems=[]

func check(ok,what):
	if not ok:
		problems.append(what)

func check_live():
	var arcade=load("res://engine/arcade.tscn").instantiate()
	root.add_child(arcade)
	await process_frame
	key(KEY_SPACE)
	key(KEY_UP)
	key(KEY_J)
	var w=arcade.world
	check(w.agent_state().state_charge==1 and w.ready_at==0,"premature use")
	key(KEY_UP)
	var before=w.snapshot()
	for i in 3:
		check(w.skill_hint().dash==2,"ready hint")
	check(w.snapshot()==before,"inspection must not trigger rules")
	var touch=InputEventScreenTouch.new()
	touch.position=Vector2(270,863)
	touch.pressed=true
	arcade._input(touch)
	touch.pressed=false
	arcade._input(touch)
	check(w.score==1 and w.hp.hero==2 and w.agent_state().state_charge==0,"touch skill")
	var calls=w.outcome().system_calls
	check(calls.sys_charge==2 and calls.sys_spend==1 and calls.sys_dash==2,"counts")
	var wall=arcade.World.new(w.cfg)
	wall.advance(100,"up")
	wall.advance(200,"up")
	wall.walls[wall.cells.hero-7]=true
	var origin=wall.cells.hero
	wall.advance(300,"skill")
	check(wall.agent_state().state_charge==2 and wall.cells.hero==origin and wall.ready_at==0,"wall blocks")
	var fresh=arcade.World.new(w.cfg)
	check(fresh.agent_state().state_charge==0 and fresh.outcome().system_calls.sys_spend==0,"reset")
	check(w.agent_state().state_charge==0 and wall.agent_state().state_charge==2,"world isolation")
	arcade.set_process(false)
	# Let the audio thread start queued streams before scheduling teardown.
	await create_timer(0.12).timeout
	arcade.clear_game()
	await create_timer(0.25).timeout
	print("SYSTEM_ERRORS ",problems)
	quit(0 if problems.is_empty() else 1)
