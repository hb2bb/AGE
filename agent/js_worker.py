"""Local QuickJS host. No Python objects, native functions or module loader are exposed to game code."""
import json
import math
import re
import struct
import sys
import os
import base64
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/".tools/python"))
import quickjs

COMMON=r"""
"use strict";
globalThis.Date=undefined;
globalThis.eval=undefined;
globalThis.Function=undefined;
let __seed=1234;
function seed(n){__seed=Number(n)>>>0}
function random(){__seed=(Math.imul(__seed,1664525)+1013904223)>>>0;return __seed/4294967296}
Math.random=random;
const clamp=(n,a,b)=>Math.max(a,Math.min(b,n)), lerp=(a,b,k)=>a+(b-a)*k;
const AGE=Object.freeze({
  hit:(a,b)=>Math.abs(a.x-b.x)*2<a.w+b.w && Math.abs(a.y-b.y)*2<a.h+b.h,
  beat:(ms,bpm)=>ms*bpm/60000,
  ease(t){t=clamp(t,0,1);return t*t*(3-2*t)},
  sheet(w,h,colors,n,frameMs,paint){
    if(![w,h,n].every(Number.isInteger)||w<1||h<1||w>96||h>96||n<1||n>32)throw Error("sheet size");
    const frames=[];
    for(let i=0;i<n;i++){
      const rows=Array.from({length:h},()=>Array(w).fill("."));
      const dot=(x,y,c)=>{
        x=Math.round(x);y=Math.round(y);
        if(x>=0&&y>=0&&x<w&&y<h)rows[y][x]=c==="."?".":c.toString(16);
      };
      function box(x,y,a,b,c){
        for(let j=Math.max(0,Math.round(y));j<Math.min(h,y+b);j++)
          for(let k=Math.max(0,Math.round(x));k<Math.min(w,x+a);k++)dot(k,j,c);
      }
      function disk(x,y,r,c){
        for(let j=Math.max(0,Math.ceil(y-r));j<=Math.min(h-1,y+r);j++)
          for(let k=Math.max(0,Math.ceil(x-r));k<=Math.min(w-1,x+r);k++)
            if((x-k)**2+(y-j)**2<=r*r)dot(k,j,c);
      }
      paint({dot,box,disk},i);
      frames.push(rows.map(row=>row.join("")));
    }
    return {colors,frames,frameMs};
  },
  fx(ms,a,b,noise=0){
    const mix=clamp(noise,0,1);
    return pcm(ms,(t,u)=>Math.min(1,t*600)*(1-u)**2*
      ((1-mix)*Math.sin(2*Math.PI*t*lerp(a,b,u/2))+mix*(random()*2-1)));
  }
});
"""
BASE=COMMON+"const W=540,H=960;\n"
SIM=r"""
let __s,__at=0,__tick=0,__cfg,__events=[];
function emit(kind,data={}){if(__events.length>=256)throw Error("event limit");__events.push({...data,ms:__at,kind})}
function __step(ms,action){
  while(!__s.result && (__tick+1)*1000<=ms*60){
    __tick++;__at=Math.floor(__tick*1000/60);
    update(__s,1/60);
  }
  if(!__s.result){
    __at=ms;
    if(action) {
      const [type,key,y]=action.split(":");
      input(__s,{type,key,x:Number(key)||0,y:Number(y)||0,ms,raw:action});
    }
  }
}
function __call(raw) {
  const q=JSON.parse(raw);
  __events=[];
  if(q.boot){
    __cfg=q.config;seed(__cfg.seed||1);
    __s=init(__cfg);
    if(!__s || typeof __s!=="object" || Array.isArray(__s))throw Error("init must return state object");
  }else{__step(q.ms,q.action)}
  return JSON.stringify({state:__s,time:__at,events:__events});
}
"""
DRAW=r"""
let __list=[];
function __draw(k,args){if(__list.length>=2500)throw Error("draw limit");__list.push([k,...args])}
const rect=(x,y,w,h,c,r=0)=>__draw("rect",[x,y,w,h,c,r]);
const circle=(x,y,r,c)=>__draw("circle",[x,y,r,c]);
const line=(x,y,u,v,c,w=2)=>__draw("line",[x,y,u,v,c,w]);
const text=(s,x,y,size,c)=>__draw("text",[String(s),x,y,size,c]);
const poly=(points,c)=>__draw("poly",[points,c]);
const sprite=(id,x,y,w,angle=0,flip=false,alpha=1,frame=-1)=>__draw("sprite",[id,x,y,w,angle,!!flip,alpha,frame]);
"""
COVER=r"""const W=512,H=288;""" + DRAW+r"""
function __poster(raw){
  __list=[];seed(1);
  cover(JSON.parse(raw));
  return JSON.stringify(__list);
}
"""
VIEW=DRAW+r"""
function __paint(raw){
  const p=JSON.parse(raw);__list=[];seed(p.ms+1);
  draw(p.state,p.ms,p.config);
  return JSON.stringify(__list);
}
"""
ART=r"""
function pcm(ms,fn){
  const n=Math.floor(24*ms);
  if(n<240||n>48000)throw Error("sound length 10..2000 ms");
  let out=[];
  for(let i=0;i<n;i++)out.push(Math.round(30000*clamp(fn(i/24000,i/n,i),-1,1)));
  return {samples:out};
}
function __assets(raw){return JSON.stringify(assets(JSON.parse(raw)))}
"""


