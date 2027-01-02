// Browser player for AGE protocol 2. No project code executes in the page.
"use strict";
// Keep a held finger in the game without suppressing normal text or mouse menus.
document.addEventListener("contextmenu",ev=>{
  if(!ev.target.closest?.("canvas,button,.brand"))return;
  if(ev.pointerType==="touch"||ev.sourceCapabilities?.firesTouchEvents||
     (!ev.pointerType&&matchMedia("(pointer:coarse)").matches))ev.preventDefault();
});

function sheet(img) {
  return img.frames.map(rows=>{
    const c=document.createElement("canvas"); c.width=rows[0].length;c.height=rows.length;
    const ctx=c.getContext("2d");
    rows.forEach((row,y)=>[...row].forEach((v,x)=>{
      if(v!=="."){ctx.fillStyle=img.colors[parseInt(v,16)];ctx.fillRect(x,y,1,1)}
    }));
    return c;
  });
}
function paint(ctx,items,sprites,ms){
  ctx.clearRect(0,0,540,960);
  ctx.imageSmoothingEnabled=false;ctx.textAlign="center";ctx.lineCap="round";
  for(const [k,x,y,a,b,c,d,e,f] of items){
    switch(k) {
      case "rect":
        ctx.fillStyle=c;
        if(d>0){ctx.beginPath();ctx.roundRect(x,y,a,b,d);ctx.fill()}
        else ctx.fillRect(x,y,a,b);
        break;
      case "circle":
        if(a>0){ctx.fillStyle=b;ctx.beginPath();ctx.arc(x,y,a,0,2*Math.PI);ctx.fill()}
        break;
      case "line":
        ctx.strokeStyle=c;ctx.lineWidth=d;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(a,b);ctx.stroke();break;
      case "poly":
        if(!Array.isArray(x)||x.length>192)break;
        ctx.beginPath();ctx.fillStyle=y;ctx.moveTo(x[0],x[1]);
        for(let i=2;i<x.length;i+=2)ctx.lineTo(x[i],x[i+1]);
        ctx.closePath();ctx.fill();break;
      case "text":
        ctx.font='500 '+Math.min(180,Math.max(1,b))+'px "Segoe UI","Microsoft YaHei",sans-serif';
        ctx.fillStyle=c;ctx.fillText(String(x).slice(0,240),y,a,520);break;
      case "sprite":{
        const entry=sprites.get(x);
        if(!entry)throw Error("缺少精灵 "+x);
        const img=entry.frames[Math.floor(f<0?ms/entry.speed:f)%entry.frames.length];
        const h=b*img.height/img.width;
        ctx.save();ctx.translate(y,a);ctx.rotate(c);ctx.scale(d?-1:1,1);ctx.globalAlpha=e;
        ctx.drawImage(img,-b/2,-h/2,b,h);ctx.restore();break;
      }
      default:throw Error("未知绘图命令");
    }
  }
}

function audioBuffer(ctx,sound){
  const bytes=sound.pcm?atob(sound.pcm):null;
  const n=bytes?bytes.length/2:Math.floor(24*sound.ms);
  const buffer=ctx.createBuffer(1,n,24000),out=buffer.getChannelData(0);
  let phase=0,rng=73971,noise=0;
  for(let i=0;i<n;i++){
    if(bytes){out[i]=((bytes.charCodeAt(2*i)|bytes.charCodeAt(2*i+1)<<8)<<16>>16)/32768;continue}
    const t=i/n;
    phase+=2*Math.PI*(sound.start+(sound.end-sound.start)*t)/24000;
    rng=(rng*48271)%2147483647;noise=.48*noise+.52*(rng/1073741823.5-1);
    let v=Math.sin(phase);
    if(sound.wave==="noise")v=noise;
    if(sound.wave==="triangle")v=Math.asin(v)*2/Math.PI;
    if(sound.wave==="thump")v=v*.76+noise*Math.max(0,1-t*15);
    if(sound.wave==="chime")v=.72*v+.28*Math.sin(phase*2.63);
    out[i]=v*Math.min(1,i/44)*(1-t)**1.9*sound.gain/100;
  }
  return buffer;
}

