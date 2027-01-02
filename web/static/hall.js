"use strict";
// Browsing and playing never replace the editor's current draft, timeline or chat.
const gallery=(()=>{
  const cabinet=$("cabinet"),cards=$("cards"),filter=$("findGame");
  const actions={generate:"生成",author:"修改",commit:"保存",local:"已保存"};
  const states={ready:"可试玩",failed:"未完成",pending:"处理中",interrupted:"已中断",blocked:"话题未通过",unchanged:"无改动"};
  const clock=new Intl.DateTimeFormat("zh-CN",{year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit"});
  let entries=[],personal=false,slot,serial=0,wasRunning=false,timer;
  let genre="",pageSize=24,lastScroll=0;
  const categories=["休闲","益智","动作","射击","策略"];
  for(const label of categories){
    const button=el("button","",label);
    button.onclick=()=>category(label);
    $("genres").append(button);
  }
  function category(label){
    genre=label;
    if(personal)list(false);
    else render();
  }
  function render(keep=false){
    if(!keep)pageSize=24;
    const word=filter.value.trim().toLowerCase();
    const found=entries.filter(r=>(!genre||r.genre===genre)&&
      [r.title,r.creator,r.game].join(" ").toLowerCase().includes(word));
    for(const b of $("genres").children){
      const active=!personal&&(genre?b.textContent===genre:b.id==="latest");
      b.classList.toggle("active",active);b.setAttribute("aria-pressed",active);
    }
    const old=window.scrollY;
    cards.replaceChildren();
    $("hallInfo").textContent=found.length+(personal?" 条":" 款");
    if(!found.length){
      const box=el("div","empty");
      box.append(icon("pad"),el("strong","",word||genre?"没有匹配的游戏":personal?"还没有生成记录":"还没有游戏"));
      const button=el("button","outline",word||genre?"查看全部游戏":"创作游戏");
      button.onclick=()=>{if(word||genre){filter.value="";category("")}else $("new").click()};
      box.append(button);cards.append(box);
    }
    let index=0;
    const append=()=>{
      for(const item of found.slice(index,pageSize)){
        const card=el("button","hallCard");
        card.disabled=item.status!=="ready";
        const art=el("div","poster");
        art.append(drawCover(item));
        const meta=el("div","cardMeta");
        if(personal){
          meta.append(el("span","","#"+item.id+" · "+actions[item.op]+" · "+states[item.status]));
        }else{
          meta.append(icon("person"),el("span","",item.creator),el("span","genre",item.genre));
        }
        const body=el("div","cardBody");
        body.append(el("strong","",item.title||item.game||"新游戏"),meta);
        if(personal)body.append(el("time","",clock.format(item.stamp*1000)));
        card.append(art,body);
        if(!card.disabled){
          const play=el("span","playDisc");play.append(icon("play"));art.append(play);
          card.title="试玩《"+item.title+"》";
          card.onclick=()=>launch(item);
        }
        cards.append(card);
      }
      index=pageSize;
      if(index<found.length){
        const more=el("button","outline nextPage","加载更多");
        more.onclick=()=>{more.remove();pageSize+=24;append()};
        cards.append(more);
      }
    };
    append();
    if(keep)window.scrollTo(0,old);
  }
  function catalog(data){
    entries=data.items.map(item=>({...item,...coverTheme(item)}));
    for(const b of $("genres").children){
      b.hidden=b.id!=="latest"&&!personal&&!entries.some(r=>r.genre===b.textContent);
    }
  }
  async function list(mine){
    const version=++serial;
    personal=mine;
    $("journal").classList.toggle("active",mine);
    $("journal").setAttribute("aria-pressed",mine);
    $("arcadeTitle").textContent=mine?"我的生成记录":"游戏大厅";
    filter.value="";entries=[];cards.replaceChildren();
    $("hallInfo").textContent="正在加载…";
    try{
      const data=await api(mine?"records":"hall");
      if(version!==serial)return;
      catalog(data);render();
    }catch(e){
      if(version!==serial)return;
      $("hallInfo").textContent=e.message;
      const retry=el("button","outline nextPage","重试");retry.onclick=()=>list(mine);cards.append(retry);
    }
  }
  async function sync(){
    if(!document.body.classList.contains("home")||personal||cabinet.open||document.hidden)return;
    const version=serial;
    try{
      const latest=entries.reduce((id,item)=>Math.max(id,item.id),0);
      const data=await api("hallSync",{latest:latest||null});
      if(version!==serial||data.unchanged)return;
      catalog(data);render(true);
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
  function route(home,push){
    document.body.classList.toggle("home",home);
    $("monitor").hidden=!(home&&admin&&$("monitor").dataset.allowed);
    if(!home&&$("stats").open)$("stats").close();
    $("newLabel").textContent=home?"创作游戏":"新建游戏";
    document.title=(home?"游戏大厅":$("name").textContent)+" · AGE Studio";
    const hash=home?"":"#studio";
    if(push&&location.hash!==hash)window.history.pushState(null,"",location.pathname+location.search+hash);
    window.scrollTo(0,home?lastScroll:0);
  }
  function open(push=true){
    wasRunning=player.running;
    if(wasRunning)player.pause();
    $("leaveHall").hidden=!(editorReady||sessionStorage.concept||sessionStorage.draft||sessionStorage.game);
    route(true,push);
    genre="";
    list(false).then(()=>{if(document.body.classList.contains("home"))window.scrollTo(0,lastScroll)});
    clearInterval(timer);
    if(shared)timer=setInterval(sync,10000);
  }
  function edit(push=true){
    if(!document.body.classList.contains("home"))return;
    lastScroll=window.scrollY;
    clearInterval(timer);identity(false);serial++;
    if(cabinet.open)cabinet.close();
    route(false,push);
    if(wasRunning&&player.paused&&!document.hidden)player.pause();
    wasRunning=false;
  }
  $("hall").onclick=()=>{if(!busy&&player)open()};
  window.addEventListener("popstate",()=>{
    if(!player||location.hash&&location.hash!=="#studio")return;
    if(location.hash==="#studio"){
      if(!busy)$("leaveHall").click();
      else edit(false);
    }
    else if(!document.body.classList.contains("home"))open(false);
  });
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
  document.addEventListener("click",e=>{
    if(!$("identity").hidden&&!e.target.closest("#creator,#identity"))identity(false);
  });
  document.addEventListener("keydown",e=>{if(e.key==="Escape")identity(false)});
  $("latest").onclick=()=>{filter.value="";category("")};
  $("journal").onclick=()=>{genre="";list(!personal)};
  filter.oninput=()=>render();
  return {open,edit};
})();
