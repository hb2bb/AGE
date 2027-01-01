"""Cross-build both AGE Studio macOS bundles. See docs/macos.md."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import os
import plistlib
import shutil
import struct
import subprocess
import sys
import tarfile
import zipfile

import release
from macos.icon import icns

ROOT=release.ROOT
SOURCE=ROOT/"tools/macos"
CACHE=release.CACHE/"mac"
VERSION="1.1.0"
MACS={"arm64":("aarch64","13.0",0x0100000C),"x86_64":("x86_64","11.0",0x01000007)}
MANIFEST=json.loads((SOURCE/"manifest.json").read_bytes())
BASE="AGE Studio/AGE Studio.app/Contents/"
RES=BASE+"Resources/"


def dependencies(arch):
    cpu,_,_=MACS[arch]
    for name,spec in MANIFEST.items():
        if not (name.endswith(f"macos.{arch}.zip") or f"-{cpu}-apple-darwin-" in name
                or name.endswith(("none-any.whl",f"_{arch}.whl"))
                or (arch=="x86_64" and name.endswith("universal2.whl"))):
            continue
        yield release.fetch("mac/"+name,spec["url"],spec["sha256"])


def compile_launcher(arch):
    cpu,minimum,_=MACS[arch]
    target=cpu+"-macos."+minimum+".0"
    zig=shutil.which("zig") or CACHE/"zig/ziglang"/("zig.exe" if os.name=="nt" else "zig")
    binary=CACHE/target
    subprocess.run([zig,"cc","-target",target,"-Oz","-Wall","-Werror",SOURCE/"launch.c","-o",binary],check=True)
    return binary.read_bytes()


def project_files():
    for f in ("project.godot","AGENTS.md","README.md","requirements.txt","games/.gdignore"):
        yield ROOT/f
    for top in ("agent","engine","framework","docs","web/static"):
        for p in sorted((ROOT/top).rglob("*")):
            if p.is_file() and not p.is_symlink() and "__pycache__" not in p.parts and p.suffix not in (".pyc",".tmp") and p.name!=".DS_Store":
                yield p
    yield from release.sample_files()


def put(z,name,data,executable=False):
    if name.startswith("/") or ".." in PurePosixPath(name).parts or "\\" in name or name in z.NameToInfo:
        raise ValueError("invalid zip entry "+name)
    entry=zipfile.ZipInfo(name)
    entry.create_system=3
    entry.external_attr=(0o100755 if executable else 0o100644)<<16
    z.writestr(entry,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=5)


def add_dependency(z,path):
    if path.name.endswith(".tar.gz"):
        with tarfile.open(path,"r:gz") as python:
            for f in python:
                # We always invoke the real versioned binary. No archive symlinks needed.
                if f.isfile() and not f.name.endswith((".pyc",".exe")):
                    put(z,RES+f.name,python.extractfile(f).read(),bool(f.mode & 0o111))
        return
    wheel=path.suffix==".whl"
    prefix=RES+("python/lib/python3.12/site-packages/" if wheel else "")
    with zipfile.ZipFile(path) as src:
        for entry in src.infolist():
            if entry.is_dir():
                continue
            mode=entry.external_attr>>16
            if mode&0o170000==0o120000:
                raise ValueError("unexpected symlink")
            put(z,prefix+entry.filename,src.read(entry),bool(mode & 0o111))


def check_macho(raw,cpu):
    if raw[:4]==bytes.fromhex("cafebabe"):
        count=struct.unpack_from(">I",raw,4)[0]
        slices=[struct.unpack_from(">5I",raw,8+i*20) for i in range(count)]
        _,_,start,size,_=next(v for v in slices if v[0]==cpu)
        raw=raw[start:start+size]
    magic,found=struct.unpack_from("<II",raw)
    if magic!=0xfeedfacf or found!=cpu:
        raise ValueError("wrong Mach-O architecture")
    if cpu==MACS["arm64"][2]:
        offset=32
        for _ in range(struct.unpack_from("<I",raw,16)[0]):
            cmd,length=struct.unpack_from("<II",raw,offset)
            if cmd==29:
                return
            offset+=length
        raise ValueError("arm64 missing LC_CODE_SIGNATURE")


def verify(archive,arch):
    cpu,minimum,kind=MACS[arch]
    with zipfile.ZipFile(archive) as z:
        if z.testzip():
            raise ValueError("zip CRC failed")
        meta=plistlib.loads(z.read(BASE+"Info.plist"))
        godot=plistlib.loads(z.read(RES+"Godot.app/Contents/Info.plist"))
        if meta["LSMinimumSystemVersion"]!=godot["LSMinimumSystemVersion"] or minimum!=meta["LSMinimumSystemVersion"]:
            raise ValueError("OS minimum mismatch")
        for exe in (BASE+"MacOS/"+meta["CFBundleExecutable"],RES+"Godot.app/Contents/MacOS/"+godot["CFBundleExecutable"],RES+"python/bin/python3.12"):
            if not (z.getinfo(exe).external_attr>>16)&0o111:
                raise ValueError("missing execute bit "+exe)
            check_macho(z.read(exe),kind)
        names=z.namelist()
        for ext in ("_quickjs.","rpds.cpython-"):
            files=[f for f in names if f.endswith(".so") and ext in f]
            if len(files)!=1:
                raise ValueError(ext+" missing or duplicate")
            check_macho(z.read(files[0]),kind)
        for filename in names:
            if filename.endswith((".exe",".pyd",".dll",".cmd",".pyc")) or "/dialogs/" in filename or "/agent-drafts/" in filename:
                raise ValueError("unexpected file "+filename)
        for p in project_files():
            if z.read(RES+"kit/"+p.relative_to(ROOT).as_posix())!=p.read_bytes():
                raise ValueError("project mismatch: "+str(p))
        for name in ("launch.py","python/lib/python3.12/site-packages/jsonschema/__init__.py","AGE.icns"):
            z.getinfo(RES+name)


def build(arch,icon,kit,revision):
    _,minimum,_=MACS[arch]
    app=release.OUT/f"AGE-Studio-{VERSION}-macOS-{arch}.zip"
    temp=app.with_suffix(".tmp")
    plist=dict(CFBundleIdentifier="studio.agegame.desktop",CFBundleName="AGE Studio",
               CFBundleDisplayName="AGE Studio",CFBundlePackageType="APPL",
               CFBundleVersion=VERSION,CFBundleShortVersionString=VERSION,
               CFBundleExecutable="AGEStudio",CFBundleIconFile="AGE.icns",
               LSMinimumSystemVersion=minimum,NSHighResolutionCapable=True,
               CFBundleDevelopmentRegion="zh_CN",CFBundleInfoDictionaryVersion="6.0")
    with zipfile.ZipFile(temp,"w") as z:
        put(z,BASE+"Info.plist",plistlib.dumps(plist))
        put(z,BASE+"MacOS/AGEStudio",compile_launcher(arch),True)
        put(z,RES+"AGE.icns",icon)
        put(z,RES+"launch.py",(SOURCE/"launch.py").read_bytes())
        put(z,RES+"kit.json",json.dumps(dict(arch=arch,version=VERSION,revision=revision,samples=release.SAMPLES)).encode())
        for rel,data in kit.items():
            put(z,RES+"kit/"+rel,data)
        for name,p in release.godot_licenses():
            put(z,RES+"licenses/godot/"+name,p.read_bytes())
        for path in dependencies(arch):
            add_dependency(z,path)
        for name,flag in (("Verify","--verify"),("Arcade","--arcade"),("Web","--web")):
            script='''#!/bin/sh
set -eu
cd "$(dirname "$0")"
app="AGE Studio.app"
if [ ! -d "$app" ]; then app="/Applications/AGE Studio.app"; fi
exec "$app/Contents/MacOS/AGEStudio" '''+flag+"\n"
            put(z,"AGE Studio/"+name+".command",script.encode(),True)
        put(z,"AGE Studio/使用说明.txt",(ROOT/"docs/macos.md").read_bytes())
    verify(temp,arch)
    temp.replace(app)
    app.with_suffix(".sha256").write_text(release.digest(app)+"  "+app.name+"\n","ascii")
    print("PASS",arch,app,app.stat().st_size,flush=True)


if __name__=="__main__":
    release.age.check_boundaries()
    CACHE.mkdir(parents=True,exist_ok=True)
    release.OUT.mkdir(exist_ok=True)
    (release.OUT/".gdignore").touch()
    icon=icns()
    kit={p.relative_to(ROOT).as_posix():p.read_bytes() for p in project_files()}
    revision=VERSION+"-"+hashlib.sha256(b"".join(k.encode()+b"\0"+v for k,v in kit.items())).hexdigest()[:12]
    for arch in sys.argv[1:] or MACS:
        build(arch,icon,kit,revision)
