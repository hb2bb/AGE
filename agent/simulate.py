"""Local, line-oriented AI controller. The child owns all writable game state."""
import json
import struct
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path


def exchange(proc,agent,request=None):
    if request is not None:
        proc.stdin.write(json.dumps(request,separators=(",",":")).encode()+b"\n")
        proc.stdin.flush()
    if agent:
        size=proc.stdout.read(4)
        if len(size)==4:
            data=json.loads(proc.stdout.read(struct.unpack("<I",size)[0]))
            if "error" in data:
                raise OSError(data["error"])
            return data
    else:
        for line in proc.stdout:
            if line.startswith(b"AGE_STEP "):
                return json.loads(line[9:])
    raise OSError("模拟进程提前退出")


@contextmanager
def session(age,pkg):
    game=pkg["game"]
    agent=game["template"]=="agent"
    with tempfile.TemporaryDirectory() as tmp:
        if agent:
            cmd=[sys.executable,"-I","-u",str(Path(__file__).with_name("js_worker.py"))]
            start={"game":age.content.simulation_game(game)}
            valid=age.content.valid_action
            info=dict(template="agent",config=game["config"],controls=game["controls"])
            limit=180000
        else:
            path=Path(tmp)/"simulation.json"
            age.write(path,dict(game=age.gameplay.runtime(game)))
            cmd=[age.GODOT,"--headless","--path",str(age.ROOT),"--","simulate",str(path)]
            rule=age.RULES[game["template"]]["properties"]["replay"]["properties"]["inputs"]["items"]
            valid=age.Draft202012Validator(rule["prefixItems"][1]).is_valid
            info=dict(template=game["template"],config={k:v for k,v in game.items() if k!="script"},
                      actions=rule["prefixItems"][1])
            start=None
            limit=rule["prefixItems"][0]["maximum"]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)) as proc:
            try:
                current=exchange(proc,agent,start)
                count=0

                def step(query):
                    nonlocal current,count
                    if query=={"op":"info"}:
                        return info
                    if query=={"op":"reset"}:
                        current=exchange(proc,agent,start if agent else {"reset":True})
                        count=0
                        return current
                    age.check(isinstance(query,dict) and set(query) in ({"ms"},{"ms","action"}),"expected ms and optional action")
                    ms=query["ms"]
                    age.check(type(ms)==int and current["time"]<=ms<=limit,"invalid simulation time")
                    age.check(count<20000,"simulation step limit")
                    if "action" in query:
                        key=query["action"]
                        age.check(isinstance(key,str) and key.isascii() and key.isprintable() and valid(key),"invalid action")
                    count+=1
                    if current["state"].get("result"):
                        return dict(current,events=[])
                    # Match AgentHost's internal step size without losing earlier events.
                    events=[]
                    size=0
                    while agent and current["time"]+500<ms:
                        current=exchange(proc,True,{"ms":current["time"]+500})
                        if current["events"]:
                            size+=len(json.dumps(current["events"]))
                            if size>1000000:
                                raise OSError("事件过多，请缩短单次推进时间")
                            events.extend(current["events"])
                        if current["state"].get("result"):
                            return dict(current,events=events)
                    current=exchange(proc,agent,query)
                    return dict(current,events=events+current["events"])

                yield current,step
            finally:
                proc.stdin.close()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()


def serve(age,pkg):
    def emit(data):
        print(json.dumps(data,separators=(",",":"),allow_nan=False),flush=True)

    with session(age,pkg) as (initial,step):
        emit(initial)
        for line in sys.stdin.buffer:
            try:
                age.check(len(line)<=1024,"request too large")
                query=json.loads(line)
                if query=={"op":"close"}:
                    return
                emit(step(query))
            except (ValueError,RecursionError) as exc:
                emit(dict(error=str(exc)[:500]))
