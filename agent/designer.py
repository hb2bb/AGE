"""Convert a conversation into constrained design data, a playable package and a winning input trace."""
import random
import re
import uuid
from copy import deepcopy

if __package__:
    from . import age
else:
    import age

TITLES = {"sling":"星锤裂晶","duel":"月下拔刀","boxing":"节拍重拳","garden":"星光花园","flight":"星际穿梭","arena":"最后防线"}
TYPES = {"sling":"sling","duel":"rhythm-boxing","boxing":"rhythm-boxing","garden":"grid","flight":"lane-flight","arena":"arena"}
DETAILS = {
    "sling":("拖动发射能量球，打碎底座让晶塔坠落","向下拖动松手发射，或 A/D 调角度，W/S 调力度，空格发射"),
    "duel":("观察刀势，迎着金色星号拔刀","A / D 左右闪，S 下蹲，J / K 拔刀"),
    "boxing":("看抬手躲拳，在空档按拍出拳","A / D 闪避，S 下蹲，J / K 出拳"),
    "garden":("绕开追兵，收集星星","方向键移动，空格释放技能"),
    "flight":("在三条航道间穿行，拾取光球","A / D 左右换道"),
    "arena":("走位躲避追兵，自动瞄准射击","方向键移动，K 消耗能量开启护盾"),
}
COLORS = {"moon":["#88DEFC","#FD667A","#FFE1A1"],"forest":["#79F4B2","#FF6F8C","#FFE375"],
          "sunset":["#FFA667","#FC5071","#FFF2B8"],"neon":["#41F4D6","#FF4871","#FFE062"]}
WORDS = {
    "genre":{"sling":"弹弓|弹射|抛射|抛物线|晶塔|物理破坏|投石|愤怒的小鸟|slingshot","duel":"武士|拔刀|剑客|刀客|剑术|居合|武侠|武者|对刀|剑道|决斗|samurai|duel",
             "boxing":"拳击|打拳|拳手|拳赛|拳王|音游|节奏游戏|boxing",
             "flight":"飞船|飞行|三轨|航道|换道|跑酷|飞机|战机|flight",
             "arena":"射击|生存|弹幕|丧尸|僵尸|割草|幸存|守卫|arena",
             "garden":"冲刺|突进|收集|拾取|花园|格子|迷宫|狐狸|小兔|兔子|躲猫猫|捡星|garden"},
    "difficulty":{"easy":"简单|慢一|放慢|容易|轻松|宽松|降低难度|新手|太快|太难|easy",
                  "hard":"困难|更难|难一|加快|快一|加大难度|提高难度|太慢|刺激|紧张|hard","normal":"普通|正常|适中|中等"},
    "theme":{"moon":"夜|月|蓝色|冷色","forest":"草地|森林|绿色|清新","sunset":"落日|黄昏|夕阳|暖色|橙色","neon":"霓虹|赛博"},
    "skill":{"dash":"冲刺|突进","shield":"护盾|防护罩","pulse":"脉冲|震波"},
    "weapon":{"fan":"扇形|散射|散弹","rail":"穿甲|重炮|大炮|重弹","single":"单发|速射"},
    "hero":{"fox":"狐狸|小狐","rabbit":"兔","ship":"飞船"},
}
EVENTS = {"dash":"冲刺","break":"击碎晶石","counter":"反击","uppercut":"上勾拳","evade":"闪避","collect":"收集","kill":"击杀","cast":"开启护盾"}
PAT = r"反击|拔刀|上勾拳|上钩拳|连招|组合技|左右左|闪避|躲避|闪身"
NUM = r"[0-9]+|[一二三四五六七八九十两]"
GUIDE = "想玩哪一类？可以试试弹射破坏、武士拔刀、节奏拳击、三轨飞行、花园收集或生存射击。"
SCHEMA = age.source.DESIGN["properties"]["plan"]
DEFAULT = dict(difficulty="normal",theme="neon",target=3,skill="pulse",weapon="fan",hero="fox",focus="counter")


def number(s):
    n = int(s) if s.isdecimal() else "零一二三四五六七八九十".index(s.replace("两","二"))
    age.check(1<=n<=8,"每个目标支持 1 到 8 次，请换个数量。")
    return n


