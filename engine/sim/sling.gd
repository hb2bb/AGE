extends "res://engine/sim/ecs.gd"

const ORIGIN = Vector2(270,682)
const STEP = 10
const GRAVITY = 720.0
const DT = STEP / 1000.0
var positions = column("position")
var velocity = column("velocity")
var health = column("health")
var levels = column("level")
var towers = column("tower")
var shots := 0
var broken := 0
var score := 0
var tick := 0
var projectile = null

func _init(game):
	cfg=game
	for k in game.stacks.size():
		var x=270+(k-(game.stacks.size()-1)*0.5)*124
		for j in int(game.stacks[k]):
			var pos=Vector2(x,398+game.offsets[k]-j*59)
			spawn(k*3+j,{"position":pos,"velocity":Vector2.ZERO,"tower":k,"level":j,"health":4,"fall":false})
	schedule(["launch","travel","collapse","finish"])

static func impulse(angle,power):
	return Vector2.UP.rotated(deg_to_rad(angle))*(500+power*80)

func advance(ms:int,action := ""):
	if result or ms<now:
		return
	while tick+STEP<=ms and not result:
		tick+=STEP
		super.advance(tick,"@tick")
	if not result:
		now=ms
		if action.begins_with("fire:"):
			super.advance(ms,action)

func launch(action):
	if projectile!=null or shots>=cfg.ammo or not action.begins_with("fire:"):
		return
	var args=action.split(":")
	if args.size()!=3:
		return
	var angle=clampi(int(args[1]),-30,30)
	var power=clampi(int(args[2]),1,5)
	shots+=1
	run_agents("launch",{"power":power,"broken":broken,"remaining":int(cfg.ammo)-shots})
	projectile="orb"+str(shots)
	spawn(projectile,{"position":ORIGIN,"velocity":impulse(angle,power),"power":power})
	events.append({"ms":now,"kind":"launch","angle":angle,"power":power})

func shatter(id):
	broken+=1
	run_agents("break",{"broken":broken,"remaining":int(cfg.ammo)-shots})
	var bonus=rule_value("bonus",broken,int(cfg.ammo)-shots)
	score+=100+bonus
	var pos=positions[id]
	events.append({"ms":now,"kind":"break","source":id,"x":pos.x,"y":pos.y,"bonus":bonus})
	for other in query(["tower"]):
		if towers[other]==towers[id] and levels[other]>levels[id]:
			column("fall")[other]=true
	despawn(id)

func travel(action):
	if action!="@tick" or projectile==null:
		return
	velocity[projectile].y+=GRAVITY*DT
	positions[projectile]+=velocity[projectile]*DT
	var pos=positions[projectile]
	var spent=pos.x<0 or pos.x>540 or pos.y>760
	# At most 9 px per step on the upward path, versus a 76 px contact diameter.
	var target=null
	var nearest=INF
	for id in query(["tower"]):
		var dist=positions[id].distance_squared_to(pos)
		if dist<=38*38 and dist<nearest:
			target=id
			nearest=dist
	if target!=null:
		var power=column("power")[projectile]
		var damage=rule_value("impact",power,broken,power)
		damage+=run_agents("impact",{"power":power,"broken":broken,"remaining":int(cfg.ammo)-shots}).get("extra_damage",0)
		events.append({"ms":now,"kind":"hit","source":target,"damage":damage,"x":pos.x,"y":pos.y})
		if take_damage(target,damage):
			shatter(target)
		spent=true
	if spent:
		despawn(projectile)
		projectile=null

func collapse(action):
	if action!="@tick":
		return
	for id in query(["fall"]):
		if column("fall")[id]:
			velocity[id].y+=GRAVITY*DT
			positions[id]+=velocity[id]*DT
			if positions[id].y>=771:
				shatter(id)

func finish(_action):
	if now>=cfg.duration:
		result="TIME"
	elif shots>=cfg.ammo and projectile==null and not column("fall").values().has(true):
		result="TIME"

func report():
	return {"ms":now,"score":score,"broken":broken,"shots":shots,"events":events,"result":result}
