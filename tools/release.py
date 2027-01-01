"""Build the self-contained Windows x64 development kit from the verified local tools."""
import hashlib
import json
from pathlib import Path
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from agent import age

OUT = ROOT/"release"
CACHE = ROOT/".tools/dist"
BASE = "https://raw.githubusercontent.com/godotengine/godot/4.8-stable/"
ARCHIVE = OUT/"AGE-Studio-1.1.0-win64.zip"
SAMPLES = "beat-boxing ember-patrol fox-garden moon-garden neon-watch nova-rush rain-guard star-drift moon-draw sky-forge spark-trail tide-watch star-candy iron-dawn sky-reef".split()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def fetch(name, url, expected):
    path = CACHE/name
    if not path.exists():
        urllib.request.urlretrieve(url,path)
    if digest(path)!=expected.lower():
        raise ValueError("unexpected digest: "+name)
    return path


def sample_files():
    for name in SAMPLES:
        age.load(name)
        folder=ROOT/"games"/name
        files=["game.json","replay.json"]
        if (folder/"simulation.js").exists():
            files=list(age.content.FILES)+[f.relative_to(folder) for f in folder.glob("*/*.js")]
        elif age.source.layout(folder):
            files=[k+".json" for k in age.source.GROUPS]+["design.json","tests/replay.json"]
        if (folder/"gameplay.gd").exists():
            files.append("gameplay.gd")
        for filename in files:
            yield folder/filename


def godot_licenses():
    for name,sha in {
        "LICENSE.txt":"B0435E3B3E4E55238F05F4B306F30524A1B2E20147810D436EAA554FA6855C80",
        "COPYRIGHT.txt":"6ACD88CFABBCDCA0E435CB90B2F90145E06BDD84231B63A420A9EE3585F1A07A",
        "AUTHORS.md":"8F8EF98A147594B07B35F56640823411EF8F84A34A9CE9453EB64921A2C8A6C2"
    }.items():
        yield name,fetch(name,BASE+name,sha)


def build():
    age.check_boundaries()
    OUT.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True,parents=True)
    (OUT/".gdignore").touch()
    python = fetch("python.zip","https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip",
                   "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3")
    godot = ROOT/".tools/godot.zip"
    if digest(godot)!="a7e86c1dcbf8a1846f5f26c3d35a2bdd222459b5fc74c52f13f4422941e38001":
        raise ValueError("unexpected Godot archive")
    deps = ROOT/".tools/python"
    if not (deps/"rpds/rpds.cp312-win_amd64.pyd").exists():
        raise ValueError("run setup with Python 3.12 x64")
    stage = ARCHIVE.with_suffix(".tmp")
    with zipfile.ZipFile(stage,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=4) as out:
        def add(path):
            if path.is_file() and not path.is_symlink() and "__pycache__" not in path.parts and path.suffix not in (".tmp",".pyc"):
                out.write(path,"AGE/"+path.relative_to(ROOT).as_posix())
        for name in ("age.cmd","Web.cmd","Arcade.cmd","Studio.cmd","Verify.cmd","Play.cmd","EmberPatrol.cmd",
                     "NeonWatch.cmd","README.md","AGENTS.md","project.godot","requirements.txt","START.txt",
                     "games/.gdignore",".tools/.gdignore"):
            if not (ROOT/name).is_file():
                raise FileNotFoundError(name)
            add(ROOT/name)
        for folder in ("agent","engine","framework","tests","docs","web/static",".tools/python"):
            for path in sorted((ROOT/folder).rglob("*")):
                if folder==".tools/python" and "bin" in path.parts:
                    continue
                add(path)
        for filename in sample_files():
            add(filename)
        for name,path in godot_licenses():
            out.write(path,"AGE/licenses/godot/"+name)
        with zipfile.ZipFile(godot) as binaries:
            for name in binaries.namelist():
                out.writestr("AGE/.tools/"+name,binaries.read(name))
        with zipfile.ZipFile(python) as binaries:
            for name in binaries.namelist():
                content = binaries.read(name)
                if name=="python312._pth":
                    content = b"python312.zip\n.\n../python\n../../.\n../../agent\n"
                out.writestr("AGE/.tools/runtime/"+name,content)
        out.writestr("AGE/build/.gdignore","")
    stage.replace(ARCHIVE)
    checksum = digest(ARCHIVE)
    ARCHIVE.with_suffix(".sha256").write_text(checksum+"  "+ARCHIVE.name+"\n",encoding="ascii")
    print(json.dumps({"path":str(ARCHIVE),"size":ARCHIVE.stat().st_size,"sha256":checksum}))


if __name__=="__main__":
    build()
