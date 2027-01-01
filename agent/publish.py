"""Package one checked game. File allowlists keep editor history and other games private."""
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import time
import zipfile


def assets_dir(name):
    default=Path(r"D:\amazing_project\游戏素材")
    root=Path(os.environ.get("AGE_ART_ROOT",str(default/"AGE" if default.is_dir() else Path.home()/"Pictures"/"AGE")))
    return root/name/str(time.time_ns())


def add_tree(z,root,prefix,keep=lambda f:True):
    for path in sorted(root.rglob("*")):
        rel=path.relative_to(root)
        if (not path.is_file() or path.is_symlink() or "__pycache__" in rel.parts or
                path.suffix in {".pyc",".tmp"} or not keep(rel)):
            continue
        z.write(path,prefix+rel.as_posix())


def add_windows(z,root):
    exe="Godot_v4.8-stable_win64.exe"
    z.write(root/".tools"/exe,"Player/"+exe)
    tools=root/".tools"
    if (tools/"runtime/python.exe").is_file():
        add_tree(z,tools/"runtime","Player/.tools/runtime/")
    else:
        with zipfile.ZipFile(tools/"dist/python.zip") as src:
            for name in src.namelist():
                z.writestr("Player/.tools/runtime/"+name,
                           b"python312.zip\n.\n../python\n" if name=="python312._pth" else src.read(name))
    add_tree(z,tools/"python","Player/.tools/python/",lambda f:f.parts[0].startswith(("quickjs","_quickjs")))
    for name in ("AUTHORS.md","LICENSE.txt","COPYRIGHT.txt"):
        file=root/"licenses/godot"/name
        z.write(file if file.exists() else tools/"dist"/name,"Player/licenses/godot/"+name)
    z.writestr("Player/Play.cmd",('@echo off\r\ncd /d "%~dp0"\r\nset "AGE_PYTHON="\r\n'
              'start "" "'+exe+'" --path . -- play "%CD%\\game.json"\r\n').encode("ascii"))


def add_mac(z):
    resources=Path(sys.executable).resolve().parents[2]
    if not (resources/"Godot.app/Contents/MacOS/Godot").is_file():
        raise ValueError("请从 AGE Studio.app 打开游戏以打包 macOS 运行环境。")
    for folder in ("Godot.app","python","licenses"):
        add_tree(z,resources/folder,"Player/.tools/"+folder+"/")
    entry=zipfile.ZipInfo("Player/Play.command")
    entry.create_system=3
    entry.external_attr=0o100755<<16
    z.writestr(entry,b'#!/bin/sh\ncd "$(dirname "$0")" || exit 1\nexport AGE_PYTHON="$PWD/.tools/python/bin/python3.12"\nexec .tools/Godot.app/Contents/MacOS/Godot --path . -- play "$PWD/game.json"\n')


def share(age,name,target=None):
    age.directory(name)
    pkg=age.load(name)
    age.check(pkg["game"]["template"]=="agent","独立发布支持 Agent 项目")
    age.content.test_project(age,pkg)
    out=Path(target).resolve() if target else age.GAMES.parent/"exports"/name/str(time.time_ns())
    out.parent.mkdir(parents=True,exist_ok=True)
    if not target:
        (age.GAMES.parent/"exports"/".gdignore").touch()
    age.check(not out.exists(),"请使用尚未创建的分享目录")
    suffix="win64" if os.name=="nt" else "macOS-"+platform.machine()
    filename=name+"-"+suffix+".zip"
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)/"share"
        stage.mkdir()
        age.write(stage/(name+".age"),pkg)
        game=age.gameplay.runtime(pkg["game"])
        with zipfile.ZipFile(stage/filename,"w",zipfile.ZIP_DEFLATED,compresslevel=2) as z:
            z.write(age.ROOT/"project.godot","Player/project.godot")
            z.write(age.ROOT/"agent/js_worker.py","Player/agent/js_worker.py")
            add_tree(z,age.ROOT/"engine","Player/engine/",lambda p:p.suffix in (".gd",".tscn") and p.name not in
                     {"studio.gd","dialog.gd","creative_board.gd","library.gd"})
            z.writestr("Player/.tools/.gdignore","")
            z.writestr("Player/game.json",json.dumps(dict(game=game),ensure_ascii=False))
            entry="Play.cmd" if os.name=="nt" else "Play.command"
            z.writestr("Player/说明.txt",game["title"]+"\n\n请完整解压后双击 "+entry+"。\n\n"+game["controls"]+"\n")
            if os.name=="nt":
                add_windows(z,age.ROOT)
            elif sys.platform=="darwin":
                add_mac(z)
            else:
                raise ValueError("此系统暂不支持独立打包")
        age.source.rename_directory(stage,out)
    return dict(directory=str(out),archive=filename,reply="已导出两份文件。\n给玩家发 "+suffix+" 压缩包，解压后打开 "+entry+
                "。给创作者发 .age 文件，在「我的游戏」里导入。两者均包含游戏代码，不含聊天或历史。\n"+str(out))
