"""Start a bundled, read-only macOS installation with per-user games and import cache."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import traceback

HERE = Path(__file__).resolve().parent
HOME = Path.home()/"Library"/"Application Support"/"AGE Studio"
GODOT = HERE/"Godot.app/Contents/MacOS/Godot"


def install_folder(source, dest, *, ignore=None):
    """Publish a complete directory once, even if Studio and Arcade start together."""
    if dest.is_dir():
        return
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        staged=Path(scratch)/"stage"
        shutil.copytree(source,staged,ignore=ignore)
        try:
            staged.rename(dest)
        except OSError:
            if not dest.is_dir():
                raise


def prepare(kit,home,revision):
    root=home/"versions"/revision
    install_folder(kit,root,ignore=shutil.ignore_patterns("games","__pycache__","*.pyc"))
    games=home/"games"
    games.mkdir(parents=True,exist_ok=True)
    for sample in sorted((kit/"games").iterdir()):
        if sample.is_dir():
            install_folder(sample,games/sample.name)
    (root/"build").mkdir(exist_ok=True)
    # Old kits kept validated drafts under their revision-specific build directory.
    private=home/".age-studio"
    marker=private/"legacy-drafts-imported"
    if not marker.exists():
        drafts=private/"drafts"
        drafts.mkdir(parents=True,exist_ok=True)
        for path in (home/"versions").glob("*/build/agent-drafts/*.json"):
            if not path.is_symlink() and path.is_file() and path.stat().st_size<=512000 and not (drafts/path.name).exists():
                shutil.copy2(path,drafts/path.name)
        marker.touch()
    return root,games


def environment(games):
    os.environ["AGE_PYTHON"]=sys.executable
    os.environ["AGE_GODOT"]=str(GODOT)
    os.environ["AGE_GAMES_DIR"]=str(games.resolve())
    os.environ["PYTHONDONTWRITEBYTECODE"]="1"
    os.environ["PYTHONUTF8"]="1"
    paths=["/opt/homebrew/bin","/usr/local/bin",str(Path.home()/".local/bin"),
           str(Path.home()/".volta/bin"),"/usr/bin","/bin","/usr/sbin","/sbin"]
    os.environ["PATH"]=os.pathsep.join([os.environ.get("PATH",""),*paths]).strip(os.pathsep)
    for key in ("PYTHONHOME","PYTHONPATH"):
        os.environ.pop(key,None)


def main(argv):
    meta=json.loads((HERE/"kit.json").read_text("utf-8"))
    root,games=prepare(HERE/"kit",HOME,meta["revision"])
    environment(games)
    sys.path.insert(0,str(root))
    os.chdir(root)
    from agent import age,sdk
    if argv[:1]==["--web"]:
        os.execv(sys.executable,[sys.executable,str(root/"agent/webstudio.py"),*argv[1:]])
    if argv[:1]==["--cli"]:
        os.execv(sys.executable,[sys.executable,str(root/"agent/age.py"),*argv[1:]])
    if argv[:1]==["--verify"]:
        print("AGE Studio",meta["version"],meta["arch"],flush=True)
        print("Games:",games,flush=True)
        for name in meta["samples"]:
            pkg=age.load(name)
            report=age.regression(pkg)
            for key,expected in pkg["replay"]["expect"].items():
                age.check(report.get(key)==expected,f"{name}: {key} mismatch")
            if pkg["game"]["template"]=="agent":
                age.run(pkg,"preview")
            print("PASS",name,flush=True)
        print("Codex CLI:",sdk.codex_path() or "not detected (optional)")
        return
    if argv[:1]==["--arcade"]:
        subprocess.run([sys.executable,str(root/"agent/age.py"),"lobby"],check=True)
        return
    sdk.studio("tide-watch",replace=True)


if __name__=="__main__":
    args=sys.argv[1:]
    gui=not args or args[0].startswith("-psn")
    if gui:
        log=Path.home()/"Library/Logs/AGE Studio/launch.log"
        log.parent.mkdir(exist_ok=True,parents=True)
        with log.open("wb") as file:
            os.dup2(file.fileno(),1,inheritable=True)
            os.dup2(file.fileno(),2,inheritable=True)
    try:
        main(args)
    except Exception:
        traceback.print_exc()
        if gui:
            subprocess.run(["/usr/bin/osascript","-e",
                'display alert "AGE Studio 启动失败" message "请查看 ~/Library/Logs/AGE Studio/launch.log" as critical'])
        sys.exit(1)