def dump(data):
    return json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)


def require(value,msg):
    if not value:
        raise ValueError(msg)


def vm(js,host,entry,seconds=.08,*,base=BASE):
    ctx=quickjs.Context()
    ctx.set_max_stack_size(512*1024)
    ctx.set_memory_limit(32*1024*1024)
    ctx.set_time_limit(seconds)
    prefix=base+host+"\n"
    try:
        ctx.eval(prefix+js)
    except quickjs.JSException as exc:
        # QuickJS counts our private host prelude in <input> line numbers.
        message=str(exc)
        pos=re.search(r"<input>:(\d+)(?::(\d+))?",message)
        if not pos or not message.startswith("SyntaxError:"):
            raise
        group={"__call":"simulation","__bot":"test","__assets":"art",
               "__paint":"view","__poster":"cover"}.get(entry,"script")
        line=max(1,int(pos[1])-prefix.count("\n"))
        raise ValueError(f"AGE_JS {group} {line}:{pos[2] or 1} {message.splitlines()[0][:160]}") from None
    fn=ctx.get(entry)
    def call(payload):
        out=fn(dump(payload))
        require(isinstance(out,str) and len(out)<2_500_000,"oversized or missing JS output")
        return json.loads(out,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("non-finite")))
    return call


def make_assets(game):
    media=vm(game["art"],ART,"__assets",.9)(game["config"])
    require(isinstance(media,dict) and set(media)=={"sprites","sounds"},"assets() must return {sprites,sounds}")
    for section in media.values():
        require(isinstance(section,dict) and len(section)<=64,"up to 64 named sprites or sounds")
        require(all(re.fullmatch(r"[a-z][a-z0-9_]{0,22}",k) and not re.fullmatch("con|prn|aux|nul|com[0-9]|lpt[0-9]",k) for k in section),"invalid media name")
    pixels=0
    for key,img in media["sprites"].items():
        require(isinstance(img,dict) and set(img)=={"colors","frames","frameMs"} and isinstance(img["colors"],list) and isinstance(img["frames"],list) and type(img["frameMs"])==int,"invalid sprite format")
        cols=img["colors"]
        frames=img["frames"]
        require(1<=len(cols)<=16 and all(re.fullmatch("#[0-9a-fA-F]{6,6}",c) for c in cols),key+" bad colors")
        require(1<=len(frames)<=32 and 25<=img["frameMs"]<=5000,key+" bad frames")
        w,h=len(frames[0][0]),len(frames[0])
        require(1<=w<=96 and 1<=h<=96,key+" dimensions")
        charset=set("."+"0123456789abcdef"[:len(cols)])
        for f in frames:
            require(isinstance(f,list) and len(f)==h and all(isinstance(r,str) and len(r)==w and not set(r)-charset for r in f),key+" inconsistent pixel grid")
            require(any(r.strip(".") for r in f),key+" empty sprite frame")
        pixels+=w*h*len(frames)
    require(pixels<=180000,"total sprite pixels exceeds 180000")
    for key,fx in media["sounds"].items():
        require(isinstance(fx,dict),"invalid sound")
        if "samples" in fx:
            samples=fx["samples"]
            require(240<=len(samples)<=48000 and all(type(v)==int and abs(v)<=32000 for v in samples) and any(samples),key+" invalid PCM")
            fx={"pcm":base64.b64encode(struct.pack("<%dh"%len(samples),*samples)).decode()}
            media["sounds"][key]=fx
        else:
            require(set(fx)=={"wave","start","end","ms","gain"} and fx["wave"] in ("sine","chime","noise","triangle","thump"),key+" invalid sound shape")
            require(30<=fx["start"]<=8000 and 30<=fx["end"]<=8000 and 35<=fx["ms"]<=1500 and 1<=fx["gain"]<=95,key+" sound range")
    require(len(dump(media).encode())<395000,"asset pack exceeds 395 KB")
    return media


def number(x):
    return type(x) in (int,float) and abs(x)<=20000


def color(x):
    return isinstance(x,str) and re.fullmatch("#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?",x)


def validate_frame(cmds,keys):
    require(isinstance(cmds,list) and 0<len(cmds)<=2500,"empty frame or too many commands")
    for i,cmd in enumerate(cmds):
        k,*a=cmd
        ok=False
        if k=="rect":
            ok=len(a)==6 and all(map(number,a[:4])) and color(a[4]) and number(a[5]) and a[5]>=0
        elif k=="circle":
            ok=len(a)==4 and all(map(number,a[:3])) and color(a[3]) and a[2]>=0
        elif k=="line":
            ok=len(a)==6 and all(map(number,a[:4])) and color(a[4]) and number(a[5]) and 0<a[5]<=400
        elif k=="text":
            ok=len(a)==5 and isinstance(a[0],str) and len(a[0])<=240 and all(map(number,a[1:4])) and 1<=a[3]<=180 and color(a[4])
        elif k=="poly":
            ok=len(a)==2 and isinstance(a[0],list) and 6<=len(a[0])<=192 and len(a[0])%2==0 and all(map(number,a[0])) and color(a[1])
        elif k=="sprite":
            ok=len(a)==8 and a[0] in keys and all(map(number,a[1:5])) and a[3]>0 and type(a[5])==bool and number(a[6]) and 0<=a[6]<=1 and number(a[7])
        require(ok,f"view.js draw[{i}] invalid: {str(cmd)[:140]}")
    return cmds