class Player {
  constructor(canvas,abi,workerURL,onchange){
    this.canvas=canvas;this.ctx=canvas.getContext("2d");this.abi=abi;
    this.url=workerURL;this.change=onchange;this.muted=false;
    this.held=new Set();this.sources=new Set();this.summary={};this.inputs=[];
    const point=(kind,ev)=>{
      const r=canvas.getBoundingClientRect();
      const x=Math.min(539,Math.max(0,Math.floor((ev.clientX-r.left)*540/r.width)));
      const y=Math.min(959,Math.max(0,Math.floor((ev.clientY-r.top)*960/r.height)));
      this.input(kind+":"+x+":"+y);
    };
    canvas.onpointerdown=ev=>{
      if(ev.button!==0)return;
      ev.preventDefault();canvas.focus({preventScroll:true});
      canvas.setPointerCapture(ev.pointerId);point("press",ev);
    };
    canvas.onpointermove=ev=>{if(canvas.hasPointerCapture(ev.pointerId))point("drag",ev)};
    canvas.onpointerup=canvas.onpointercancel=ev=>point("release",ev);
    const key=ev=>{
      if(ev.altKey||ev.metaKey||ev.ctrlKey||ev.repeat||!this.worker)return;
      const name=ev.key===" "?"space":ev.key.toLowerCase().replace(/^arrow/,"");
      if(!/^[a-z0-9_+.-]{1,28}$/.test(name))return;
      if(ev.type==="keydown"){
        if(!canvas.getClientRects().length)return;
        if(document.activeElement!==canvas&&document.activeElement!==document.body)return;
        if(document.querySelector("dialog[open]")&&!canvas.closest("dialog[open]"))return;
        this.held.add(name);this.input("down:"+name);
      } else {
        if(!this.held.delete(name))return;
        this.input("up:"+name);
      }
      ev.preventDefault();
    };
    window.addEventListener("keydown",key);window.addEventListener("keyup",key);
    window.addEventListener("blur",()=>this.release());
    document.addEventListener("visibilitychange",()=>{if(document.hidden&&this.running)this.pause()});
  }
  release(){
    for(const name of this.held)this.input("up:"+name);
    this.held.clear();
  }
  stop(){
    this.running=false;this.ready=false;this.held.clear();
    cancelAnimationFrame(this.raf);clearTimeout(this.guard);
    this.worker?.terminate();this.worker=null;
    for(const source of this.sources)source.stop();
    this.sources.clear();
  }
  unlock(){
    if(!this.muted&&window.AudioContext){
      if(!this.audio)this.audio=new AudioContext({latencyHint:"interactive"});
      if(this.audio.state==="suspended")this.audio.resume().catch(()=>{});
    }
  }
  sound(events){
    if(!this.audio||this.muted||this.replay)return;
    for(const [id,pitch] of events){
      const sounds=this.pkg.game.media.sounds;
      if(!Object.hasOwn(sounds,id)||this.sources.size>=32)continue;
      if(!this.buffers.has(id))this.buffers.set(id,audioBuffer(this.audio,sounds[id]));
      const src=this.audio.createBufferSource();
      src.buffer=this.buffers.get(id);src.playbackRate.value=pitch;src.connect(this.audio.destination);
      this.sources.add(src);src.onended=()=>this.sources.delete(src);src.start();
    }
  }
  mute(){
    this.muted=!this.muted;
    if(this.muted){for(const src of this.sources)src.stop()}else this.unlock();
    this.change();
  }
  load(pkg,replay=false){
    this.stop();this.pkg=pkg;this.replay=replay;
    this.running=replay;this.paused=false;this.error="";this.result="";this.busy=true;
    this.inputs=[];this.summary={};this.index=0;this.ms=0;this.buffers=new Map();
    const {game}=pkg;
    this.sprites=new Map(Object.entries(game.media.sprites).map(([k,img])=>[k,{frames:sheet(img),speed:img.frameMs}]));
    const worker=this.worker=new Worker(this.url);
    const fail=reason=>{if(this.worker!==worker)return;this.error=reason;this.stop();this.change()};
    worker.onerror=ev=>fail(ev.message||"无法启动游戏，请刷新后重试。");
    worker.onmessage=({data})=>{
      if(this.worker!==worker)return;
      if(data.error)return fail(data.error);
      clearTimeout(this.guard);
      const first=!this.ready;
      try{
        this.summary=data.summary;this.ms=data.time;this.result=data.result;
        paint(this.ctx,data.commands,this.sprites,this.ms);this.sound(data.events);
      }catch(e){return fail(e.message)}
      this.busy=false;this.ready=true;
      if(first)this.clock=performance.now();
      if(this.result||(this.replay&&this.ms>=pkg.replay.until))this.running=false;
      this.change();
      if(this.running)this.schedule();
    };
    this.guard=setTimeout(()=>fail("启动超时"),8000);
    const {simulation,config,view}=game;
    worker.postMessage({game:{simulation,config,view},abi:this.abi});
    this.change();
  }
  input(action){
    if(!this.ready||this.replay||this.paused)return;
    if(/^(down|press):/.test(action)){
      this.unlock();
      if(this.result){this.load(this.pkg);return}
      if(!this.running){this.running=true;this.clock=performance.now();this.schedule()}
    }
    if(!this.running)return;
    const at=Math.max(this.ms,Math.round(performance.now()-this.clock));
    if(action.startsWith("drag:")&&this.inputs.at(-1)?.[1].startsWith("drag:"))this.inputs.pop();
    this.inputs.push([at,action]);
  }
  pause(){
    if(!this.ready||this.result||(!this.running&&!this.paused))return;
    this.release();
    this.running=!this.running;this.paused=!this.running;
    if(this.running){this.clock=performance.now()-this.ms;this.schedule()}
    this.change();
  }
  schedule(){
    cancelAnimationFrame(this.raf);
    this.raf=requestAnimationFrame(()=>{
      if(!this.running||this.busy)return;
      let ms=Math.max(this.ms,Math.round(performance.now()-this.clock));
      if(ms>this.ms+250){ms=this.ms+250;this.clock=performance.now()-ms}
      const {replay}=this.pkg;
      const inputs=this.inputs.splice(0).map(([at,action])=>[Math.max(this.ms,Math.min(at,ms)),action]);
      if(this.replay){
        ms=Math.min(ms,replay.until);
        while(this.index<replay.inputs.length&&replay.inputs[this.index][0]<=ms)inputs.push(replay.inputs[this.index++]);
      }
      this.busy=true;
      this.guard=setTimeout(()=>{this.stop();this.error="游戏运行超时";this.change()},3000);
      this.worker.postMessage({ms,inputs});
    });
  }
}
