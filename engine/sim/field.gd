extends "res://engine/sim/rules.gd"

const ORIGIN = Vector2(18,128)
const TILE = 56
const BOUNDS = Rect2(18,128,504,728)
const STEP = 20
const DT = STEP / 1000.0
var walls := {}
var positions = column("position")
var health = column("health")
var radii = column("radius")
var route := {}
var target_cell := -1

func center(cell):
	return ORIGIN + Vector2(int(cell)%9+0.5, floori(cell/9.0)+0.5)*TILE

func cell_at(pos):
	var v = Vector2i((pos-ORIGIN)/TILE)
	return v.x+9*v.y

func setup_field(game):
	configure(game)
	for cell in game.walls:
		walls[int(cell)] = Rect2(center(cell)-Vector2(28,28),Vector2(TILE,TILE))

func open_at(pos,radius):
	if not BOUNDS.grow(-radius).has_point(pos):
		return false
	for wall in walls.values():
		if wall.grow(radius).has_point(pos):
			return false
	return true

func visible_from(a,b,radius):
	for wall in walls.values():
		var rect = wall.grow(radius)
		var bounds = AABB(Vector3(rect.position.x,rect.position.y,-1),Vector3(rect.size.x,rect.size.y,2))
		if bounds.intersects_segment(Vector3(a.x,a.y,0),Vector3(b.x,b.y,0)) != null:
			return false
	return true

func slide(id,velocity):
	var pos = positions[id]
	for axis in [Vector2.RIGHT,Vector2.DOWN]:
		var candidate = pos+axis*velocity.dot(axis)*DT
		if open_at(candidate,radii[id]):
			pos = candidate
	positions[id] = pos

func navigate_to(pos):
	var dest = cell_at(pos)
	if dest == target_cell:
		return
	target_cell = dest
	route.clear()
	route[dest] = dest
	var queue = [dest]
	while queue:
		var cell = queue.pop_front()
		for n in [cell-9,cell+9,cell-1,cell+1]:
			if n>=0 and n<117 and abs(n%9-cell%9)<=1 and not walls.has(n) and not route.has(n):
				route[n] = cell
				queue.append(n)

func waypoint(id,goal):
	var pos = positions[id]
	if visible_from(pos,goal,radii[id]):
		return goal
	var cell = cell_at(pos)
	var next = center(route[cell])
	return next if visible_from(pos,next,radii[id]) else center(cell)

# Sweep the projectile centre against expanded enemy circles. Stable ID breaks ties.
func first_contact(start: Vector2, motion: Vector2, radius, targets):
	var nearest = null
	var fraction = 1.0
	var length_sq = motion.length_squared()
	for id in targets:
		if health[id]<=0:
			continue
		var offset = positions[id]-start
		var size = radius+radii[id]
		var gap = offset.length_squared()-size*size
		var entry = 0.0
		if gap>0:
			var along = offset.dot(motion)
			var discriminant = along*along-length_sq*gap
			if along<=0 or discriminant<0:
				continue
			entry = gap/(along+sqrt(discriminant))
		if entry<fraction or (entry==fraction and (nearest==null or id<nearest)):
			nearest = id
			fraction = entry
	return {"target":nearest,"fraction":fraction}