def local(text,old):
    delta = {}
    title = re.search(r"《([^》]+)》|(?:改名|命名|名字|取名|叫做|就叫|名叫)(?:为|是|叫|成)?\s*[“「:：]?([^”」。，,！\n]+)",text)
    if title:
        delta["title"] = (title[1] or title[2]).strip(" 《》")
        text = text.replace(title[0],"")
    for field,choices in WORDS.items():
        for value,pattern in choices.items():
            if re.search(pattern,text,re.I):
                if field=="genre" and old and not re.search("换成|改成|改为|换个玩法",text):
                    break
                delta[field] = value
                break
    genre = delta.get("genre",old.get("genre"))
    match = re.search(r"("+NUM+r")\s*(?:次|颗|块|个|只|连击|枚|名|粒|架|波|记|组|套)|(?:目标|收集|击杀|反击|改成|改为)\s*(?:为|是)?\s*("+NUM+r")(?!点)",text)
    if match:
        delta["target"] = number(match[1] or match[2])
    if genre=="garden" and delta.get("skill",old.get("skill"))=="dash":
        stars=re.search(r"(?:收集|拾取|捡到)?("+NUM+r")(?:颗|枚|个)(?:小)?星",text)
        if stars:
            delta["target"]=number(stars[1])
    if genre in ("duel","boxing") and not (old and re.search("闪避窗口|闪避时间|闪避判定",text)):
        stages = []
        for clause in re.split(r"[，,。；]|然后|接着|再|最后(?!一刻)",text):
            event = re.search(PAT,clause)
            if not event:
                continue
            key = ("counter" if event[0] in ("反击","拔刀") else
                   "evade" if event[0] in ("躲避","闪避","闪身") else "uppercut")
            count = re.search("("+NUM+")(?:次|下|个|记|组|套)",clause)
            stages.append({"event":key,"count":number(count[1]) if count else 1})
        if len(stages)>1 and (match or re.search("先|再|然后|最后(?!一刻)",text)):
            delta["stages"] = stages
        elif stages:
            stages = stages[-1:]
            delta["focus"] = {"uppercut":"combo"}.get(stages[0]["event"],stages[0]["event"])
            if re.search("记|组|套",text) and not match:
                delta["target"] = stages[0]["count"]
    if re.search("随机|重新生成|换张地图|换个地图|换一张",text):
        delta["seed"] = random.randrange(2**31)
    return delta


def rhythm(g,r,p,rng,d):
    if p["genre"]=="duel":
        g["scene"]="moon-duel"
    primary = "uppercut" if p["focus"]=="combo" else p["focus"]
    tasks = p.get("stages",[dict(event=primary,count=p["target"])])
    g["objectives"] = tasks
    pattern = ".."
    for task in tasks:
        for _ in range(task["count"]):
            note = rng.choice("LRD")
            pattern += {"evade":note+".","uppercut":"+++..","counter":"*"+note+".."}[task["event"]]
            if len(tasks)==1 and task["event"]!="evade":
                pattern += rng.choice("LRD")+"."
    age.check(len(pattern)<=128,"阶段太长，请减少动作次数。")
    # Leave a second chance for a missed beat.
    length = len(pattern)
    if length<=64:
        pattern *= 2
    g["rhythm"].update(pattern=pattern,loops=1,attack=[220,170,125][d],dodge=[245,220,160][d])
    g["combat"].update(rival=1000,enemyDamage=[8,14,24][d])
    r.update(inputs=[],until=len(pattern)*500)
    for i,ch in enumerate(pattern[:length]):
        if ch=="." or pattern[i-1]=="*":
            continue
        action = {"L":"left","R":"right","D":"down","*":"L","+":"R" if pattern[i-1]=="+" and pattern[i-2]!="+" else "L"}[ch]
        r["inputs"].append([i*500,action])


def flight(g,r,p,rng,d):
    period = [1150,820,560][d]
    lane = 1
    rows = []
    r["inputs"] = []
    for i in range(max(5,p["target"]+2)):
        next_lane = rng.choice([0,2]) if lane==1 else 1
        row = ["X"]*3
        if d<2:
            row[lane] = "."
        row[next_lane] = "o"
        rows.append("".join(row))
        r["inputs"].append([1500+i*period-300,"left" if next_lane<lane else "right"])
        lane = next_lane
    g["track"].update(rows=rows,interval=period,shields=4-d)
    r["until"] = 1500+(len(rows)-1)*period


