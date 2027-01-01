extends RefCounted

# @system move -> state_charge
static func sys_charge(state_charge: int) -> int:
	return mini(2, state_charge + 1)

# @system skill -> dash
static func sys_dash(state_charge: int) -> int:
	return 2 if state_charge == 2 else 0

# @system skill -> guard
static func sys_protect(state_charge: int) -> int:
	return 3 if state_charge == 2 else 0

# @system used -> state_charge
static func sys_spend() -> int:
	return 0
