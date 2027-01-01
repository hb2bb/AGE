// Only trusted host glue runs in the worker. Simulation and drawing get separate heaps.
import variant from "@jitl/quickjs-singlefile-browser-release-sync";
import {newQuickJSWASMModuleFromVariant} from "quickjs-emscripten-core";
let QuickJS;
const ready=newQuickJSWASMModuleFromVariant(variant);

function context(code,entry){
  const ctx=QuickJS.newContext();
  let deadline=performance.now()+650;
  ctx.runtime.setMemoryLimit(32*1024*1024);
  ctx.runtime.setMaxStackSize(512*1024);
  ctx.runtime.setInterruptHandler(()=>performance.now()>deadline);
  ctx.unwrapResult(ctx.evalCode(code)).dispose();
  const func=ctx.getProp(ctx.global,entry);
  return payload=>{
    deadline=performance.now()+200;
    const arg=ctx.newString(JSON.stringify(payload));
    try {
      const value=ctx.unwrapResult(ctx.callFunction(func,ctx.undefined,arg));
      try {
        const text=ctx.getString(value);
        if(text.length>2500000)throw Error("输出超过预算");
        return JSON.parse(text);
      } finally {value.dispose()}
    } finally {arg.dispose()}
  }
}

let sim,draw,config,current;
self.onmessage=async({data:q})=>{
  try {
    QuickJS=await ready;
    const events=[];
    if(q.game){
      const {game,abi}=q;
      sim=context(abi.base+abi.sim+"\n"+game.simulation,"__call");
      draw=context(abi.base+abi.view+"\n"+game.view,"__paint");
      config=game.config;
      current=sim({boot:true,config});
    } else {
      const advance=(ms,action="")=>{
        if(current.state.result)return;
        if(!action && ms===current.time)return;
        current=sim({ms,action});
        if(!Array.isArray(current.events)||current.events.length>256)throw Error("事件数量超限");
        for(const e of current.events)events.push([e.kind,Math.max(.25,Math.min(3,Number(e.pitch)||1))]);
      };
      for(const [at,action] of q.inputs)advance(at,action);
      advance(q.ms);
    }
    const {state,time}=current;
    if(JSON.stringify(state).length>240000)throw Error("游戏状态过大");
    const commands=draw({state,ms:time,config});
    if(!Array.isArray(commands)||commands.length>2500)throw Error("绘制指令过多");
    const summary=Object.fromEntries(Object.entries(state)
      .filter(([,v])=>["number","boolean","string"].includes(typeof v))
      .slice(0,50).map(([k,v])=>[k.slice(0,50),typeof v==="string"?v.slice(0,100):v]));
    self.postMessage({commands,events,time,summary,result:String(state.result||"")});
  } catch(err) {self.postMessage({error:String(err.message||err).slice(0,240)})}
};
