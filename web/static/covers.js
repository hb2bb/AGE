"use strict";
// Search labels only. Art always belongs to the selected release.
function coverTheme(item){
  const title=item.title||"",description=title+(item.detail||"");
  const choices=[
    [/焰羽|小鸟|弹弓/,"动作"],[/棱镜|水晶|折射/,"益智"],
    [/月港|引航/,"休闲"],[/云礁|飞船/,"射击"],
    [/雷暴|火力|飞机|射击|战机/,"射击"],[/赤砂|拳|格斗|擂台/,"动作"],
    [/引力|邮差|星球|太空/,"益智"],[/守林|植物|蘑菇|森林/,"策略"],
    [/飞鱼|珊瑚|渔|钓鱼/,"休闲"],[/糖|三消|消除/,"益智"],
    [/灯塔|塔防|防守|策略/,"策略"],[/解谜|谜题|方块|拼图/,"益智"],
    [/跳跃|跑酷|战斗|闪避/,"动作"]
  ];
  const hit=choices.find(([re])=>re.test(title))||choices.find(([re])=>re.test(description));
  return {genre:hit?.[1]||"休闲"};
}

function paintPoster(canvas,frame){
  const ctx=canvas.getContext("2d");
  const sprites=new Map(Object.entries(frame.sprites).map(([k,img])=>[k,{frames:sheet(img),speed:img.frameMs}]));
  if(frame.kind==="cover"){
    paint(ctx,frame.commands,sprites,0);
  }else{
    const scene=el("canvas");
    scene.width=540;scene.height=960;
    paint(scene.getContext("2d"),frame.commands,sprites,frame.ms);
    ctx.drawImage(scene,0,328,540,304,0,0,512,288);
  }
  canvas.dataset.kind=frame.kind;
}

// Queue only visible cards. Cache the finished bitmap, never the game or its code.
const posters=(()=>{
  const cache=new Map(),pending=[],items=new WeakMap();
  let active=0;
  const observer=new IntersectionObserver(entries=>{
    for(const entry of entries){
      if(!entry.isIntersecting)continue;
      observer.unobserve(entry.target);
      pending.push(entry.target);
    }
    drain();
  },{rootMargin:"200px"});
  function drain(){
    while(active<3&&pending.length){
      const canvas=pending.shift();
      if(!canvas.isConnected)continue;
      const item=items.get(canvas);
      active++;
      api("poster",{entry:item.id,game:item.game}).then(frame=>{
        if(!canvas.isConnected||frame.kind==="placeholder")return;
        paintPoster(canvas,frame);
        const tile=canvas.cloneNode();
        tile.getContext("2d").drawImage(canvas,0,0);
        cache.set(key(item),tile);
        if(cache.size>48)cache.delete(cache.keys().next().value);
      }).catch(()=>{/* Keep the title tile if this release is unavailable. */})
        .finally(()=>{active--;drain()});
    }
  }
  const key=item=>[item.id,item.game,item.stamp].join("/");
  return {
    reset(){observer.disconnect();pending.length=0},
    draw(item){
      const canvas=el("canvas");
      canvas.width=512;canvas.height=288;canvas.setAttribute("aria-hidden","true");
      const ctx=canvas.getContext("2d"),cached=cache.get(key(item));
      if(cached){
        ctx.drawImage(cached,0,0);
        canvas.dataset.kind=cached.dataset.kind;
        return canvas;
      }
      const bg=ctx.createLinearGradient(0,0,512,288);
      bg.addColorStop(0,"#363655");bg.addColorStop(1,"#212136");
      ctx.fillStyle=bg;ctx.fillRect(0,0,512,288);
      ctx.fillStyle="#cbc1fa";ctx.textAlign="center";ctx.font="bold 44px sans-serif";
      ctx.fillText(item.title||"AGE",256,158,400);
      if(item.status==="ready"){items.set(canvas,item);observer.observe(canvas)}
      return canvas;
    }
  };
})();
