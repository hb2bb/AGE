"use strict";
// Browsing and playing never replace the editor's current draft, timeline or chat.
(()=>{
  const hall=$("arcade"),cabinet=$("cabinet"),cards=$("cards"),filter=$("findGame");
  const actions={generate:"生成",author:"修改",commit:"保存",local:"已保存"};
  const states={ready:"可试玩",failed:"未完成",pending:"处理中",interrupted:"已中断",blocked:"话题未通过",unchanged:"无改动"};
  const clock=new Intl.DateTimeFormat("zh-CN",{year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit"});
  let entries=[],personal=false,slot,serial=0,wasRunning=false,timer;
  function badge(game){
    // Small deterministic pixel emblems, no execution of game scripts while browsing.
    const art=el("canvas","badge");
    art.width=96;art.height=64;art.setAttribute("aria-hidden","true");
    const ctx=art.getContext("2d");
    let seed=41;
    for(const c of game)seed=(Math.imul(seed,31)+c.charCodeAt(0))>>>0;
    const rand=n=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)>>>8)%n;
    const hue=rand(360);
    const grad=ctx.createRadialGradient(48,26,1,48,26,59);
    grad.addColorStop(0,"hsl("+hue+" 50% 35%)");
    grad.addColorStop(1,"hsl("+(hue+40)+" 40% 11%)");
    ctx.fillStyle=grad;ctx.fillRect(0,0,96,64);
    for(let i=0;i<35;i++){
      ctx.fillStyle=i%3?"#ffffff40":"#ffffffaa";ctx.fillRect(rand(96),rand(64),1,1);
    }
    for(let y=0;y<8;y++)for(let x=0;x<5;x++){
      const on=rand(10)<(x>2?8:5)||y===3||y===4;
      if(!on)continue;
      ctx.fillStyle=y===3&&x===3?"#121226":y<2?"#ffffff":"hsl("+hue+" 95% "+(86-y*4)+"%)";
      for(const col of [x,8-x])ctx.fillRect(30+col*4,16+y*4,4,4);
    }
    return art;
  }
  function render(){
    const word=filter.value.trim().toLowerCase();
    const found=entries.filter(r=>[r.title,r.creator,r.game].join(" ").toLowerCase().includes(word));
    cards.replaceChildren();
    $("hallInfo").textContent=personal?"共 "+found.length+" 条 · 仅你可见，点击成功记录可试玩当时的版本":
      "共 "+found.length+" 款 · 按最近更新排列，试玩不会修改原作";
    if(!found.length)cards.append(el("p","empty",word?"没有找到匹配的作品。":personal?"生成或修改游戏后，记录会出现在这里。":"还没有可试玩的游戏。"));
    let index=0;
    const append=()=>{
      const page=found.slice(index,index+24);
      index+=page.length;
      for(const item of page){
        const card=el("button","hallCard");
        const playable=item.status==="ready";
        card.disabled=!playable;
        const body=el("div","cardBody");
        const tag=el("small","",personal?"#"+item.id+" · "+actions[item.op]+" · "+states[item.status]:item.creator);
        body.append(tag,el("strong","",item.title||item.game||"新游戏"),el("time","",clock.format(item.stamp*1000)));
        if(personal&&item.service)body.append(el("small","service",aiNames[item.service]||item.service));
        card.append(badge(item.game||String(item.id)),body);
        if(playable){
          card.title="试玩《"+item.title+"》";
          card.append(icon("play"));
          card.onclick=()=>launch(item);
        }
        cards.append(card);
      }
      if(index<found.length){
        const more=el("button","outline nextPage","加载更多");
        more.onclick=()=>{more.remove();append()};
        cards.append(more);
      }
    };
    append();cards.scrollTop=0;
  }
  async function list(mine){
    const version=++serial;
    personal=mine;
    $("journal").classList.toggle("active",mine);
    $("latest").classList.toggle("active",!mine);
    filter.value="";entries=[];cards.replaceChildren();
    $("hallInfo").textContent="正在加载…";
    try{
      const data=await api(mine?"records":"hall");
      if(version!==serial)return;
      entries=data.items;render();
    }catch(e){if(version===serial)$("hallInfo").textContent=e.message}
  }
  async function sync(){
    if(!hall.open||personal||cabinet.open||document.hidden)return;
    const version=serial;
    try{
      const latest=entries.reduce((id,item)=>Math.max(id,item.id),0);
      const data=await api("hallSync",{latest:latest||null});
      if(version!==serial||data.unchanged)return;
      entries=data.items;render();
    }catch{/* Keep the last catalog available until the next refresh. */}
  }
  function refresh(){
    const cover=$("publicCover");
    cover.textContent=slot.error||(!slot.ready?"正在启动…":slot.paused?"点击继续":"");
    cover.hidden=!cover.textContent;
  }
  async function launch(item){
    const version=++serial;
    $("playTitle").textContent=item.title;
    $("viewOrigin").hidden=!(admin&&item.thread&&item.turn);
    $("viewOrigin").onclick=()=>{
      if(!admin||!item.thread)return;
      if(slot?.running)slot.pause();
      showTranscript(item.thread,item.turn);
    };
    $("playHint").textContent=item.detail;
    $("publicCover").textContent="正在打开游戏…";$("publicCover").hidden=false;
    $("playReset").disabled=$("playMute").disabled=true;
    cabinet.showModal();
    try{
      const data=await api("arcade",{entry:item.id,game:item.game});
      if(version!==serial||!cabinet.open)return;
      slot??=new Player($("publicGame"),abi,"/vm.js",refresh);
      slot.load(data.pkg);
      $("playReset").disabled=$("playMute").disabled=false;
      $("publicGame").focus();
    }catch(e){if(version===serial)$("publicCover").textContent=e.message}
  }
  $("playReset").onclick=()=>{slot.load(slot.pkg);$("publicGame").focus()};
  $("playMute").onclick=()=>{
    slot.mute();$("playMute").replaceChildren(icon(slot.muted?"mute":"volume"));
    $("playMute").title=slot.muted?"打开声音":"静音";$("publicGame").focus();
  };
  $("publicCover").onclick=()=>{if(slot?.paused&&slot.worker){slot.pause();$("publicGame").focus()}};
  $("backHall").onclick=()=>cabinet.close();
  cabinet.onclose=()=>{serial++;slot?.stop()};
  $("hall").onclick=()=>{
    if(busy||!player)return;
    wasRunning=player.running;
    if(wasRunning)player.pause();
    hall.showModal();list(false);
    if(shared)timer=setInterval(sync,10000);
  };
  function identity(open){
    $("identity").hidden=!open;
    $("creator").setAttribute("aria-expanded",String(open));
    $("recoveryCode").value="";$("recoveryStatus").textContent="";
  }
  $("creator").onclick=()=>identity($("identity").hidden);
  $("recover").onclick=async()=>{
    $("recover").disabled=true;
    try{
      await api("recover",{code:$("recoveryCode").value.trim()});
      for(const key of ["game","concept","draft","ageTask"])sessionStorage.removeItem(key);
      location.reload();
    }catch(e){$("recoveryStatus").textContent=e.message}
    finally{$("recover").disabled=false;$("recoveryCode").value=""}
  };
  $("leaveHall").onclick=()=>hall.close();
  hall.onclose=()=>{clearInterval(timer);identity(false);serial++;if(wasRunning&&player.paused&&!document.hidden)player.pause()};
  $("latest").onclick=()=>list(false);
  $("journal").onclick=()=>list(true);
  filter.oninput=render;
})();
