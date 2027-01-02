"""Ship only the web host, headless engine, schema files and operator guide."""
import json
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
FILES="""project.godot requirements.txt docs/server.md deploy/age.service deploy/age-location.conf
deploy/configure.py agent/chat_schema.json framework/design.schema.json framework/package.schema.json
framework/parts.json framework/sprites.json engine/arcade.tscn""".split()
FILES+=["agent/"+n+".py" for n in """
__init__ age balance content creative designer dialog gameplay hall js_worker monitor parts provider
publish qa sdk shared simulate source systems topic transcript webstudio workspace""".split()]
FILES+=["web/static/"+n for n in """
admin.html ui.js app.js covers.js export.js hall.js index.html license.txt logo.svg monitor.css monitor.js player.js studio.css
transcript.css transcript.js vm.js""".split()]
FILES+=[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/"engine").rglob("*.gd"))]


def examples():
    # Bundle only the playable exports of the repository's named sample projects.
    sys.path.insert(0,str(ROOT))
    from agent import age,webstudio
    if age.GAMES!=ROOT/"games":
        raise ValueError("Build from the repository examples without AGE_GAMES_DIR")
    names=("ds-prism","ds-grove","sky-reef","ds-pulse","ds-orbit","ds-tide",
           "tide-watch","star-candy","iron-dawn")
    result={}
    for name in names:
        source=webstudio.read_project(name)
        pkg=webstudio.playable(source)
        pkg["poster"]=age.content.make_poster(pkg,source["game"].get("cover",""))
        age.check(pkg["poster"]["kind"]!="placeholder","缺少样例封面 "+name)
        result[name]=pkg
    return result


def build(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(path,"w",compression=ZIP_DEFLATED) as output:
        for name in FILES:
            source=ROOT/name
            if source.resolve()!=source or not source.is_file():
                raise ValueError(name)
            output.writestr(name,source.read_bytes().replace(b"\r\n",b"\n"))
        output.writestr("web/showcase.json",json.dumps(examples(),ensure_ascii=False,separators=(",",":")))
        output.writestr("README.md",(ROOT/"docs/server.md").read_bytes())
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Invalid ZIP")
    print(path,path.stat().st_size,"bytes")


if __name__=="__main__":
    build(ROOT/"release/AGE-Server.zip")
