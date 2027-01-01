"""Private editor records. Never included in games or release bundles."""
from datetime import datetime
from pathlib import Path
import re
import time
import uuid


def home(age):
    root = age.GAMES.parent if age.OUT == age.ROOT/"build" else age.OUT
    return root/".age-studio"


def put(age, path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    home(age).mkdir(parents=True,exist_ok=True)
    (home(age)/".gdignore").touch()
    tmp=path.with_suffix("."+uuid.uuid4().hex+".tmp")
    try:
        age.write(tmp,obj)
        age.read(tmp)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def record(age, group, token):
    age.check(isinstance(token,str) and re.fullmatch("[0-9a-f]{32}",token),"invalid draft")
    target=home(age)/group/(token+".json")
    old=age.OUT/"agent-drafts"/target.name
    if group=="drafts" and not target.exists() and old.exists():
        return old
    return target


def memory(age, name):
    age.directory(name)
    path=home(age)/"memory"/(name+".json")
    return age.read(path) if path.exists() else {}


def remember(old, req, reply, role="AGE 助手"):
    message=req.get("message","")[:1200]
    history=req.get("history") or old.get("history",[])
    history=history+[dict(role="我",text=message),dict(role=role,text=reply[:1400])]
    return dict(brief=req.get("brief") or old.get("brief",{}),history=history[-8:],
                decisions=(old.get("decisions",[])+[message[:480]])[-20:])


def snapshot(age, name, pkg):
    age.directory(name)
    put(age,home(age)/"versions"/name/(str(time.time_ns())+".json"),
        dict(pkg=pkg,memory=memory(age,name)))


def shelf(age):
    root=home(age)
    items=[]
    skipped=0
    for kind, folder in [("draft",root/"drafts"),("draft",age.OUT/"agent-drafts"),
                         ("concept",root/"concepts"),("version",root/"versions")]:
        for path in folder.glob("*/*.json" if kind=="version" else "*.json"):
            try:
                data=age.read(path)
                g=data["brief"] if kind=="concept" else data["pkg"]["game"]
                title=g.get("title") or g.get("idea") or "未命名创意"
                modified=path.stat().st_mtime
                items.append(dict(kind=kind,token=path.stem,game=g.get("id",""),title=title[:40],
                                  stamp=datetime.fromtimestamp(modified).strftime("%Y.%m.%d   %H:%M"),
                                  order=modified,detail=(g.get("controls") or g.get("play",""))[:100]))
            except (ValueError,KeyError,TypeError,AttributeError,OSError):
                skipped+=1
    return dict(items=sorted(items,key=lambda i:-i["order"]),skipped=skipped)


def dispatch(age,req):
    op=req["op"]
    if op=="shelf":
        return shelf(age)
    if op=="memory":
        mem=memory(age,req["game"])
        brief=mem.get("brief",{})
        text="\n".join(brief.values())+"\n"+"\n".join("· "+x for x in mem.get("decisions",[]) if x)
        return dict(reply=text.strip() or "还没有项目记忆。保存 Agent 的修改后，创意方案和最近的需求会记录在本机。")
    if op=="resume":
        token=req["token"]
        if req["kind"]=="concept":
            return dict(concept=token,**age.read(record(age,"concepts",token)))
        if req["kind"]=="draft":
            path=record(age,"drafts",token)
            data=age.read(path)
            pkg=age.validate(data["pkg"])
            name=pkg["game"]["id"]
            exists=age.directory(name).exists()
            if (data["base"] and exists and age.content.digest(age.load(name))==data["base"]) or (not exists and not data["base"]):
                age.content.test_project(age,pkg)
                return dict(draft=token,edit=bool(data["base"]),pkg=pkg,memory=data.get("memory",{}),
                            reply="已恢复草稿，保存前不会改动项目。")
            note="原项目已变化，已恢复为独立副本。"
            base=""
        else:
            name=req["game"]
            age.directory(name)
            age.check(req["kind"]=="version" and re.fullmatch("[0-9]{15,22}",token),"invalid version")
            data=age.read(home(age)/"versions"/name/(token+".json"))
            pkg=data["pkg"]
            age.check(pkg["game"]["id"]==name,"版本与项目不匹配")
            base=age.content.digest(age.load(name)) if age.directory(name).exists() else ""
            note="已载入历史版本，点击保存游戏后生效。"
    elif op=="import":
        path=Path(req["path"])
        age.check(path.suffix==".age" and path.is_absolute(),"请选择 .age 文件")
        pkg=age.load(str(path))
        data={}
        base=""
        note="已导入独立副本。可以试玩、修改或保存。"
    else:
        raise ValueError("未知操作")
    token=uuid.uuid4().hex
    if not base:
        pkg["game"]["id"]="game-"+token[:10]
    age.check(pkg["game"]["template"]=="agent","当前仅支持导入 Agent 创作项目。")
    age.content.test_project(age,pkg)
    mem=data.get("memory",{})
    put(age,record(age,"drafts",token),dict(pkg=pkg,base=base,memory=mem))
    return dict(draft=token,pkg=pkg,edit=bool(base),reply=note,memory=mem)
