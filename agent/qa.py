"""Reproducible local playtests for arbitrary Agent games, run in a separate worker."""
import json
import subprocess
import sys
import time
from pathlib import Path

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
if __package__:
    from . import content
else:
    import content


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
    started=time.monotonic()
    game=pkg["game"]
    sim=worker.Simulation(game)
    visual=worker.Game(game) if pkg["visual"] else None
    events=sounds=entities=checks=0
    kinds={}

    def advance(**query):
        nonlocal events,sounds,entities,checks
        reply=sim.request(query)
        if visual:
            other=visual.request(query)
            worker.require(worker.dump(reply)==worker.dump(other),
                           f"{profile} {reply['time']} ms 有无画面时的状态、时间或事件不一致")
            checks+=1
        rows=reply["state"].get("entities")
        if isinstance(rows,list):
            entities=max(entities,len(rows))
        for event in reply["events"]:
            events+=1
            kind=event["kind"]
            if kind in kinds or len(kinds)<16:
                kinds[kind]=kinds.get(kind,0)+1
            if visual and kind in game["media"]["sounds"]:
                sounds+=1
        return reply

    reply=advance(boot=True,config=game["config"])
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
    cursor=peak=frames=0
    delta=250 if bot else 500
    times=set(range(0,horizon,delta))|{horizon}
    if profile=="回放":
        times.add(replay["until"])
    mismatches=[]
    for ms in sorted(times):
        while cursor<len(inputs) and inputs[cursor][0]<=ms and not reply["state"].get("result"):
            at,action=inputs[cursor]
            reply=advance(ms=at,action=action)
            cursor+=1
        if not reply["state"].get("result"):
            reply=advance(ms=ms)
        if bot and not reply["state"].get("result"):
            action=bot(dict(state=reply["state"],ms=ms,config=game["config"]))
            if action!="":
                worker.require(content.valid_action(action),"invalid play action")
                reply=advance(ms=ms,action=action)
                cursor+=1
        state=reply["state"]
        # Continue the stress run past the replay checkpoint without rechecking at a later ending.
        if profile=="回放" and (ms==replay["until"] or (ms<replay["until"] and state.get("result"))):
            snapshot=dict(state,ms=reply["time"],result=state.get("result",""))
            for key,value in replay["expect"].items():
                if snapshot.get(key)!=value:
                    mismatches.append(f"{key[:48]} 预期 {str(value)[:60]}，实际 {str(snapshot.get(key))[:60]}")
                    if len(mismatches)==4:
                        break
        if visual and (ms%2000==0 or state.get("result") or ms==horizon):
            commands=visual.request(dict(draw=True))["commands"]
            inspect_frame(commands,issues)
            peak=max(peak,len(commands))
            frames+=1
        if state.get("result"):
            break
    stats={key:state[key] for key in ("score","hp","life","kills","wave","level","lives","placed")
           if type(state.get(key)) in (int,float)}
    return dict(profile=profile,ms=reply["time"],result=state.get("result","")[:50] or "进行中",
                inputs=cursor,events=events,event_counts=kinds,mismatches=mismatches,sounds=sounds if visual else None,
                peak_draw=peak,frames=frames,checks=checks,entities=entities,stats=stats,
                worker_ms=int(1000*(time.monotonic()-started)))


def evaluate(worker,pkg):
    issues=set()
    if pkg.get("pilot_only"):
        return dict(runs=[play(worker,pkg,"主动试玩",issues)],issues=sorted(issues)[:5])
    runs=[play(worker,pkg,k,issues) for k in ("回放","慢 20%","快 15%","放置")]
    if pkg.get("pilot"):
        runs.append(play(worker,pkg,"主动试玩",issues))
    main=runs[0]
    mismatches=main["mismatches"]
    issues.update(mismatches)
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
    if pkg["visual"] and pkg["game"]["media"]["sounds"] and not main["sounds"]:
        issues.add("回放没有触发已制作的音效")
    return dict(runs=runs,issues=sorted(issues)[:8],mismatches=mismatches)


def run(age,pkg,pilot_only=False,*,visual=False):
    age.validate(pkg,simulation_only=not visual)
    game=pkg["game"]
    age.check(game["template"]=="agent","请选择 Agent 项目")
    runtime=dict(game=content.simulation_game(game),replay=pkg["replay"],visual=visual,
                 pilot_only=pilot_only,pilot="\n;\n".join(code for group,_,code in content.scripts(game) if group=="test"))
    if visual:
        media=content.compile_media(game)
        runtime["game"].update(view=content.expanded(game)["view"],
                               media={k:list(media[k]) for k in ("sprites","sounds")})
    if pilot_only:
        age.check(runtime["pilot"],"项目没有主动试玩脚本")
    started=time.monotonic()
    try:
        proc=subprocess.run([sys.executable,"-I","-u",str(Path(__file__).resolve())],
                            input=json.dumps(runtime,ensure_ascii=False).encode(),capture_output=True,
                            timeout=40,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    except subprocess.TimeoutExpired as exc:
        raise ValueError("试玩超过 40 秒，请检查模拟和测试脚本") from exc
    if proc.returncode:
        lines=proc.stderr.decode("utf-8","replace").splitlines()
        detail=next((i for i in reversed(lines) if "Error:" in i or "Exception:" in i),None)
        raise ValueError("试玩中断 "+(detail or "模拟进程未返回有效结果")[:350])
    report=json.loads(proc.stdout)
    runs=report["runs"]
    report.update(mode="visual" if visual else "headless",elapsed_ms=round(1000*(time.monotonic()-started)))
    label="画面抽查" if visual else "无渲染"
    lines=[f"本地试玩 · {label} · {len(runs)} 组模拟"]
    for item in runs:
        stats="  ".join(f"{k} {v:g}" for k,v in list(item["stats"].items())[:3])
        lines.append(f'{item["profile"]}   {item["ms"]/1000:.1f} 秒   {item["result"]}   {stats}')
    if visual:
        lines.append("抽查 %d 帧，峰值 %d 条绘制指令。%d 次对照的状态、时间和事件一致。" % (
            sum(i["frames"] for i in runs),max(i["peak_draw"] for i in runs),sum(i["checks"] for i in runs)))
        lines.append("文字范围为估算，实际画面和声音仍需人工确认。")
    else:
        lines.append("累计模拟 %.1f 秒，耗时 %.2f 秒。未执行绘图或生成音效。" % (
            sum(i["ms"] for i in runs)/1000,report["elapsed_ms"]/1000))
    lines.extend("· "+issue for issue in report["issues"][:5])
    lines.append("可发送要求让 AI 据此调整。")
    return dict(report=report,reply="\n".join(lines))


if __name__=="__main__":
    import js_worker
    sys.stdout.buffer.write(js_worker.dump(evaluate(js_worker,json.load(sys.stdin.buffer))).encode())