class Simulation:
    def __init__(self,game):
        self.game=game
        self.sim=vm(game["simulation"],SIM,"__call")
        self.latest=None

    def request(self,q):
        require("draw" not in q,"simulation has no view")
        obj=self.sim(q)
        require(set(obj)=={"state","time","events"} and isinstance(obj["state"],dict),"state is not an object")
        require(type(obj["time"])==int and 0<=obj["time"]<=2147483647,"bad game time")
        require(isinstance(obj["events"],list) and len(obj["events"])<=256,"events overflow")
        for e in obj["events"]:
            require(isinstance(e,dict) and re.fullmatch("[a-z][a-z0-9_]{0,22}",e["kind"]) and number_or_time(e["ms"]),"bad event")
            require(number(e.get("pitch",1)),"pitch must be numeric")
        require(isinstance(obj["state"].get("result",""),str),"s.result must be a string")
        require(len(dump(obj).encode())<240000,"state exceeds 240 KB")
        if not q.get("boot"):
            require(obj["time"]==q["ms"] or obj["state"].get("result"),"invalid clock")
        self.latest=obj
        return obj


class Game(Simulation):
    def __init__(self,game):
        super().__init__(game)
        self.paint=None

    def request(self,q):
        if not q.get("draw"):
            return super().request(q)
        if self.paint is None:
            self.paint=vm(self.game["view"],VIEW,"__paint")
        obj=self.latest
        cmds=self.paint(dict(state=obj["state"],config=self.game["config"],ms=obj["time"]))
        return {"commands":validate_frame(cmds,self.game["media"]["sprites"])}


def poster_frame(game,commands,kind,ms):
    sprites=game["media"]["sprites"]
    validate_frame(commands,sprites)
    used={cmd[1]:sprites[cmd[1]] for cmd in commands if cmd[0]=="sprite"}
    frame=dict(kind=kind,commands=commands,sprites=used,ms=ms)
    require(len(dump(frame).encode())<=950000,"poster too large")
    return frame


def poster(pkg):
    """Flatten a cover or an independent replay into static, validated drawing data."""
    game,replay=pkg["game"],pkg["replay"]
    if pkg.get("cover"):
        try:
            commands=vm(pkg["cover"],COVER,"__poster",base=COMMON)(game["config"])
            return poster_frame(game,commands,"cover",0)
        except Exception:
            # Broken artwork cannot prevent publication or mutate the replay VM.
            pass
    if "simulation" not in game:
        return {"kind":"placeholder"}
    player=Game(game)
    player.request(dict(boot=True,config=game["config"]))
    actions=iter(replay["inputs"][:128])
    action=next(actions,None)
    end=min(5000,replay["until"])
    best=None
    try:
        for target in sorted({end//3,2*end//3,end}):
            while action and action[0]<=target and not player.latest["state"].get("result"):
                player.request(dict(ms=action[0],action=action[1]))
                action=next(actions,None)
            player.request(dict(ms=target))
            done=player.latest["state"].get("result")
            if done and best:
                break
            frame=poster_frame(game,player.request(dict(draw=True))["commands"],"replay",player.latest["time"])
            if not best or len(frame["commands"])>=len(best["commands"]):
                best=frame
            if done:
                break
    except Exception:
        if not best:
            raise
    return best


def number_or_time(x):
    return type(x)==int and 0<=x<=2147483647


def serve():
    worker=None
    for line in sys.stdin.buffer:
        try:
            q=json.loads(line)
            if q.get("close"):
                break
            if "game" in q:
                worker=(Game if "view" in q["game"] else Simulation)(q["game"])
                q=dict(boot=True,config=q["game"]["config"])
            msg=dump(worker.request(q)).encode()
            require(len(msg)<=950000,"response exceeds 950 KB")
        except Exception as exc:
            msg=dump({"error":str(exc)[:900]}).encode("utf-8","replace")
        sys.stdout.buffer.write(struct.pack("<I",len(msg))+msg)
        sys.stdout.buffer.flush()


if __name__=="__main__":
    if "--assets" in sys.argv or "--poster" in sys.argv:
        try:
            sys.stdout.buffer.write(dump((poster if "--poster" in sys.argv else make_assets)(json.load(sys.stdin.buffer))).encode())
        except Exception as exc:
            sys.stdout.buffer.write(dump({"error":str(exc)[:900]}).encode("utf-8","replace"))
            sys.exit(1)
    else:
        serve()
