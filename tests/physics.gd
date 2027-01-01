extends SceneTree

func _initialize():
	var errors = []
	var cfg=JSON.parse_string(FileAccess.get_file_as_string("res://framework/arena/game.json"))
	cfg.walls=[]
	for ids in [[1,2],[2,1]]:
		var a=preload("res://engine/sim/arena.gd").new(cfg)
		for id in ids:
			a.spawn(id,{"position":Vector2(124,214) if id==1 else Vector2(117,186),"enemy":0,"health":2,"radius":14})
		a.spawn(3,{"position":Vector2(100,200),"velocity":Vector2(700,0),"radius":4,"damage":1})
		a._flush()
		a.projectiles("")
		if a.health[2]!=1 or a.health[1]!=2:
			errors.append("first hit "+str(ids))
	cfg=JSON.parse_string(FileAccess.get_file_as_string("res://framework/flight/game.json"))
	cfg.track.shields=1
	cfg.track.rows=[".X.",".o.","o.X","X.o","X.o","X.o"]
	var flight=preload("res://engine/sim/flight.gd")
	var a=flight.new(cfg)
	var b=flight.new(cfg)
	a.advance(5000)
	for ms in range(0,5001,16):
		b.advance(ms)
	if a.snapshot()!=b.snapshot() or a.events!=b.events or a.now!=1500 or a.describe().entity_count!=4:
		errors.append("flight after crash")
	print("PHYSICS_ERRORS ",errors)
	quit(int(not errors.is_empty()))