def dash_code():
    return (age.ROOT/"framework/dash.gd.txt").read_text("utf-8-sig")


def dash_level(g,r,p,rng,d):
    # Walk two cells to charge, dash across one hazard. Mirror the route by seed.
    mirrored=rng.choice([True,False])
    across="left" if mirrored else "right"
    route=["up","up","skill",across,across,"skill","up","up","skill","right" if mirrored else "left"]
    stars=[(1,4),(2,4),(3,4),(5,4),(5,3),(5,2),(5,0),(4,0)]
    board=[list(row) for row in [".......",".##.#m.","...#...","#.#.#..","....m..",".m.###.","...#...",".....#.",".@....."]]
    for x,y in stars[:p["target"]]:
        board[y][x]="s"
    g.update(board=["".join(row[::-1] if mirrored else row) for row in board],health=3-d,tick=380)
    g["objects"].pop("h")
    g["objects"]["m"].update(motion="still",value=3)
    g.pop("spawners")
    g["modules"]=[m for m in g["modules"] if m not in ("spawn","patrol")]
    g["skill"]=dict(type="system",cooldown=1)
    if "script" not in g:
        g["script"]=dash_code()
    g["goal"].update(target=p["target"],duration=[45000,28000,16000][d])
    g["objectives"].insert(0,dict(event="dash",count=1))
    inputs=route[:p["target"]+2]
    r.update(inputs=[[i*400,a] for i,a in enumerate(inputs,1)],until=400*len(inputs))
    if p["hero"]!="rabbit":
        g["skin"]="fox" if p["hero"]=="fox" else "comet"


def garden(g,r,p,rng,d):
    if p["skill"]=="dash":
        return dash_level(g,r,p,rng,d)
    grid = [list(".......") for _ in range(9)]
    x = 3
    grid[8][x]="@"
    route = []
    free = set()
    for y in range(7,-1,-1):
        route.append("up")
        free.add((x,y))
        dx = rng.choice([s for s in (-1,1) if 0<x+s<6])
        route.append("left" if dx<0 else "right")
        x += dx
        grid[y][x]="s"
        free.add((x,y))
    grid[0][0],grid[4][6]="m","h"
    cells = [(x,y) for x in range(1,6) for y in range(8) if (x,y) not in free]
    for x,y in rng.sample(cells,8):
        grid[y][x]="#"
    g.update(board=["".join(row) for row in grid],tick=[1250,850,550][d],health=5-d)
    g["goal"]["target"]=p["target"]
    g["skill"]["type"]=p["skill"]
    if p["hero"]!="rabbit":
        g["skin"]="fox" if p["hero"]=="fox" else "comet"
    r.update(inputs=[[(i+1)*225,a] for i,a in enumerate(route[:p["target"]*2])],until=p["target"]*450)


