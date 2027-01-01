"""Deterministic scenario comparisons. Never change an authored package."""
from copy import deepcopy


def summarize(report, game):
    hits = [e for e in report["events"] if e["kind"]=="hurt"]
    row = {"result":report["result"] or "PARTIAL", "ms":report["ms"],
           "hp":report.get("hp",report.get("player",report.get("shields"))),
           "hits":len(hits),"casts":sum(e["kind"]=="cast" for e in report["events"]),
           "blocks":sum(e["kind"]=="block" for e in report["events"])}
    for key in ("kills","shots","score","rival"):
        if key in report:
            row[key] = report[key]
    if report["result"] in ("KO","CRASH") and hits:
        event = hits[-1]
        cause = {"arena":"enemy_contact","lane-flight":"barrier","grid":"damage_tile",
                 "rhythm-boxing":"missed_dodge"}.get(game["template"],"game_event")
        row["death"] = {"cause":cause, "hit":event}
        if "variants" in game:
            row["death"]["enemy"] = game["variants"][event["variant"]]
    elif report["result"]=="TIME":
        row["failure"] = "time_limit"
    return row


def analyze(pkg, run):
    inputs = pkg["replay"]["inputs"]
    until = pkg["replay"]["until"]
    scenarios = {"authored":inputs, "idle":[],
                 "no_skill":[item for item in inputs if item[1] not in ("cast","skill")],
                 "late_150ms":[[t+150,a] for t,a in inputs if t+150<=until]}
    rows = {}
    for name, sequence in scenarios.items():
        trial = {**pkg, "replay":{**pkg["replay"],"inputs":sequence}}
        rows[name] = summarize(run(trial,"replay"),pkg["game"])
    flags = []
    if rows["idle"]["result"] in ("CLEAR","WIN"):
        flags.append("idle_can_win")
    if rows["authored"]["result"] in ("KO","CRASH","TIME"):
        flags.append("authored_route_failed")
    if rows["authored"]["result"]=="PARTIAL":
        flags.append("partial_replay")
    if rows["authored"]["result"] != rows["late_150ms"]["result"]:
        flags.append("timing_sensitive")
    return {"game":pkg["game"]["id"],"until":until,"scenarios":rows,"flags":flags}


def tune(pkg, run):
    game = pkg["game"]
    if game["template"]!="arena" or pkg["replay"]["until"]!=game["duration"]:
        raise ValueError("tune requires an arena replay spanning the entire round")
    original = game["enemy"]["interval"]
    trials = []
    best = None
    for interval in sorted({max(240,min(3000,original+step)) for step in (0,-80,-40,40,80)}):
        candidate = deepcopy(pkg)
        candidate["game"]["enemy"]["interval"] = interval
        active = run(candidate,"replay")
        idle = run({**candidate,"replay":{**candidate["replay"],"inputs":[]}},"replay")
        trials.append({"interval":interval, "active":active["result"], "hp":active["hp"],
                       "idle":idle["result"],"idle_ms":idle["ms"]})
        if active["result"]=="WIN" and idle["result"]=="KO":
            rank = (abs(active["hp"]-max(1,game["player"]["hp"]//2)),abs(original-interval))
            if best is None or rank<best[0]:
                best = (rank,interval)
    return {"game":game["id"],"original":original,"trials":trials,
            "recommended":best[1] if best else None}
