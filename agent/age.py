import argparse
if __package__:
    from .parts import compose
    from . import balance,source,gameplay,content,publish,qa
else:
    from parts import compose
    import balance,source,gameplay,content,publish,qa
import base64
import random
import struct
import tempfile
import time
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".tools/python"))
from jsonschema import Draft202012Validator

GAMES = Path(os.environ.get("AGE_GAMES_DIR", ROOT / "games")).resolve()
OUT = ROOT / "build"
def godot_binary():
    if os.environ.get("AGE_GODOT"):
        return os.environ["AGE_GODOT"]
    if sys.platform=="darwin":
        for base in (ROOT/".tools", Path("/Applications"), Path.home()/"Applications"):
            exe=base/"Godot.app/Contents/MacOS/Godot"
            if exe.is_file():
                return str(exe)
        return "godot"
    return str(ROOT/".tools/Godot_v4.8-stable_win64_console.exe") if os.name=="nt" else "godot"


GODOT = godot_binary()
SCHEMA = json.loads((ROOT / "framework/package.schema.json").read_text("utf-8"))
TEMPLATES = {"sling":"sling", "rhythm-boxing": "template", "lane-flight": "flight", "grid": "grid", "arena": "arena"}
RULES = {s["properties"]["game"]["properties"]["template"]["const"]: s for s in SCHEMA["oneOf"]}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def directory(name):
    check(re.fullmatch("[a-z][a-z0-9-]{0,39}", name) and
          not re.fullmatch("con|prn|aux|nul|com[0-9]|lpt[0-9]", name), "invalid game id")
    path = GAMES / name
    check(path.resolve() == path and not path.is_symlink(), "links forbidden")
    return path


def read(path):
    check(path.is_file() and not path.is_symlink() and path.stat().st_size <= 512000,
          f"expected regular JSON file up to 512 KB: {path}")
    return json.loads(path.read_text("utf-8"), parse_constant=lambda s: int(s))


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), "utf-8")


def sprites():
    assets = read(ROOT / "framework/sprites.json")
    check(isinstance(assets, dict), "invalid sprites registry")
    for name, asset in assets.items():
        check(re.fullmatch("[a-z][a-z0-9_]{0,11}", name) and isinstance(asset, dict), "invalid skin id")
        frames = asset.get("frames")
        check(type(asset.get("frameMs")) is int and 30 <= asset["frameMs"] <= 5000, f"{name}: frameMs")
        check(isinstance(frames, list) and 1 <= len(frames) <= 32, f"{name}: frames")
        size = None
        for frame in frames:
            check(isinstance(frame, list) and 1 <= len(frame) <= 12 and
                  all(isinstance(row, str) and re.fullmatch("[.wiary]{1,12}", row) for row in frame),
                  f"{name}: invalid pixel grid")
            size = size or (len(frame), len(frame[0]))
            check(all((len(frame),len(row)) == size for row in frame), f"{name}: frame dimensions")
    return assets


def parts():
    return read(ROOT / "framework/parts.json")


def validate_logic(game, replay):
    if "animation" in game:
        check("skin" in game, "animation requires base skin")
        check(set(game["animation"].values()) <= set(sprites()), "unregistered animation")
    if "variants" in game:
        check(all(game["enemy"][k]==game["variants"][0][k] for k in ("hp","speed")), "enemy defaults must match first variant")
    if "skin" in game:
        check(game["skin"] in sprites(), "unknown skin")
    logic = game.get("logic", {})
    fields = set(logic.get("attributes", {}))
    active = False
    for index, rule in enumerate(logic.get("rules", [])):
        active |= rule["on"] == "cast"
        if "when" in rule:
            check(rule["when"]["attribute"] in fields, f"rule {index}: unknown condition attribute")
        for action in rule["actions"]:
            if "add" in action:
                check(action["add"] in fields, f"rule {index}: unknown action attribute")
    check(active or not any(action == "cast" for _, action in replay["inputs"]), "cast not configured")
    if "attributes" in replay["expect"]:
        check(set(replay["expect"]["attributes"]) == fields, "expected attributes must match declaration")


