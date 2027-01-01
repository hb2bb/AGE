"""Expand data-only parts into the versioned runtime protocol before validation."""
from copy import deepcopy


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compose(source, library):
    game = deepcopy(source)
    slots = game.pop("loadout")
    kind = game.get("template")
    require(kind in ("arena","grid","lane-flight"), "template does not support loadout")
    allowed = {"hero","ability"}
    if kind == "arena":
        allowed.update(("weapon","enemies"))
    require(isinstance(slots,dict) and slots and slots.keys() <= allowed, "invalid loadout slots")

    def resolve(slot, value):
        if isinstance(value, str):
            require(value in library[slot], f"unknown {slot}: {value}")
            return deepcopy(library[slot][value])
        require(isinstance(value,dict), f"invalid {slot}")
        return value

    def assign(target, key, value):
        require(isinstance(target,dict) and key not in target, f"duplicate or invalid source for {key}")
        target[key] = value

    if "hero" in slots:
        hero = resolve("hero",slots["hero"])
        require("hp" in hero and hero.keys() <= {"hp","skin","animation"}, "hero needs hp and optional skin/animation")
        if kind == "arena":
            assign(game.get("player"),"hp",hero["hp"])
        elif kind == "lane-flight":
            assign(game.get("track"),"shields",hero["hp"])
        else:
            assign(game,"health",hero["hp"])
        for key in ("skin","animation"):
            if key in hero:
                assign(game,key,hero[key])
    if "ability" in slots:
        logic = resolve("ability",slots["ability"])
        require(isinstance(logic.get("rules"),list), "ability needs rules")
        for rule in logic["rules"]:
            require(isinstance(rule,dict), "invalid rule")
            if rule.get("on") == "reward":
                rule["on"] = "kill" if kind=="arena" else "collect"
        assign(game,"logic",logic)
    if "weapon" in slots:
        assign(game,"weapon",resolve("weapon",slots["weapon"]))
    if "enemies" in slots:
        sequence = slots["enemies"]
        require(isinstance(sequence,list) and 1<=len(sequence)<=32, "expected 1..32 enemies")
        types = [resolve("enemy",entry) for entry in sequence]
        assign(game,"variants",types)
        require({"hp","speed"} <= types[0].keys(), "missing enemy hp or speed")
        for key in ("hp","speed"):
            assign(game.get("enemy"),key,types[0][key])
    return game

