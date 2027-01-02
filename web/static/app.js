"use strict";
const $=id=>document.getElementById(id);
function el(tag,cls,text){
  const node=document.createElement(tag);
  if(cls)node.className=cls;
  if(text!==undefined)node.textContent=text;
  return node;
}
const paths={
 pad:"M7 6h10q3 0 4 5l1 6q-1 4-4 2l-3-3H9l-3 3q-3 2-4-2l1-6q1-5 4-5Z M6 11h4m-2-2v4m8-3h.1m2 2H18",
 folder:"M3 6q0-2 2-2h5l2 3h7q2 0 2 2v9q0 2-2 2H5q-2 0-2-2z M3 10h18",
 plus:"M12 4v16M4 12h16",down:"m6 9 6 6 6-6",up:"M12 20V4m-7 7 7-7 7 7",
 play:"M6 4 20 12 6 20Z",pause:"M8 5v14M16 5v14",reset:"M4 11a8 8 0 1 1 2 7M4 4v7h7",
 film:"M3 5h18v14H3zM8 5v14m8-14v14M3 10h5m-5 4h5m8-4h5m-5 4h5",
 full:"M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5",volume:"M3 9h4l5-5v16l-5-5H3zM16 8q4 4 0 8m3-11q6 7 0 14",
 mute:"M3 9h4l5-5v16l-5-5H3zm13 1 5 5m0-5-5 5",
 spark:"M10 4q1 8 8 9-7 1-8 9-1-8-8-9 7-1 8-9ZM19 2v6m-3-3h6M4 3v4M2 5h4",
 file:"M5 4q0-2 2-2h7l5 5v13q0 2-2 2H7q-2 0-2-2zM14 2v6h5M9 12h6m-6 4h5",
 dots:"M5 12h.3M12 12h.3M19 12h.3",mouse:"M5 10a7 7 0 0 1 14 0v4a7 7 0 0 1-14 0zM12 7v4",
 arrow:"M5 19 19 5M6 5h13v13",chat:"M3 6q0-3 3-3h12q3 0 3 3v9q0 3-3 3H9l-6 4zM7 9h10M7 13h6",
 code:"m7 6-6 6 6 6m10-12 6 6-6 6M14 3l-4 18",save:"M4 3h13l4 4v14H3V3zM8 3v6h8V3M7 21v-8h10v8",
 x:"m5 5 14 14M19 5 5 19",download:"M12 2v13m-5-5 5 5 5-5M3 15v5h18v-5",
 history:"M3 11a9 9 0 1 1 1 6M3 4v7h7m2-4v6l4 2",
 gauge:"M3 18a10 10 0 1 1 18 0H3zm9-4 5-5M12 14h.3",
 palette:"M12 3a9 9 0 1 0 0 18q3 0 2-3t3-3q5 0 4-5-2-7-9-7M7 12h.4m1-4h.4m4-2h.4m3 3h.4",
 bolt:"M14 2 4 14h7l-1 8 10-12h-7z",layers:"m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5"
};
function icon(name){
  const i=el("i");
  i.innerHTML='<svg viewBox="0 0 24 24" fill="'+(name==="play"?"currentColor":"none")+'" stroke="currentColor" stroke-width="'+(name==="dots"?3.5:1.7)+'" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+paths[name]+'"/></svg>';
  return i;
}
document.querySelectorAll("[data-icon]").forEach(i=>i.replaceWith(icon(i.dataset.icon)));
let abi,library=[],player,pkg,draft="",concept="",brief={},rounds=0,history=[],mode="discuss",busy=false;
const labels={idea:"核心创意",play:"玩法与规则",controls:"操作方式",flow:"目标与进程",visual:"美术与动画",audio:"声音设计",notes:"其他要求"};
const stages={queued:"已记录需求，正在排队",review:"DeepSeek 正在审核游戏话题",start:"正在处理",discuss:"正在整理创意",generate:"正在编写游戏",simulation:"正在实现玩法和回放",presentation:"正在制作美术、动画和音效",repair:"正在修复验证问题",test:"正在进行多组试玩",validate:"正在验证游戏与回放"};
let toastTimer;
function toast(text){
  $("toast").hidden=false;$("toast").textContent=text;
  clearTimeout(toastTimer);toastTimer=setTimeout(()=>$("toast").hidden=true,4000);
}
async function api(op,data={}){
  const res=await fetch("/api",{method:"POST",headers:{"Content-Type":"application/json","X-Age":"studio"},body:JSON.stringify({...data,op})});
  const body=await res.json();
  if(body.error||!res.ok)throw Error(body.error||"工作台未响应");
  return body;
}
function lock(value){
  busy=value;
  for(const id of ["hall","library","switch","new","send","apply","save","discard","mode","test","visualTest","connection"])$(id).disabled=value;
  if(!admin||shared)$("connection").disabled=true;
  $("working").hidden=!value;
  $("progress").textContent=stages.start+"…";
}
async function task(op,data){
  const {id}=await api(op,data);
  sessionStorage.ageTask=id;
  return poll(id);
}
async function poll(id){
  const start=Date.now();
  while(true){
    await new Promise(resolve=>setTimeout(resolve,500));
    const job=await api("poll",{id});
    if(job.done){delete sessionStorage.ageTask;return job.data}
    $("progress").textContent=(stages[job.stage]||stages.start)+" · "+Math.round((Date.now()-start)/1000)+" 秒";
  }
}
function tab(plan){
  $("log").hidden=plan;$("plan").hidden=!plan;
  $("chatTab").classList.toggle("active",!plan);$("planTab").classList.toggle("active",plan);
}
function say(who,text,remember=true){
  const row=el("div","turn"),me=who==="我";
  if(!me){
    const header=el("div","by"),avatar=el("span","bot");
    if(who==="AGE 助手"){
      avatar.innerHTML='<svg viewBox="0 0 24 24" fill="#c3a5ff"><path d="M10 2h4v3h-1v2h6v2h2v3h2v5h-2v2h-2v2H5v-2H3v-2H1v-5h2V9h2V7h6V5h-1Z"/><path d="M6 11h12v6H6z" fill="#2b2146"/><path fill="#f3edff" d="M8 12h2v3H8zm6 0h2v3h-2z"/></svg>';
    }else avatar.append(icon("gauge"));
    header.append(avatar,el("span","",who),el("small","when",new Date().toLocaleTimeString("zh-CN",{hour:"2-digit",minute:"2-digit",hour12:false})));
    row.append(header);
  }
  row.append(el("div",me?"bubble me":"bubble",text));
  $("log").append(row);$("log").scrollTop=$("log").scrollHeight;
  if(remember)history=[...history,{role:who,text:text.slice(0,1400)}].slice(-8);
}
function welcome(){
  const title=pkg?.game.title;
  say("AGE 助手",title?"《"+title+"》已经可以试玩了！\n想给它加点新玩法，还是换一种美术风格？我们可以先聊聊，再动手修改。":"想做一款什么样的游戏？说说你最想让玩家体验的瞬间，我们一起把它变成可以玩的作品。",false);
  const hints=el("div","hints");
  hints.append(el("p","",title?"试试这些修改":"从一个点子开始"));
  const suggestions=!title?["做一个靠回声探索遗迹的游戏","设计一座会漂浮的空中花园","用节奏控制机甲拳击"]:pkg.game.id==="star-candy"?["加入连击奖励和特殊糖果","换成梦幻的海底世界","让消除特效和音效更有冲击力"]:["加入逐渐升级的挑战关卡","换成复古像素风格","加强操作反馈和音效"];
  suggestions.forEach((text,i)=>{
    const btn=el("button","suggestion");
    btn.append(icon(["pad","palette","bolt"][i]),el("span","",text),icon("arrow"));
    btn.onclick=()=>{if(!busy){$("message").value=text;$("message").focus();updateActions()}};
    hints.append(btn);
  });
  $("log").append(hints);
}
function renderPlan(){
  for(const id of ["plan","blueprint"]){
    const pane=$(id);pane.replaceChildren();
    if(id==="blueprint")pane.append(icon("spark"));
    pane.append(el("h2","",brief.title||pkg?.game.title||"从一个想法开始"));
    const info=Object.keys(brief).length?brief:pkg?{controls:pkg.game.controls}:{};
    if(!Object.keys(brief).length)pane.append(el("p","","在对话中聊聊玩法、画面和声音，创意助手会把决定整理到这里。"));
    for(const [key,label] of Object.entries(labels))if(info[key])pane.append(el("h3","",label),el("p","",info[key]));
  }
}
function updateActions(){
  const proposal=(!!Object.keys(brief).length&&(!draft||!!concept))||(!pkg&&!!$("message").value.trim());
  $("actions").hidden=!draft&&!proposal;
  $("save").hidden=$("discard").hidden=!draft;
  $("apply").hidden=!proposal;
  $("apply").querySelector("span").textContent=pkg?"按方案修改":"生成游戏";
  $("draftMark").hidden=!draft;
  $("test").disabled=$("visualTest").disabled=busy||!pkg;$("export").disabled=!pkg;
}
function setMode(value){
  mode=value;
  const talk=value==="discuss";
  $("mode").replaceChildren(icon(talk?"chat":"code"),el("span","",talk?"讨论":"开发"),icon("down"));
  $("message").placeholder=talk?"聊聊你的游戏创意，或提出修改…":pkg?"描述这次要修改的内容…":"描述想制作的游戏…";
  $("send").title=talk?"发送并讨论方案":pkg?"开发并验证修改":"直接生成游戏";
  $("modes").hidden=true;
}
function status(){
  const p=player;
  const label=p.error||(!p.ready?"正在打开游戏…":p.paused?"已暂停 · 点击继续":p.replay&&!p.running?"回放结束 · 再看一次":"");
  if($("cover").textContent!==label)$("cover").textContent=label;
  $("cover").hidden=!label;
  $("pause").disabled=!p.ready||(!p.running&&!p.paused);
  const pauseText=p.paused?"继续":"暂停";
  if($("pause").title!==pauseText){$("pause").title=pauseText;$("pause").replaceChildren(icon(p.paused?"play":"pause"))}
  $("play").classList.toggle("active",!p.replay);
  $("replay").classList.toggle("active",p.replay);
  $("game").dataset.ms=p.ms;
  $("game").dataset.result=p.result;
}
function showGame(next){
  pkg=next;
  for(const id of ["tools","arena","help"])$(id).hidden=!pkg;
  $("blueprint").hidden=!!pkg;
  $("name").textContent=pkg?pkg.game.title:brief.title||"新创意";
  document.title=$("name").textContent+" · AGE Studio";
  if(pkg){
    $("controls").textContent=pkg.game.controls;$("controls").title=pkg.game.controls;
    player.load(pkg);
  }else player.stop();
  renderPlan();updateActions();
}
let conversationKey=crypto.randomUUID();
function start(next,mem={}){
  conversationKey=crypto.randomUUID();
  draft=mem.draft||"";concept=mem.concept||"";history=[];rounds=mem.rounds||0;brief=mem.brief||{};
  $("message").value="";$("log").replaceChildren();tab(false);setMode(draft?"author":"discuss");showGame(next);
  if(mem.history?.length){for(const item of mem.history)say(item.role,item.text)}
  else welcome();
  if(mem.reply)say("本地工具",mem.reply,false);
  if(next&&!draft)sessionStorage.game=next.game.id;
  if(draft)sessionStorage.draft=draft;else delete sessionStorage.draft;
  if(concept)sessionStorage.concept=concept;else delete sessionStorage.concept;
}
async function select(item){
  if(busy)return;
  $("shelf").close();lock(true);
  try{
    if(item.kind==="saved")start((await api("load",{game:item.game})).pkg);
    else {
      const res=await task("resume",item);
      start(res.pkg||null,{...res,...res.memory});
    }
  }catch(e){toast(e.message)}
  finally{lock(false);updateActions()}
}
async function run(op,visual=false){
  if(busy)return;
  const msg=$("message").value.trim();
  if(!msg&&op==="discuss")return $("message").focus();
  tab(false);
  const request={game:pkg?.game.id||"",revision:pkg?.revision,draft,concept,brief,rounds,session:conversationKey,archiveNotice:1};
  const previousHistory=history;
  if(op==="playtest")request.visual=visual;
  if(op==="author"||op==="generate"||op==="discuss"){
    request.expectedProvider=aiConfig.provider;
    request.message=msg||(pkg?"根据讨论方案完成修改":"按当前方案生成完整游戏");
    if(op==="author")request.state=player.summary
    $("log").querySelector(".hints")?.remove();
    say("我",request.message);$("message").value="";
  }
  lock(true);
  try{
    const data=await task(op,request);
    if(data.brief){
      brief=data.brief;concept=data.concept;rounds++;
      sessionStorage.concept=concept;
      if(!pkg)$("name").textContent=brief.title||"新创意";
      renderPlan();
    }
    if(data.pkg){
      draft=data.draft||"";brief={};concept="";rounds=0;
      showGame(data.pkg);setMode(draft?"author":"discuss");
      delete sessionStorage.concept;
      if(draft)sessionStorage.draft=draft;
      else{delete sessionStorage.draft;sessionStorage.game=pkg.game.id}
    }
    const local=["commit","playtest"].includes(op);
    say(local?"本地工具":"AGE 助手",data.reply,!local);
    if(data.usage?.length){
      const tokens=data.usage.reduce((n,r)=>n+r.input+r.output,0);
      const estimate=data.estimatedUsd!=null?" · 约 US$"+data.estimatedUsd.toFixed(4):data.estimatedCny?" · 约 ¥"+data.estimatedCny.join("–"):"";
      say("本地工具",data.usage.length+" 次 "+aiNames[aiConfig.provider]+" 请求 · "+tokens.toLocaleString()+" tokens"+estimate,false);
    }
    if(data.pkg&&["generate","author"].includes(op))toast("已加入游戏大厅，生成记录已保存");
    if(data.pkg&&matchMedia("(max-width:780px)").matches)window.scrollTo({top:0,behavior:"smooth"});
  }catch(e){
    if(request.message){
      history=previousHistory;
      if(!$("message").value)$("message").value=msg;
    }
    delete sessionStorage.ageTask;
    say("本地提示",e.message,false);
  }finally{lock(false);updateActions()}
}
function submit(){
  const input=$("message").value.trim();
  if(busy||!input)return $("message").focus();
  if(pkg&&!draft&&/(?:新建|制作|创作|开发|设计|做)(?:一款|一个|个|一部).*游戏/.test(input)&&!/(?:当前|这款|这个游戏|基于)/.test(input)){
    const prev=mode;start(null);setMode(prev);$("message").value=input;
  }
  if(mode==="discuss"&&(Object.keys(brief).length||history.length)&&/^(?:好[，, ]*)?(?:直接|现在|按方案)?(?:开始制作|生成游戏|开始开发|按方案修改)[吧！!。]*$/.test(input)){
    return run(pkg?"author":"generate");
  }
  run(mode==="discuss"?"discuss":pkg?"author":"generate");
}
function group(kind){
  $("groups").replaceChildren();$("list").replaceChildren();
  for(const [key,label] of Object.entries({saved:"已保存",draft:"草稿",concept:"创意方案",version:"历史版本"})){
    const button=el("button",key===kind?"active":"",label+" "+library.filter(x=>x.kind===key).length);
    button.onclick=()=>group(key);$("groups").append(button);
  }
  for(const item of library.filter(x=>x.kind===kind)){
    const card=el("button");
    card.append(el("strong","",item.title),el("p","",item.detail),el("small","",item.stamp||"打开游戏 →"));
    card.onclick=()=>select(item);$("list").append(card);
  }
  if(!$("list").children.length)$("list").append(el("p","","这里还没有记录。"));
}
async function openLibrary(kind="saved"){
  if(busy)return;
  try{
    library=(await api("library")).items;group(kind);
    if(player.running)player.pause();
    $("shelf").showModal();
  }catch(e){toast(e.message)}
}
$("play").onclick=()=>{if(player.replay)player.load(pkg);else if(player.paused)player.pause();$("game").focus()};
$("replay").onclick=()=>player.load(pkg,true);
$("pause").onclick=()=>player.pause();
$("cover").onclick=()=>player.paused?player.pause():player.load(pkg,player.replay);
$("sound").onclick=()=>{player.mute();$("sound").replaceChildren(icon(player.muted?"mute":"volume"));$("sound").title=player.muted?"打开声音":"关闭声音"};
$("reset").onclick=()=>player.load(pkg,player.replay);
$("fullscreen").onclick=async()=>{
  if(document.fullscreenElement)return document.exitFullscreen();
  try{await $("stage").requestFullscreen()}catch{$("stage").classList.toggle("expanded")}
};
$("close").onclick=()=>$("shelf").close();
$("shelf").onclick=e=>{
  const box=$("shelf").getBoundingClientRect();
  if(e.target===$("shelf")&&(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom))$("shelf").close();
};
$("switch").onclick=$("library").onclick=()=>openLibrary();
$("history").onclick=()=>openLibrary("version");
$("more").onclick=()=>{$("menu").hidden=!$("menu").hidden};
$("mode").onclick=()=>{$("modes").hidden=!$("modes").hidden};
$("talk").onclick=()=>setMode("discuss");$("make").onclick=()=>setMode("author");
document.addEventListener("click",e=>{
  if(!e.target.closest("#more"))$("menu").hidden=true;
  if(!e.target.closest("#mode"))$("modes").hidden=true;
  if(e.target.closest(".tools button")&&document.activeElement instanceof HTMLButtonElement)document.activeElement.blur();
});
document.addEventListener("keydown",e=>{if(e.key==="Escape"){$("modes").hidden=$("menu").hidden=true;$("stage").classList.remove("expanded")}});
$("chatTab").onclick=()=>tab(false);$("planTab").onclick=()=>tab(true);
$("new").onclick=()=>{start(null);$("message").focus()};
$("discard").onclick=()=>{if(sessionStorage.game)select({game:sessionStorage.game,kind:"saved"});else start(null)};
$("send").onclick=submit;$("test").onclick=()=>run("playtest");
$("visualTest").onclick=()=>run("playtest",true);
$("apply").onclick=()=>run(pkg?"author":"generate");$("save").onclick=()=>run("commit");
$("message").oninput=updateActions;
$("message").onkeydown=e=>{
  if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();submit()}
};
let aiConfig,admin=false,shared=false;
const presets={"deepseek-flash":"DeepSeek Flash","deepseek-v4-pro":"DeepSeek V4 Pro"};
for(const id of ["chatModel","codeModel"])for(const [model,label] of Object.entries(presets))$(id).add(new Option(label,model));
const aiNames={openai:"Astra 6.3 · 中",deepseek:"DeepSeek",codex_api:"Codex API",codex:"Codex CLI"};
function connection(data){
  aiConfig=data.ai;
  const service=aiConfig.provider;
  const ready=service==="deepseek"?aiConfig.saved||aiConfig.env:
    service==="openai"?aiConfig.openaiSaved||aiConfig.openaiEnv:
    data.codex&&(service==="codex"||aiConfig.codexSaved||aiConfig.codexEnv);
  $("connection").classList.toggle("ready",!!ready);
  $("connection").replaceChildren(el("b"),aiNames[service]+(ready?"":" · 未配置")+(admin&&!shared?" · AI 设置":" · 工作台共享"));
}
function aiFields(){
  const service=$("provider").value;
  const ds=service==="deepseek",direct=service==="openai";
  const saved=ds?aiConfig.saved:direct?aiConfig.openaiSaved:aiConfig.codexSaved;
  const fromEnv=ds?aiConfig.env:direct?aiConfig.openaiEnv:aiConfig.codexEnv;
  const envName=ds?"DEEPSEEK_API_KEY":direct?"OPENAI_API_KEY":"CODEX_API_KEY 或 OPENAI_API_KEY";
  $("keyFields").hidden=service==="codex";
  $("testKey").textContent=service==="codex"?"查询额度":"测试连接";
  $("cliHint").hidden=service!=="codex";
  $("dsFields").hidden=!ds;
  $("openaiFields").hidden=!direct;
  $("codexFields").hidden=service!=="codex_api";
  $("forgetKey").hidden=service==="codex"||!saved;
  $("secret").disabled=!aiConfig.canStore;
  $("secret").placeholder=saved?"已加密保存，留空保留原密钥":fromEnv?"已读取环境变量":ds?"填写 DeepSeek API Key":"填写 OpenAI API Key";
  $("keyHint").textContent=aiConfig.canStore?"密钥由 Windows 加密保存在本机，不写入项目或导出文件。":"请在启动 AGE 前设置 "+envName+"。";
  $("aiResult").textContent="";
}
async function openAISettings(){
  if(!admin||shared||busy||$("ai").open)return;
  try{
    connection(await api("aiStatus"));
    $("provider").value=aiConfig.provider;
    $("reserve").value=aiConfig.reserve||0;
    $("codexModel").value=aiConfig.codexModel||"";
    $("chatModel").value=aiConfig.chat;$("codeModel").value=aiConfig.code;
    aiFields();$("ai").showModal();
  }catch(e){toast(e.message)}
}
$("connection").onclick=openAISettings;
$("provider").onchange=()=>{$("secret").value="";aiFields()};
$("aiClose").onclick=()=>$("ai").close();
$("ai").onclose=()=>{$("secret").value="";if(location.hash==="#ai")window.history.replaceState(null,"",location.pathname)};
async function configureAI(op){
  const config={provider:$("provider").value,chat:$("chatModel").value,code:$("codeModel").value,
    reserve:$("provider").value==="codex"?$("reserve").valueAsNumber:aiConfig.reserve,
    codexModel:$("provider").value==="codex_api"?$("codexModel").value.trim():aiConfig.codexModel};
  const keyName=config.provider==="deepseek"?"DeepSeek":"OpenAI";
  const change=aiConfig.provider===config.provider?"并切回 Codex 本机登录":"";
  if(op==="aiForget"&&!confirm("移除本机保存的 "+keyName+" 密钥"+change+"？"))return;
  const result=$("aiResult");
  result.classList.remove("warn");
  result.textContent=op==="aiQuota"?"正在查询订阅额度…":op==="aiTest"?"正在测试连接…":"正在保存…";
  const controls=$("ai").querySelectorAll("button,select,input");
  controls.forEach(x=>x.disabled=true);
  $("ai").oncancel=e=>e.preventDefault();
  try{
    const data=await api(op,{config,key:config.provider!=="codex"&&op!=="aiForget"?$("secret").value.trim():""});
    if(op==="aiQuota"){
      result.textContent=data.windows.map(({minutes,remaining})=>{
        const label=!minutes?"当前周期":minutes===10080?"每周":minutes%60===0?minutes/60+" 小时":minutes+" 分钟";
        return label+"剩余 "+remaining+"%";
      }).join(" · ");
    }
    else if(op==="aiTest")result.textContent=(presets[data.model]||data.model)+" 连接成功";
    else{connection(data);$("ai").close();toast(op==="aiForget"?"已移除本机密钥":"AI 设置已保存")}
  }catch(e){result.textContent=e.message;result.classList.add("warn")}
  finally{
    controls.forEach(x=>x.disabled=false);$("secret").disabled=!aiConfig.canStore;
    $("ai").oncancel=null;
  }
}
$("testKey").onclick=()=>configureAI($("provider").value==="codex"?"aiQuota":"aiTest");
$("saveAI").onclick=()=>configureAI("aiSave");
$("forgetKey").onclick=()=>configureAI("aiForget");
async function init(){
  lock(true);
  try{
    const data=await api("init");abi=data.abi;library=data.items;
    if(!data.creatorId){
      $("notice").textContent="旧服务仍在运行。请重新打开 Web.cmd 或 Web.command 进入带话题审核的游戏大厅。";
      $("message").disabled=true;
      return;
    }
    admin=data.admin;shared=!!data.shared;
    if(shared){
      if(sessionStorage.account!==data.creator){
        for(const key of ["game","concept","draft","ageTask"])sessionStorage.removeItem(key);
      }
      sessionStorage.account=data.creator;
    }
    $("monitor").hidden=!(admin&&data.monitor);
    $("creator").textContent=data.creator+" ▾";
    $("identityHelp").textContent="本机创作者编号 "+data.creatorId+"，身份保存在当前浏览器。恢复旧身份时，在 AGE 目录执行 Web.cmd --recover 旧编号（macOS 源码使用 python3 agent/webstudio.py --recover 旧编号）。输入恢复码后，旧浏览器身份失效，当前页面会刷新。";
    $("openTranscripts").hidden=!(admin&&data.archive);
    $("notice").title="本机管理员可以按浏览器身份查看提交的消息、回复、拦截结果、代码与修复过程。请勿在对话中输入密钥或隐私信息。DeepSeek 审核本轮消息、方案、作品名和近期对话。大厅分享可玩版本，不含聊天记录。";
    if(shared){
      $("identityHelp").textContent="当前账号 "+data.creator+"，大厅对其他玩家显示创作者 "+String(data.creatorId).padStart(3,"0")+"。更换设备后，用同一账号登录即可继续。";
      $("recover").hidden=$("recoveryCode").hidden=true;
      $("notice").textContent="发送后，服务器按账号保存对话与代码，管理员可查看。DeepSeek 审核话题，验证通过即共享可玩版本。";
      $("notice").title="请勿输入密钥或隐私信息。审核和创作服务会收到相关需求、近期对话或项目资料。大厅的可玩版本包含运行代码，不含对话记录。";
    }
    if(!data.archive)$("notice").textContent="当前服务版本较旧，请重启网页工作台后启用对话存档。";
    player=new Player($("game"),abi,"/vm.js",status);
    connection(data);
    const saved=library.filter(x=>x.kind==="saved");
    const item=saved.find(x=>x.game===sessionStorage.game)||saved.find(x=>x.game==="star-candy")||saved[0];
    const stored=library.find(i=>i.kind==="concept"&&i.token===sessionStorage.concept)
      ||library.find(i=>i.kind==="draft"&&i.token===sessionStorage.draft);
    if(stored&&!sessionStorage.ageTask){
      const data=await task("resume",stored);
      start(data.pkg||null,{...data,...data.memory});
    }else start(item?(await api("load",{game:item.game})).pkg:null);
    if(sessionStorage.ageTask){
      const result=await poll(sessionStorage.ageTask);
      if(result.pkg)start(result.pkg,result);
      else if(result.brief)start(null,result);
      else if(result.reply)say("本地工具",result.reply,false);
    }
  }catch(e){
    delete sessionStorage.ageTask;
    if(player&&!pkg)start(null);
    toast(e.message);
  }
  finally{if(!$("message").disabled){lock(false);updateActions()}else $("working").hidden=true}
}
init().then(()=>{
  if(location.hash==="#ai")openAISettings();
  if(location.hash==="#monitor"&&!$("monitor").hidden){
    if($("monitor").onclick)$("monitor").click();
    else window.addEventListener("DOMContentLoaded",()=>$("monitor").click(),{once:true});
  }
});