def validate(pkg,*,simulation_only=False):
    check(isinstance(pkg, dict) and isinstance(pkg.get("game"), dict), "invalid package")
    template = pkg["game"].get("template")
    if template=="agent":
        directory(pkg["game"].get("id",""))
        return content.validate(pkg,simulation_only=simulation_only)
    check(isinstance(template, str) and template in RULES, "unknown template")
    if "loadout" in pkg["game"]:
        pkg = {**pkg, "game":compose(pkg["game"],parts())}
    plan={}
    if "script" in pkg["game"]:
        _,plan=gameplay.compile_bundle(template,pkg["game"]["script"])
    error = next(Draft202012Validator(RULES[template]).iter_errors(pkg), None)
    if error:
        raise ValueError(f"{error.json_path}: {error.message[:300]}")
    game, replay = pkg["game"], pkg["replay"]
    directory(game["id"])
    gameplay.systems.validate(game,plan)
    if "agent_state" in replay["expect"]:
        check(set(replay["expect"]["agent_state"])==set(plan.get("fields",[])),"agent_state must cover exactly the registered components")
    validate_logic(game, replay)
    if template == "sling":
        check(len(game["stacks"])==len(game["offsets"]), "one offset per stack required")
        check(sum(game["stacks"])==game["objectives"][0]["count"],"crystal count mismatch")
        check(game["duration"]%10==0 and replay["until"]<=game["duration"],"duration must align to 10 ms and cover replay")
        check(all(re.fullmatch(r"fire:-?(?:[0-9]|[12][0-9]|30):[1-5]",a) for _,a in replay["inputs"]), "invalid sling input")
    elif template == "arena":
        validate_arena(game,replay)
    elif template == "grid":
        validate_grid(game, replay)
    elif template == "lane-flight":
        track = game["track"]
        check("XXX" not in track["rows"], "blocked row")
        check(replay["until"] <= 1500 + (len(track["rows"])-1)*track["interval"], "replay exceeds track")
    else:
        validate_boxing(game, replay)
    prev = 0
    for ms, action in replay["inputs"]:
        check(prev <= ms <= replay["until"], "input time out of order or outside replay")
        prev = ms
    return pkg


TEXTURES = ROOT / "framework/textures"


def texture_info(name):
    check(re.fullmatch("[a-z][a-z0-9_]{0,11}", name), "invalid sprite id")
    data = read(TEXTURES / (name+".json"))
    check(isinstance(data, dict) and type(data.get("frames")) is int and 1 <= data["frames"] <= 32
          and type(data.get("frameMs")) is int and 30 <= data["frameMs"] <= 5000
          and isinstance(data.get("png"), str), "invalid sprite metadata")
    png = base64.b64decode(data["png"], validate=True)
    png_size(png, data["frames"])
    return data


def png_size(png, count):
    check(len(png)>=33 and png.startswith(bytes.fromhex("89504e470d0a1a0a0000000d49484452")), "expected PNG")
    width,height = struct.unpack(">II",png[16:24])
    check(0 < width <= 256*count and width%count==0 and 0 < height <= 256, "use frames up to 256x256")
    return width//count,height


def import_sprite(name, sources, frames, frame_ms):
    check(re.fullmatch("[a-z][a-z0-9_]{0,11}",name) and name not in ("nul","con","prn","aux")
          and not re.fullmatch("(com|lpt)[0-9]",name), "invalid sprite id")
    check(sources and 1<=len(sources)<=32 and 1<=frames<=32 and 30<=frame_ms<=5000, "invalid frames or timing")
    check(len(sources)==1 or frames==1, "use --frames only for horizontal strips")
    paths = [Path(path).resolve(strict=True) for path in sources]
    check(all(path.is_file() and path.stat().st_size<=2097152 for path in paths), "PNG file too large")
    sizes = {png_size(p.read_bytes(),frames) for p in paths}
    check(len(sizes)==1, "sequence images must have matching sizes")
    count = max(len(paths),frames)
    with tempfile.TemporaryDirectory() as temp:
        out = Path(temp)/"normalized.png"
        result = subprocess.run([GODOT,"--headless","--path",str(ROOT),"--script","agent/import_sprite.gd",
                                 "--",str(out),str(count),*map(str,paths)],capture_output=True,timeout=20)
        check(result.returncode==0 and b"ERROR:" not in result.stderr and out.is_file(), "PNG decode failed")
        payload = {"frames":count,"frameMs":frame_ms,"png":base64.b64encode(out.read_bytes()).decode("ascii")}
    encoded = json.dumps(payload)
    check(len(encoded)<=512000,"sprite exceeds 512 KB registry limit")
    with (TEXTURES/(name+".json")).open("x",encoding="utf-8") as dest:
        dest.write(encoded)
    return {"textureId":name,"frames":count,"frameMs":frame_ms,"size":sizes.pop()}


