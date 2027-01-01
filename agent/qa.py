"""Reproducible local playtests for arbitrary Agent games, run in a separate worker."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path


def inspect_frame(commands, issues):
    if len(commands)==1 and commands[0][0]=="rect":
        issues.add("采样画面仅有一个矩形，请检查是否缺少内容")
    boxes=[]
    for item in commands:
        if item[0]!="text":
            continue
        _,label,x,y,size,color=item
        width=sum(.54 if ord(c)<128 else 1 for c in label)*size
        if not label.strip() or color.endswith("00") and len(color)==9:
            continue
        if size<12:
            issues.add("文字小于 12 px，检查手机可读性")
        if x-width/2 < -6 or x+width/2>546 or y>965 or y-size < -6:
            issues.add("文字可能超出画布「"+label[:16]+"」")
        for ox,oy,ow,os,old in boxes[-32:]:
            if old!=label and abs(y-oy)<min(size,os)*.6 and abs(x-ox)<(width+ow)*.43:
                issues.add("文字可能重叠「"+label[:10]+" / "+old[:10]+"」")
        boxes.append((x,y,width,size,label))


def play(worker,pkg,profile,issues):
    game=pkg["game"]
    sim=worker.Game(game)
    reply=sim.request(dict(boot=True,config=game["config"]))
    replay=pkg["replay"]
    inputs=replay["inputs"]
    horizon=min(180000,max(60000,replay["until"]+15000))
    bot=None
    if profile=="主动试玩":
        inputs=[]
        adapter="""function __bot(raw){
          const {state,ms,config}=JSON.parse(raw);
          return JSON.stringify(play(state,ms,config));
        }"""
        bot=worker.vm(pkg["pilot"],adapter,"__bot",.025)
    if profile=="放置":
        inputs=[]
    elif profile=="慢 20%":
        inputs=[(round(ms*1.2),action) for ms,action in inputs]
    elif profile=="快 15%":
        inputs=[(round(ms*.85),action) for ms,action in inputs]
    cursor=events=sounds=peak=frames=entities=0
    started=time.monotonic()
    delta=250 if bot else 500
    for ms in range(0,horizon+delta,delta):
        ms=min(ms,horizon)
        while cursor<len(inputs) and inputs[cursor][0]<=ms and not reply["state"].get("result"):
            at,action=inputs[cursor]
            reply=sim.request(dict(ms=at,action=action))
            events+=len(reply["events"])
            sounds+=sum(e["kind"] in game["media"]["sounds"] for e in reply["events"])
            cursor+=1
        if not reply["state"].get("result"):
            reply=sim.request(dict(ms=ms))
            events+=len(reply["events"])
            sounds+=sum(e["kind"] in game["media"]["sounds"] for e in reply["events"])
        if bot and not reply["state"].get("result"):
            action=bot(dict(state=reply["state"],ms=ms,config=game["config"]))
            if action!="":
                worker.require(isinstance(action,str),"play must return an action or empty string")
                m=re.fullmatch(r"(press|release|drag):(\d{1,3}):(\d{1,3})",action)
                worker.require((m and int(m[2])<540 and int(m[3])<960) or
                               re.fullmatch(r"(down|up):[a-z0-9_ +.-]{1,28}",action),"invalid play action")
                reply=sim.request(dict(ms=ms,action=action))
                events+=len(reply["events"])
                sounds+=sum(e["kind"] in game["media"]["sounds"] for e in reply["events"])
                cursor+=1
        state=reply["state"]
        if isinstance(state.get("entities"),list):
            entities=max(entities,len(state["entities"]))
        if ms%2000==0 or state.get("result") or ms==horizon:
            commands=sim.request(dict(draw=True))["commands"]
            inspect_frame(commands,issues)
            peak=max(peak,len(commands))
            frames+=1
        if state.get("result"):
            break
    stats={key:state[key] for key in ("score","hp","life","kills","wave","level","lives","placed")
           if type(state.get(key)) in (int,float)}
    return dict(profile=profile,ms=reply["time"],result=state.get("result","")[:50] or "进行中",
                inputs=cursor,events=events,sounds=sounds,peak_draw=peak,frames=frames,
                entities=entities,stats=stats,worker_ms=int(1000*(time.monotonic()-started)))


def evaluate(worker,pkg):
    issues=set()
    if pkg.get("pilot_only"):
        return dict(runs=[play(worker,pkg,"主动试玩",issues)],issues=sorted(issues)[:5])
    runs=[play(worker,pkg,k,issues) for k in ("回放","慢 20%","快 15%","放置")]
    if pkg.get("pilot"):
        runs.append(play(worker,pkg,"主动试玩",issues))
    main=runs[0]
    if main["ms"]-pkg["replay"]["inputs"][-1][0]>15000:
        issues.add("最后一次操作后仍模拟了超过 15 秒，请补充中后期操作或主动试玩脚本")
    if main["ms"]<5000:
        issues.add("标准操作 5 秒内结束，检查是否符合预期")
    if main["result"]!=runs[1]["result"]:
        issues.add("慢速操作改变了结局，检查输入容错与提示时机")
    if main["result"]==runs[3]["result"] and main["stats"]==runs[3]["stats"]:
        issues.add("放置和标准操作的结局及常用指标一致，建议补充测试操作")
    if max(x["peak_draw"] for x in runs)>2000:
        issues.add("绘制指令超过上限的 80%，建议剔除画布外特效")
    if pkg["game"]["media"]["sounds"] and not main["sounds"]:
        issues.add("回放没有触发已制作的音效")
    return dict(runs=runs,issues=sorted(issues)[:8])


def run(age,pkg,pilot_only=False):
    age.validate(pkg)
    age.check(pkg["game"]["template"]=="agent","请选择 Agent 项目")
    runtime=dict(pkg,game=age.gameplay.runtime(pkg["game"]))
    runtime["pilot"]="\n;\n".join(code for group,key,code in age.content.scripts(pkg["game"]) if group=="test")
    runtime["pilot_only"]=pilot_only
    proc=subprocess.run([sys.executable,"-I","-u",str(Path(__file__).resolve())],
                        input=json.dumps(runtime,ensure_ascii=False).encode(),capture_output=True,
                        timeout=40,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    age.check(not proc.returncode,"试玩中断 "+proc.stderr.decode("utf-8","replace")[-350:])
    report=json.loads(proc.stdout)
    lines=["本地试玩   ·   %d 组模拟"%len(report["runs"])]
    for item in report["runs"]:
        stats="  ".join(f"{k} {v:g}" for k,v in list(item["stats"].items())[:3])
        lines.append(f'{item["profile"]}   {item["ms"]/1000:.1f} 秒   {item["result"]}   {stats}')
    lines.append("采样 %d 帧，单帧最多 %d 条绘制指令。" % (
        sum(i["frames"] for i in report["runs"]),max(i["peak_draw"] for i in report["runs"])))
    lines.extend("· "+issue for issue in report["issues"][:5])
    lines.append("基于回放变速及文字范围估算，仍需人工试玩。可发送要求让 AI 据此调整。")
    return dict(report=report,reply="\n".join(lines))


if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import js_worker
    sys.stdout.buffer.write(js_worker.dump(evaluate(js_worker,json.load(sys.stdin.buffer))).encode())
