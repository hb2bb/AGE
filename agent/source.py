"""Source layout adapters. The runtime always receives one canonical package."""
import json
import os
import tempfile
import time
from pathlib import Path


GROUPS = {
    "game": {"id","template","modules","protocol"},
    "entities": {"player","health","enemy","movement","combat","objects","variants","loadout"},
    "abilities": {"weapon","skill","impact","combos","logic"},
    "levels": {"stacks","offsets","ammo","walls","duration","board","spawners","tick","goal","rhythm","track","objectives"},
    "ui": {"title","palette"},
    "assets": {"scene","music","skin","texture","animation"},
}
DESIGN = json.loads((Path(__file__).resolve().parents[1]/"framework/design.schema.json").read_text("utf-8"))


def check_design(data):
    from jsonschema import Draft202012Validator
    error = next(Draft202012Validator(DESIGN).iter_errors(data),None)
    if error:
        raise ValueError(f"design {error.json_path}: {error.message[:180]}")


def rename_directory(source, dest):
    """Windows can briefly lock freshly written or scanned directories."""
    for delay in (.04,.08,.16,.32,.64,None):
        try:
            source.rename(dest)
            return
        except PermissionError:
            if os.name!="nt" or delay is None or dest.exists():
                raise
            time.sleep(delay)


def layout(folder):
    return (folder/"design.json").exists()


def partition(game):
    result = {}
    for group,keys in GROUPS.items():
        result[group+".json"] = {k:v for k,v in game.items() if k in keys}
    if sum(map(len,result.values()))!=len(game)-int("script" in game):
        raise ValueError("unmapped source fields")
    return result


def read_source(folder,read):
    files = {f.name for f in folder.iterdir()}
    if "simulation.js" in files:
        if __package__:
            from . import content
        else:
            import content
        return content.read_source(folder,read)
    def attach(game):
        if not isinstance(game,dict) or "script" in game:
            raise ValueError("game scripts belong in gameplay.gd")
        if "gameplay.gd" in files:
            path=folder/"gameplay.gd"
            if not path.is_file() or path.resolve()!=path or path.stat().st_size>4096:
                raise ValueError("invalid gameplay.gd")
            game["script"]=path.read_text("utf-8")
        return game
    config=files-{"gameplay.gd"}
    if config=={"game.json","replay.json"}:
        return attach(read(folder/"game.json")),read(folder/"replay.json")
    tests = folder/"tests"
    if config!={group+".json" for group in GROUPS}|{"design.json","tests"} or not tests.is_dir() or tests.resolve()!=tests:
        raise ValueError("unexpected game files")
    if {f.name for f in tests.iterdir()}!={"replay.json"}:
        raise ValueError("unexpected test files")
    check_design(read(folder/"design.json"))
    game = {}
    for group,keys in GROUPS.items():
        section = read(folder/(group+".json"))
        if not isinstance(section,dict) or not section.keys()<=keys:
            raise ValueError(f"invalid field in {group}.json")
        game.update(section)
    return attach(game),read(tests/"replay.json")


def write_new(folder,game,replay,design,write):
    check_design(design)
    if folder.exists():
        raise FileExistsError("项目已存在，请换一个名称。")
    with tempfile.TemporaryDirectory(dir=folder.parent.parent) as tmp:
        stage = Path(tmp)/"source"
        (stage/"tests").mkdir(parents=True)
        for filename,section in partition(game).items():
            write(stage/filename,section)
        if "script" in game:
            (stage/"gameplay.gd").write_bytes(game["script"].encode())
        write(stage/"tests/replay.json",replay)
        write(stage/"design.json",design)
        rename_directory(stage,folder)


def save(folder,game,history):
    modular=layout(folder)
    plain={k:v for k,v in game.items() if k!="script"}
    sections=partition(plain) if modular else {"game.json":plain}
    if game["template"]=="agent":
        if __package__:
            from .content import split
        else:
            from content import split
        modular=True
        plain,files=split(game)
        sections={"game.json":plain,**files}
        if {p.relative_to(folder).as_posix() for p in folder.glob("*/*.js")}!={f for f in files if "/" in f}:
            raise ValueError("请用 Agent 草稿添加或删除模块")
    code="gameplay.gd"
    if (folder/code).exists() and "script" not in game:
        raise ValueError("请明确移除 gameplay.gd，不能通过配置补丁删除代码")
    if "script" in game:
        sections[code]=game["script"]
    stamp=str(time.time_ns())
    backup=history/stamp if modular or code in sections else history/(stamp+".json")
    with tempfile.TemporaryDirectory(dir=folder.parent.parent) as tmp:
        stage=Path(tmp)
        originals={}
        for filename,value in sections.items():
            path=folder/filename
            data=path.read_bytes() if path.exists() else None
            if data is not None:
                current=path.read_text("utf-8") if filename.endswith((".gd",".js")) else json.loads(data)
                if current==value:
                    continue
                dest=backup/filename if modular or code in sections else backup
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(data)
            elif filename==code:
                backup.mkdir(parents=True,exist_ok=True)
                (backup/"added.json").write_text(json.dumps([code]),encoding="utf-8")
            originals[filename]=data
            text=value if filename.endswith((".gd",".js")) else json.dumps(value,ensure_ascii=False,indent=2)
            (stage/filename).parent.mkdir(exist_ok=True)
            (stage/filename).write_bytes(text.encode())
        done=[]
        try:
            for key in originals:
                (stage/key).replace(folder/key)
                done.append(key)
        except OSError:
            for key in done:
                if originals[key] is None:
                    (folder/key).unlink()
                else:
                    (folder/key).write_bytes(originals[key])
            raise
    return str(backup) if originals and backup.exists() else None
