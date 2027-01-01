extends RefCounted

static func impact(power: int, chain: int) -> int:
	return power + mini(chain, 2)

static func bonus(chain: int, remaining: int) -> int:
	return chain * 5 + remaining * 2