def generate_arena(pkg, seed):
    rng = random.Random(seed)
    candidates = [cell for cell in range(117) if cell%9 not in (0,8) and
                  cell//9 not in (0,12) and (abs(cell%9-4)>1 or abs(cell//9-6)>1)]
    for _ in range(16):
        game = pkg["game"]
        game["walls"] = sorted(rng.sample(candidates,12))
        rng.shuffle(game["enemy"]["ports"])
        try:
            validate(pkg)
        except ValueError:
            continue
        preview = run(pkg,"replay")
        if preview["result"]=="WIN" and preview["kills"]>0:
            return
    raise ValueError("no winning map found in 16 attempts")


def validate_arena(game, replay):
    check(not (game.get("skin") and "hero" in game.get("texture",{})), "choose a single hero appearance")
    for key in game.get("texture",{}).values():
        texture_info(key)
    walls = set(game["walls"])
    ports = game["enemy"]["ports"]
    check(58 not in walls and not walls.intersection(ports), "blocked player or spawn")
    check(all(cell%9 in (0,8) or cell//9 in (0,12) for cell in ports), "spawn must be on edge")
    seen = {58}
    queue = [58]
    for cell in queue:
        for n in (cell+1,cell-1,cell+9,cell-9):
            if 0 <= n < 117 and abs(n%9-cell%9)<=1 and n not in walls and n not in seen:
                seen.add(n)
                queue.append(n)
    check(len(seen)+len(walls)==117,"unreachable area")
    check(game["duration"]%20==0 and replay["until"]<=game["duration"],"invalid arena duration")


def validate_grid(game, replay):
    board = "".join(game["board"])
    check(board.count("@") == 1, "board requires one player")
    required = {"move", "collision", "goal"}
    refs = set(board) - set(".#@")
    for source in game.get("spawners", []):
        refs.add(source["token"])
        check(all(board[cell] != "#" for cell in source["cells"]), "spawn inside wall")
    check(refs == set(game["objects"]), "object definitions must match used tokens")
    for obj in game["objects"].values():
        required.add("score" if obj["effect"] == "score" else "health")
        if obj["motion"] != "still":
            required.add("patrol")
    for field, module in [("spawners","spawn"), ("skill","skill"), ("health","health")]:
        if field in game:
            required.add(module)
    check(set(game["modules"]) == required, f"required modules: {sorted(required)}")
    check("health" not in required or "health" in game, "missing health")
    goal = game["goal"]
    check((goal["type"] == "score") == ("target" in goal), "target only for score goals")
    budget = 0
    for source in game.get("spawners", []):
        count = max(0, 1 + (goal["duration"]//game["tick"] - source["start"])//source["every"])
        if game["objects"][source["token"]]["motion"] in ("chase", "still"):
            budget += count
    check(budget <= 256, "more than 256 persistent objects scheduled")
    if goal["type"] == "score":
        scores = {k: o["value"] for k, o in game["objects"].items() if o["effect"] == "score"}
        total = sum(scores.get(token, 0) for token in board)
        for source in game.get("spawners", []):
            count = max(0, 1 + (goal["duration"]//game["tick"] - source["start"])//source["every"])
            total += scores.get(source["token"], 0) * count
        actions = [a for rule in game.get("logic", {}).get("rules", []) for a in rule["actions"]]
        if any(a.get("status") == "double" for a in actions):
            total *= 2
        check(total >= goal["target"] or any("bonus" in a for a in actions), "target exceeds available points")
    check(replay["until"] <= goal["duration"], "replay exceeds duration")
    for _, action in replay["inputs"]:
        check(action != "skill" or "skill" in required, "skill disabled")
        check(action not in ("up","down") or game["movement"] == "four", "vertical movement disabled")


def validate_boxing(game, replay):
    r = game["rhythm"]
    check(r["perfect"] < r["great"] < min(r["attack"], r["dodge"]), "invalid timing windows")
    notes = r["pattern"]
    check("\n" not in notes and all("\n" not in key for key in game["combos"]), "invalid newline")
    check(not re.search(r"\*(?![LRD])", notes), "counter requires following enemy strike")
    check(notes[0] == ".", "first beat must be rest")
    check(replay["until"] <= len(notes)*500*r["loops"], "replay exceeds song")


def load(name,*,simulation_only=False):
    if name.endswith(".age"):
        data = read(Path(name))
        check(isinstance(data,dict) and isinstance(data.get("game"),dict) and "loadout" not in data["game"],"expected compiled package")
        return validate(data,simulation_only=simulation_only)
    folder = directory(name)
    game,replay = source.read_source(folder,read)
    pkg = validate({"game":game,"replay":replay},simulation_only=simulation_only)
    check(pkg["game"]["id"] == name, "id must match folder")
    return pkg


def run(pkg, mode, ms=None, *, tag=""):
    check(tag in ("", ".before", ".after"),"invalid capture tag")
    OUT.mkdir(exist_ok=True)
    path = OUT / (pkg["game"]["id"] + tag + (".age" if mode == "build" else ".runtime.json"))
    if mode == "lobby":
        path = OUT / "catalog.json"
    if mode in ("replay","stepped") and pkg["game"]["template"]=="agent":
        pkg={**pkg,"game":dict(template="agent",**content.simulation_game(pkg["game"]))}
    elif mode!="build":
        pkg={**pkg,"game":gameplay.runtime(pkg["game"])}
        if "catalog" in pkg:
            pkg["catalog"]=[gameplay.runtime(g) for g in pkg["catalog"]]
    write(path, pkg)
    if mode == "build":
        read(path)
    if mode == "build":
        return {"file": str(path)}
    cmd = [GODOT, "--path", str(ROOT)]
    if not (ROOT / ".godot/imported").exists():
        subprocess.run(cmd + ["--headless", "--import"], check=True, timeout=120, stdout=sys.stderr)
    cmd += ["--headless"] if mode in ("replay","stepped","plan","sample","preview") else ["--resolution", "540x960"]
    cmd += ["--", mode, str(path)]
    if mode in ("play", "lobby"):
        return {"pid": subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).pid}
    if mode=="sample":
        check(0 <= ms <= pkg["replay"]["until"], "sample outside replay")
        cmd.append(str(ms))
    if mode == "capture":
        check(0 <= ms <= pkg["replay"]["until"], "capture outside replay")
        png = OUT / (pkg["game"]["id"] + tag + f".{ms}.png")
        png.unlink(missing_ok=True)
        cmd += [str(ms), str(png)]
    proc = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=30)
    lines = [s for s in proc.stdout.splitlines() if s.startswith("AGE_RESULT ")]
    check(proc.returncode == 0 and lines and "ERROR:" not in proc.stderr,
          proc.stderr[:1500] or proc.stdout[:500] or "Godot failed")
    report = json.loads(lines[-1][11:])
    if mode == "capture":
        check(png.is_file(), "missing screenshot")
        report["png"] = str(png)
    return report


def regression(pkg):
    report=run(pkg,"replay")
    if "script" in pkg["game"] or pkg["game"]["template"]=="agent":
        check(report==run(pkg,"stepped"),"游戏回放结果随时间步变化，禁止保存")
    return report


def check_boundaries():
    Draft202012Validator.check_schema(SCHEMA)
    Draft202012Validator.check_schema(source.DESIGN)
    sprites()
    for entry in TEXTURES.glob("*.json"):
        texture_info(entry.stem)
    check(set(TEMPLATES) == set(RULES) == set(gameplay.ALLOWED) == set(gameplay.systems.PHASES) == set(gameplay.systems.ACTORS), "template/schema mismatch")
    host = (ROOT / "engine/arcade.gd").read_text("utf-8")
    check(set(re.findall(r'"([\w-]+)":\[preload\(', host)) == set(RULES)|{"agent"}, "runtime registry mismatch")
    for key, directory_name in TEMPLATES.items():
        template = ROOT / "framework" / directory_name
        pkg = validate({k: read(template / (k+".json")) for k in ("game", "replay")})
        check(pkg["game"]["template"] == key, f"wrong template: {key}")
    for folder, forbidden in {
        "sim": r"\b(Input|Time|AudioServer|RenderingServer|FileAccess|OS|Node2D|Node|Engine|SceneTree|get_tree|randf|randi)\b|engine/view/",
        "view": r"world\.(advance|take_damage|spawn|despawn|schedule|judge|run_agents|systems_at|apply_effects|system_skill)\s*\(|world\.[\w.]+\s*[-+*/]?=(?!=)",
    }.items():
        for script in (ROOT / "engine" / folder).rglob("*.gd"):
            for n, line in enumerate(script.read_text("utf-8").splitlines(), 1):
                check(not re.search(forbidden, line), f"boundary violation {script.name}:{n}")
    ids = [load(d.name)["game"]["id"] for d in sorted(GAMES.iterdir()) if d.is_dir()]
    return {"ok": True, "games": ids, "templates": sorted(RULES)}


def list_grid_modules():
    return RULES["grid"]["properties"]["game"]["properties"]["modules"]["items"]["enum"]


def capabilities():
    info = {"agent":{"protocol":2,"files":content.FILES,"optional":["cover.js"],"sdk":content.PROMPT,"guide":"docs/agent.md"}}
    for name, schema in RULES.items():
        game = schema["properties"]["game"]["properties"]
        replay = schema["properties"]["replay"]["properties"]
        entry = {"modules":game["modules"].get("const", list_grid_modules()),
                 "actions":replay["inputs"]["items"]["prefixItems"][1].get("enum",[replay["inputs"]["items"]["prefixItems"][1].get("pattern")]),
                 "example":"framework/"+TEMPLATES[name]}
        entry["gameplay.gd"]=gameplay.contract(name)
        entry["systems"]=gameplay.systems.contract(name)
        if "objectives" in game:
            entry["objectives"]=game["objectives"]["items"]["properties"]["event"]["enum"]
        if "logic" in game:
            rule = game["logic"]["properties"]["rules"]["items"]["properties"]
            entry["logic"] = {"events":rule["on"]["enum"],
                              "operators":rule["when"]["properties"]["op"]["enum"],
                              "actions":[list(a["properties"]) for a in rule["actions"]["items"]["oneOf"]],
                              "statuses":rule["actions"]["items"]["oneOf"][1]["properties"]["status"]["enum"],
                              "skins":sorted(sprites())}
        if name=="arena":
            entry["textures"] = sorted(f.stem for f in TEXTURES.glob("*.json"))
        if name in ("arena","grid","lane-flight"):
            entry["loadout"] = {("enemies" if slot=="enemy" else slot):list(items)
                                  for slot,items in parts().items() if name=="arena" or slot in ("hero","ability")}
            entry["animation"] = list(game["animation"]["properties"])
        info[name] = entry
    return info


def review(pkg):
    report = run(pkg, "replay")
    until = pkg["replay"]["until"]
    issues = []
    for field, expected in pkg["replay"]["expect"].items():
        if report.get(field) != expected:
            issues.append({"field":field, "expected":expected, "actual":report.get(field)})
    frames = {until}
    triggers = []
    for event in report["events"]:
        if "rules" in event:
            triggers.append(event)
        if event["kind"] in ("cast","uppercut","hurt","block","counter","pulse","shield") and len(frames)<5:
            frames.add(min(until, event["ms"]+100))
    captures = []
    for ms in sorted(frames):
        visible = run(pkg,"capture",ms)
        captures.append({"ms":ms,"path":visible.pop("png")})
        if ms != until:
            inputs = [item for item in pkg["replay"]["inputs"] if item[0]<=ms]
            partial = {**pkg, "replay":{**pkg["replay"],"until":ms,"inputs":inputs}}
            baseline = run(partial,"replay")
        else:
            baseline = report
        if visible != baseline:
            issues.append({"ms":ms,"mismatch":[k for k in set(visible)|set(baseline)
                                               if visible.get(k)!=baseline.get(k)]})
    path = OUT / (pkg["game"]["id"]+".review.json")
    summary = {"ok":not issues,"game":pkg["game"]["id"],"issues":issues,"frames":captures,
               "rulesFired":sum(len(e["rules"]) for e in triggers),"file":str(path)}
    write(path, {**summary, "report":report})
    return summary


def publish_preview(path, pkg, revision):
    draft = path.with_suffix(".tmp")
    write(draft, {"game":gameplay.runtime(pkg["game"]),"revision":revision})
    draft.replace(path)


def watch(name, pkg):
    if name.endswith(".age"):
        raise ValueError("watch requires a source game id")
    OUT.mkdir(exist_ok=True)
    cmd = [GODOT, "--path", str(ROOT)]
    if not (ROOT / ".godot/imported").exists():
        subprocess.run(cmd+["--headless","--import"],check=True,timeout=120)
    config_files=[ROOT/"framework"/f for f in ("parts.json","sprites.json")]

    def snapshot():
        code=directory(name)/"gameplay.gd"
        files=sorted(f for f in directory(name).rglob("*") if f.suffix in (".js",".json"))
        return [(str(f),f.stat().st_mtime_ns) for f in files+config_files+sorted(TEXTURES.glob("*.json"))]+[code.stat().st_mtime_ns if code.exists() else None]

    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        path = Path(folder)/"preview.json"
        revision = 1
        previous = snapshot()
        publish_preview(path,pkg,revision)
        proc = subprocess.Popen(cmd+["--","watch",str(path)])
        try:
            while proc.poll() is None:
                time.sleep(0.35)
                try:
                    current = snapshot()
                    if previous == current:
                        continue
                    previous = current
                    fresh = load(name)
                    if fresh["game"]["template"]=="agent":
                        content.test_project(sys.modules[__name__],fresh)
                    publish_preview(path,fresh,revision+1)
                    revision += 1
                    print(json.dumps({"reloaded":name,"revision":revision}),flush=True)
                except (ValueError,OSError,RecursionError) as exc:
                    print(json.dumps({"retained":revision,"error":str(exc)}),flush=True)
        except KeyboardInterrupt:
            proc.terminate()
            proc.wait(timeout=5)
        if proc.returncode and proc.returncode>0:
            raise ValueError("preview exited unexpectedly")
    return {"game":name,"revision":revision}


def create_game(name,template,seed=None):
    check(template in TEMPLATES,"unknown template")
    dest = directory(name)
    check(not dest.exists(), "game already exists")
    if seed is not None:
        template = "arena"
    pkg = {k: read(ROOT / "framework" / TEMPLATES[template] / (k+".json")) for k in ("game", "replay")}
    pkg["game"].update(id=name, title=name.replace("-", " ").title()[:32])
    if seed is not None:
        generate_arena(pkg,seed)
    validate(pkg)
    dest.mkdir()
    if "script" in pkg["game"]:
        (dest/"gameplay.gd").write_bytes(pkg["game"].pop("script").encode())
    for k, v in pkg.items():
        write(dest / (k+".json"), v)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices="share simulate playtest invent export-media lint design studio sample edit plan analyze tune watch parts import-sprite generate review check capabilities lobby create validate inspect build play replay test capture".split())
    p.add_argument("game", nargs="?", default="beat-boxing")
    p.add_argument("--ms", type=int)
    p.add_argument("--visible", action="store_true")
    p.add_argument("--template", choices=TEMPLATES, default="rhythm-boxing")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--png",nargs="+")
    p.add_argument("--frames",type=int,default=1)
    p.add_argument("--frame-ms",type=int,default=120)
    p.add_argument("--changes",type=Path)
    p.add_argument("--save",action="store_true")
    p.add_argument("--idea",action="append")
    p.add_argument("--base")
    p.add_argument("--output",type=Path)
    args = p.parse_args()
    op, name = args.command, args.game
    if op=="share":
        return publish.share(sys.modules[__name__],name,args.output)
    if op=="playtest":
        return qa.run(sys.modules[__name__],load(name,simulation_only=not args.visible),visual=args.visible)
    if op=="simulate":
        if __package__:
            from . import simulate
        else:
            import simulate
        simulate.serve(sys.modules[__name__],load(name,simulation_only=True))
        sys.exit(0)
    if op=="invent":
        if __package__:
            from . import dialog
        else:
            import dialog
        check(args.idea and name!="beat-boxing","invent needs a new id and --idea")
        check(not directory(name).exists(),"项目已存在")
        brief,history={},[]
        for message in args.idea[:-1]:
            turn=dialog.dispatch(dict(op="discuss",message=message,brief=brief,history=history))
            brief=turn["brief"]
            history.extend([dict(role="我",text=message),dict(role="创意 AI",text=turn["reply"])])
        result=dialog.dispatch(dict(op="generate",message=args.idea[-1],brief=brief,history=history,id=name))
        if args.save:
            result=dialog.dispatch(dict(op="commit",draft=result["draft"]))
        result.pop("pkg")
        return result
    if op=="export-media":
        directory(name)
        folder=args.output or publish.assets_dir(name)
        return content.export(sys.modules[__name__],name,folder)
    if op=="lint":
        game=load(name)["game"]
        runtime=gameplay.runtime(game)
        if game["template"]=="agent":
            plan=run(load(name),"preview")
            return dict(ok=True,game=name,protocol=2,files=["game.json",*content.split(game)[1],"tests/replay.json"],events=len(plan["events"]),
                        sprites=list(runtime["media"]["sprites"]),sounds=list(runtime["media"]["sounds"]))
        tables=runtime.get("tables",{})
        return dict(ok=True,game=name,template=game["template"],
                    systems=gameplay.systems.manifest(runtime.get("agent_systems",{})),hooks={key:sum(map(len,rows)) for key,rows in tables.items()})
    if op=="design":
        if __package__:
            from . import designer
        else:
            import designer
        check(args.idea and name!="beat-boxing","design needs a new id and --idea")
        draft = ""
        for message in args.idea:
            result = designer.propose({"id":name,"message":message,"draft":draft,"base":args.base,"seed":args.seed})
            check("draft" in result,result["reply"])
            draft = result["draft"]
        if args.save:
            result = designer.publish(draft)
        result.pop("pkg")
        return result
    if op in ("studio","edit"):
        if __package__:
            from . import sdk
        else:
            import sdk
        if op=="studio":
            return sdk.studio(name, args.ms)
        check(args.changes is not None,"edit needs --changes FILE")
        return sdk.Game(name).edit(read(args.changes), ms=args.ms, save=args.save)
    if op=="parts":
        return parts()
    if op=="import-sprite":
        return import_sprite(name,args.png,args.frames,args.frame_ms)
    if op == "check":
        return check_boundaries()
    if op == "capabilities":
        return capabilities()
    if op == "lobby":
        games = []
        skipped = []
        for entry in sorted(GAMES.iterdir()):
            if not entry.is_dir():
                continue
            try:
                games.append(load(entry.name)["game"])
            except (ValueError,OSError,RecursionError) as exc:
                skipped.append({"game":entry.name,"error":str(exc)})
        check(games, "no games available")
        return {**run({"game":games[0], "catalog":games}, "lobby"),"skipped":skipped}
    if op in ("create","generate"):
        create_game(name,args.template,args.seed if op=="generate" else None)
    pkg = load(name,simulation_only=op=="replay")
    if op in ("create", "validate","generate"):
        return {"ok": True, "game": name, **({"seed":args.seed} if op=="generate" else {})}
    if op in ("analyze","tune"):
        data = getattr(balance,op)(pkg,run)
        dest = OUT / (pkg["game"]["id"]+"."+op+".json")
        write(dest,data)
        return data
    if op == "watch":
        return watch(name,pkg)
    if op == "inspect":
        return pkg
    if op == "review":
        return review(pkg)
    if op == "test":
        report = regression(pkg)
        for key, value in pkg["replay"]["expect"].items():
            check(report[key] == value, f"{key}: expected {value}, got {report[key]}")
        if args.visible:
            visible = run(pkg, "capture", pkg["replay"]["until"])
            visible.pop("png")
            check(visible == report, "presentation changed outcome")
        return {"ok": True, "events": len(report["events"]), "visible": args.visible,
                **pkg["replay"]["expect"]}
    return run(pkg, op, pkg["replay"]["until"] if args.ms is None else args.ms)


if __name__ == "__main__":
    try:
        result = main()
        print(json.dumps(result, ensure_ascii=True))
        if result.get("ok") is False:
            sys.exit(1)
    except (ValueError, OSError, subprocess.SubprocessError, RecursionError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        sys.exit(1)