def sling(g,r,p,rng,d):
    count=p["target"]
    towers=min(count,3)
    g["stacks"]=[(count+i)//towers for i in range(towers)]
    rng.shuffle(g["stacks"])
    g["offsets"]=[rng.randint(-15,15) for _ in range(towers)]
    g["ammo"]=towers+[4,2,0][d]
    g["duration"]=[32000,24000,16000][d]
    g["objectives"]=[dict(event="break",count=count)]
    angles=[[0],[-9,9],[-18,0,18]][towers-1]
    r.update(inputs=[[500+i*1900,f"fire:{angle}:4"] for i,angle in enumerate(angles)],
             until=500+towers*1900)


def generate(name,p,script=None):
    genre=p["genre"]
    path=age.ROOT/"framework"/age.TEMPLATES[TYPES[genre]]
    g,r = (age.read(path/(k+".json")) for k in ("game","replay"))
    d = ["easy","normal","hard"].index(p["difficulty"])
    rng = random.Random(p["seed"])
    g.update(id=name,title=p["title"],palette=COLORS[p["theme"]])
    if script is not None:
        g["script"]=script
    g["objectives"]=[dict(event="kill" if genre=="arena" else "collect",count=p["target"])]
    if genre=="arena":
        g["objectives"].append(dict(event="cast",count=1))
        g["enemy"].update(interval=[550,395,290][d],speed=[60,85,110][d])
        g["player"]["hp"]=[9,6,4][d]
        g["weapon"].update({"fan":dict(pellets=3,spread=17),"rail":dict(damage=4,interval=430,speed=690),
                            "single":dict(interval=160)}[p["weapon"]])
        r["expect"]={"result":"WIN","objective":len(g["objectives"])}
        age.generate_arena(dict(game=g,replay=r),p["seed"])
    else:
        {"sling":sling,"boxing":rhythm,"duel":rhythm,"garden":garden,"flight":flight}[genre](g,r,p,rng,d)
    r["expect"]={"result":"WIN","objective":len(g["objectives"])}
    if genre=="garden" and p["skill"]=="dash" and g["script"]==dash_code():
        r["expect"].update(agent_state={"state_charge":(p["target"]-1)%3},hp=g["health"],score=p["target"])
    if genre=="sling":
        r["expect"].update(broken=p["target"],shots=len(g["stacks"]))
    return age.validate(dict(game=g,replay=r))


def verify(pkg):
    age.validate(pkg)
    report=age.regression(pkg)
    age.check(all(report.get(k)==v for k,v in pkg["replay"]["expect"].items()),
              "自动试玩未达预期。请降低难度或更换地图。")
    return report


def draft_path(token):
    age.check(isinstance(token,str) and re.fullmatch("[a-f0-9]{32}",token),"草稿编号无效")
    return age.OUT/"drafts"/(token+".json")


def propose(req,ask=None):
    text=req["message"].strip()
    age.check(0<len(text)<=1200,"创意请用 1 至 1200 字描述。")
    prev=age.read(draft_path(req["draft"])) if req.get("draft") else {}
    old=prev.get("design",{}).get("plan",{})
    base=prev.get("base",req.get("base"))
    token=uuid.uuid4().hex
    name=prev.get("name",req.get("id","game-"+token[:10]))
    age.check(not age.directory(name).exists(),"这个项目编号已存在。")
    reply=""
    previous_script=prev.get("pkg",{}).get("game",{}).get("script")
    if ask:
        hooks={k:age.gameplay.contract(t) for k,t in TYPES.items()}
        reply,delta=ask(dict(plan=old,fields=SCHEMA["properties"],base=base,user=text,
                             hooks=hooks,systems={k:age.gameplay.systems.contract(t) for k,t in TYPES.items()},
                             dash_example=dash_code(),script=previous_script,
                             history=req.get("history",[])[-6:]),design=True)
        if not delta:
            return {"reply":reply}
    else:
        delta=local(text,old)
    original=prev.get("original")
    if base:
        if not original:
            age.directory(base)
            original=age.load(base)
        if delta.keys()-{"title","theme"}:
            return {"reply":"复用模式保留原关卡和规则。可以说“换成夕阳配色”或“改名为《新旅程》”。"}
        src=original["game"]
        genre="duel" if src["scene"]=="moon-duel" else next(k for k,v in TYPES.items() if v==src["template"] and k!="duel")
        delta["genre"]=genre
        if not old:
            delta.setdefault("title",src["title"][:20]+" 新篇")
    genre=delta.get("genre",old.get("genre"))
    if not genre:
        return {"reply":GUIDE}
    if not isinstance(genre,str) or genre not in TITLES:
        raise ValueError(GUIDE)
    if old and not delta:
        return {"reply":"可以说“改简单些”“换成夕阳配色”“改名为《新旅程》”或调整目标次数。"}
    script=previous_script if genre==old.get("genre") else None
    if old.get("skill")=="dash" and delta.get("skill","dash")!="dash" and script==dash_code():
        script=None
    if "script" in delta:
        script=delta.pop("script")
        age.gameplay.compile_program(TYPES[genre],script)
    extra={"garden":{"skill","hero"},"arena":{"weapon"},"duel":{"focus","stages"},"boxing":{"focus","stages"}}
    unsupported=delta.keys()-{"genre","title","seed","target","difficulty","theme"}-extra.get(genre,set())
    if ask or old:
        age.check(not unsupported,"当前玩法不支持这些设置 "+", ".join(sorted(unsupported)))
    for k in unsupported:
        delta.pop(k)
    p=dict(DEFAULT,seed=req.get("seed",random.randrange(2**31)))
    if old.get("genre")==genre:
        p.update(old)
    else:
        p.update(title=TITLES[genre],theme={"duel":"moon","garden":"forest","flight":"sunset"}.get(genre,"neon"),
                 focus="combo" if genre=="boxing" else "counter",target={"arena":8,"sling":6}.get(genre,3))
    if "stages" not in delta and "stages" in p and "target" in delta and "focus" not in delta:
        return {"reply":"目前有多个阶段，请说明各阶段次数。例如“先闪避三次，再反击两次”。"}
    if "stages" not in delta and ("focus" in delta or "target" in delta):
        p.pop("stages",None)
    p.update(delta)
    loop,controls=DETAILS[genre]
    if genre=="garden" and p["skill"]=="dash":
        loop,controls="沿路蓄能，冲过危险格收集星星","方向键移动，J 沿上次移动方向冲刺"
    design=dict(version=1,plan=p,idea=prev.get("design",{}).get("idea",text),loop=loop,controls=controls,
                challenge="通关",art="配色",acceptance=["自动回放通过"])
    age.source.check_design(design)
    if base:
        pkg=deepcopy(original)
        design["base"]=base
        pkg["game"].update(id=name,title=p["title"])
        pkg["game"]["palette"]=COLORS[p["theme"]] if "theme" in delta else prev.get("pkg",original)["game"]["palette"]
    else:
        pkg=generate(name,p,script)
    result=verify(pkg)
    game=pkg["game"]
    design["challenge"]=" → ".join(EVENTS.get(t["event"],t["event"])+" × "+str(t["count"]) for t in game.get("objectives",[])) or "保留原关卡目标"
    if genre=="duel":
        design["challenge"]=design["challenge"].replace("上勾拳","三连斩")
    design["art"]=game["scene"]+" · "+" ".join(game["palette"])
    design["acceptance"]=[f"{k} = {v}" for k,v in pkg["replay"]["expect"].items()]
    age.source.check_design(design)
    path=draft_path(token)
    path.parent.mkdir(parents=True,exist_ok=True)
    age.write(path,dict(name=name,base=base,original=original,pkg=pkg,design=design))
    level={"easy":"简单","normal":"普通","hard":"困难"}[p["difficulty"]]
    if not base and genre=="garden":
        loop += "，技能为"+{"shield":"护盾","pulse":"脉冲","dash":"冲刺"}[p["skill"]]
    if not base and genre=="arena":
        loop += "，使用"+{"fan":"散射","rail":"重炮","single":"速射"}[p["weapon"]]
    status="原关卡" if base else level+" · "+{"moon":"月夜","forest":"森林","sunset":"夕阳","neon":"霓虹"}[p["theme"]]
    check="自动试玩通关" if result["result"] in ("WIN","CLEAR") else "原回放片段验证通过"
    lines=[reply,f"《{p['title']}》  {status}",loop+"。"+controls,"目标  "+design["challenge"],check+"。左侧可以试玩，也可以继续告诉我想改什么。"]
    if "script" in game:
        hooks,plan=age.gameplay.compile_bundle(game["template"],game["script"])
        names=list(hooks)+[s["name"] for s in age.gameplay.systems.manifest(plan)]
        lines.insert(-1,"已检查 "+" / ".join(names))
        if ask and script is not None and script!=previous_script:
            lines.append(game["script"])
    return dict(draft=token,reply="\n".join(filter(None,lines)),pkg=pkg,design=design)


def publish(token):
    path=draft_path(token)
    state=age.read(path)
    pkg=state["pkg"]
    name=pkg["game"]["id"]
    verify(pkg)
    age.source.write_new(age.directory(name),pkg["game"],pkg["replay"],state["design"],age.write)
    return dict(ok=True,pkg=pkg,design=state["design"],reply="已保存到 games/"+name+"，可在左侧项目列表中重新打开。")
