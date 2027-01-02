"""Ship only the web host, headless engine, schema files and operator guide."""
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
app.js export.js hall.js index.html license.txt logo.svg monitor.css monitor.js player.js studio.css
transcript.css transcript.js vm.js""".split()]
FILES+=[p.relative_to(ROOT).as_posix() for p in sorted((ROOT/"engine").rglob("*.gd"))]


def build(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(path,"w",compression=ZIP_DEFLATED) as output:
        for name in FILES:
            source=ROOT/name
            if source.resolve()!=source or not source.is_file():
                raise ValueError(name)
            output.writestr(name,source.read_bytes().replace(b"\r\n",b"\n"))
        output.writestr("README.md",(ROOT/"docs/server.md").read_bytes())
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Invalid ZIP")
    print(path,path.stat().st_size,"bytes")


if __name__=="__main__":
    build(ROOT/"release/AGE-Server.zip")
