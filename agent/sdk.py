"""Local AGE authoring API. All writes go through source validation."""
from copy import deepcopy
import json
import subprocess
import time
import shutil
import sys
import os
import tempfile
from pathlib import Path

if __package__:
    from . import age,provider
else:
    import age,provider


def merge(source, changes):
    if not isinstance(changes,dict):
        return deepcopy(changes)
    result = deepcopy(source) if isinstance(source,dict) else {}
    for key,value in changes.items():
        if value is None:
            result.pop(key,None)
        else:
            result[key] = merge(result.get(key),value)
    return result


def compare(a,b):
    cmd = [age.GODOT,"--headless","--path",str(age.ROOT),"--script","agent/compare.gd","--",a,b]
    proc = subprocess.run(cmd,capture_output=True,text=True,errors="replace",timeout=20)
    lines = [s for s in proc.stdout.splitlines() if s.startswith("AGE_DIFF ")]
    age.check(proc.returncode==0 and lines,proc.stderr or "image comparison failed")
    _,pixels,total = lines[0].split()
    return {"changed":int(pixels),"total":int(total),"percent":round(100*int(pixels)/int(total),3)}


class Game:
    def __init__(self,name):
        self.name = name
        self.folder = age.directory(name)

    @classmethod
    def create(cls,name,template="grid"):
        game = cls(name)
        age.create_game(name,template)
        return game

    def inspect(self):
        return age.load(self.name)

    def run(self,mode="replay",ms=None):
        age.check(mode in ("sample","capture","plan","play","build","replay","review","analyze"),"unknown operation")
        pkg = self.inspect()
        if mode=="review":
            return age.review(pkg)
        if mode=="analyze":
            return age.balance.analyze(pkg,age.run)
        return age.run(pkg,mode,pkg["replay"]["until"] if ms is None else ms)

    def edit(self,changes,*,ms=None,save=False):
        age.check(isinstance(changes,dict) and changes and "id" not in changes,"expected game fields without id")
        file = self.folder/"game.json"
        original,_ = age.source.read_source(self.folder,age.read)
        before = self.inspect()
        changed = merge(original,changes)
        age.check("script" not in original or "script" in changed,"不能通过补丁删除 gameplay.gd")
        after = age.validate({"game":changed,"replay":before["replay"]})
        if original["template"]=="agent":
            age.run(after,"preview")
        encoded = json.dumps(changed,ensure_ascii=False,indent=2,allow_nan=False).encode()
        age.check(len(encoded)<=512000,"edited game too large")
        stamp = before["replay"]["until"] if ms is None else ms
        left = age.run(before,"capture",stamp,tag=".before")
        right = age.run(after,"capture",stamp,tag=".after")
        images = [left.pop("png"),right.pop("png")]
        pixels = compare(*images)
        changeset = {k:[left.get(k),right.get(k)] for k in sorted(set(left)|set(right))
                     if k not in ("events","entities","cells","tokens") and left.get(k)!=right.get(k)}
        actual = age.regression(after)
        issues = {k:[v,actual.get(k)] for k,v in after["replay"]["expect"].items() if actual.get(k)!=v}
        report = {"game":self.name,"ms":stamp,"images":images,"pixels":pixels,"changes":changeset,
                  "events_changed":left["events"]!=right["events"],"expect_mismatch":issues,
                  "saved":False,"patch":changes}
        if save:
            age.check(not issues, f"replay expectations failed: {issues}")
            age.check(age.source.read_source(self.folder,age.read)[0]==original and self.inspect()==before,"source changed during preview")
            history = age.OUT/"history"/self.name
            history.mkdir(parents=True,exist_ok=True)
            if original["template"]=="agent" and original!=changed:
                age.content.workspace.snapshot(age,self.name,before)
            report["backup"] = age.source.save(self.folder,changed,history)
            report["saved"] = True
        age.write(age.OUT/(self.name+".compare.json"),report)
        return report


def codex_path():
    for key in ("AGE_CODEX","CODEX_APP_RUNTIME_CLI_PATH"):
        if os.environ.get(key) and Path(os.environ[key]).is_file():
            return os.environ[key]
    if sys.platform=="darwin":
        cli=shutil.which("codex")
        if cli:
            return cli
        for base in (Path("/Applications"),Path.home()/"Applications"):
            exe=base/"Codex.app/Contents/Resources/codex"
            if exe.is_file() and os.access(exe,os.X_OK):
                return str(exe)
        return None
    exe = shutil.which("codex.exe")
    if exe or os.name!="nt":
        return exe or shutil.which("codex")
    # Desktop installations do not always register the CLI in Explorer's PATH.
    ps = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe"
    try:
        result = subprocess.run([str(ps),"-NoProfile","-NonInteractive","-Command",
                                 "(Get-AppxPackage -Name OpenAI.Codex | Select-Object -First 1).InstallLocation"],
                                capture_output=True,text=True,timeout=5,creationflags=subprocess.CREATE_NO_WINDOW)
        if result.stdout.strip():
            app = Path(result.stdout.strip())/"app/resources/codex.exe"
            if app.is_file():
                return str(app)
    except (OSError,subprocess.TimeoutExpired):
        pass
    return None


def studio_data(name,ms=None):
    games = []
    skipped = []
    for d in sorted(age.GAMES.iterdir()):
        if not d.is_dir():
            continue
        try:
            pkg = age.load(d.name)
        except (OSError,ValueError) as err:
            skipped.append({"game":d.name,"error":str(err)})
            continue
        report = age.OUT/(d.name+".compare.json")
        if report.exists():
            try:
                meta = age.read(report)
                stamp = meta["ms"]
                if type(stamp) is int and all((age.OUT/f"{d.name}.{tag}.{stamp}.png").is_file()
                                              for tag in ("before","after")):
                    pkg["diff"] = {"ms":stamp,"percent":float(meta["pixels"]["percent"]),"saved":bool(meta["saved"])}
            except (KeyError,TypeError,ValueError,OSError):
                pass
        games.append({**pkg,"game":age.gameplay.runtime(pkg["game"])})
    names = [item["game"]["id"] for item in games]
    age.check(name in names,f"game not available: {name} {skipped}")
    selected = names.index(name)
    until = games[selected]["replay"]["until"]
    stamp = min(12600,until//2) if ms is None else ms
    age.check(0<=stamp<=until,"time outside replay")
    ai=provider.public()
    return {"ai":ai,"codex":ai["provider"] in ("codex","codex_api") and bool(codex_path()),"games":games,"selected":selected,"ms":stamp,"sprites":age.sprites(),
            "textures":sorted(f.stem for f in age.TEXTURES.glob("*.json")),"skipped":skipped}


def studio(name="ember-patrol",ms=None,*,replace=False):
    catalog = studio_data(name,ms)
    age.OUT.mkdir(exist_ok=True)
    path = age.OUT/"studio.json"
    age.write(path,catalog)
    cmd = [age.GODOT,"--path",str(age.ROOT)]
    if not (age.ROOT/".godot/imported").exists():
        subprocess.run(cmd+["--headless","--import"],check=True,timeout=120)
    cmd+=["--resolution","1280x800","--","studio",str(path)]
    if replace:
        os.execv(cmd[0],cmd)
    proc = subprocess.Popen(cmd)
    return {"pid":proc.pid,"games":len(catalog["games"]),"skipped":catalog["skipped"]}
