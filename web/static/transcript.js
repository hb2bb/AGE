"use strict";
const aiNames={openai:"Astra 6.3 · 中",deepseek:"DeepSeek",codex_api:"Codex API",codex:"Codex CLI"};
let showTranscript;
(()=>{
  const chats=$("transcripts"),code=$("turnCode"),list=$("threadList"),log=$("threadLog");
  const filter=$("actorFilter"),search=$("chatFilter"),files=$("fileChoice");
  const op={discuss:"创意讨论",generate:"生成游戏",author:"修改游戏",commit:"保存游戏",playtest:"自动试玩"};
  const state={pending:"处理中",failed:"失败",blocked:"已拦截",interrupted:"已中断"};
  const phases={simulation:"玩法与测试",presentation:"美术与表现",cover:"专属封面",repair:"自动修复",author:"项目修改"};
  const when=t=>new Date(t*1000).toLocaleString("zh-CN",{hour12:false});
  let items=[],selected=null,request=0,detail=0,inspection=0,content={};
  function showFile(){
    const text=content[files.value]||"";
    if($("codeModes").querySelector(".active")?.textContent==="本轮差异"){
      const block=document.createDocumentFragment();
      for(const line of text.split("\n")){
        const style=line.startsWith("@@")?"range":line.startsWith("+")?"added":line.startsWith("-")?"removed":"";
        block.append(el("span",style,line+"\n"));
      }
      $("fileBody").replaceChildren(block);
    }else $("fileBody").textContent=text;
    $("fileBody").scrollTop=0;
    $("sourceInfo").textContent=text.split("\n").length+" 行";
  }
  files.onchange=showFile;
  function display(group,button){
    content=group;
    for(const b of $("codeModes").children)b.classList.toggle("active",b===button);
    files.replaceChildren(...Object.keys(group).map(key=>new Option(key,key)));
    files.hidden=!files.length;
    if(files.length)showFile();
    else{$("fileBody").textContent="本次修改未改变文件内容。";$("sourceInfo").textContent=""}
  }
  async function inspect(turn){
    const version=++inspection;
    $("codeHeading").textContent="记录 #"+turn.id+" · "+op[turn.op];
    $("codeModes").replaceChildren();files.replaceChildren();files.hidden=true;
    $("sourceInfo").textContent="";$("fileBody").textContent="正在读取本轮内容…";
    code.showModal();
    try{
      const result=await api("turnSource",{id:turn.id});
      if(inspection!==version||!code.open)return;
      function section(label,group){
        const btn=el("button","",label);
        btn.onclick=()=>display(group,btn);$("codeModes").append(btn);
      }
      if(turn.hasSource)section("完整源码",result.files);
      if(turn.op==="author"&&turn.hasSource)section("本轮差异",result.changes);
      if(result.brief)section("创意方案",{"方案.json":JSON.stringify(result.brief,null,2)});
      if(result.steps.length){
        const outputs={};
        result.steps.forEach((step,i)=>{
          const tag=(i+1)+" · "+phases[step.stage];
          outputs[tag+" · 返回内容"]=JSON.stringify({reply:step.reply,patch:step.patch},null,2);
          for(const [key,file] of Object.entries({simulation:"simulation.js",view:"view.js",art:"assets.js",cover:"cover.js"})){
            if(typeof step.patch[key]==="string")outputs[tag+" · "+file]=step.patch[key];
          }
        });
        section("生成过程",outputs);
      }
      $("codeModes").firstElementChild?.click();
    }catch(e){if(inspection===version)$("fileBody").textContent=e.message}
  }
  function message(role,text,cls){
    const node=el("section","archiveText "+cls);
    node.append(el("small","",role),el("div","",text));return node;
  }
  let target;
  async function openThread(id){
    const version=++detail;
    selected=id;
    for(const b of list.children)b.classList.toggle("active",b.dataset.id===String(id));
    log.textContent="正在读取对话…";
    try{
      const data=await api("conversation",{id});
      if(version!==detail||!chats.open)return;
      const fragment=document.createDocumentFragment();
      const item=items.find(r=>r.id===id);
      fragment.append(el("h3","",item.title+" · "+item.actor));
      for(const row of data.items){
        const block=el("article","archiveTurn");
        if(row.id===target)block.classList.add("linkedTurn");
        const label=["#"+row.id,when(row.stamp),op[row.op],aiNames[row.service],state[row.status]].filter(Boolean);
        block.append(el("div","archiveMeta",label.join(" · ")));
        if(row.message)block.append(message(item.actor,row.message,"person"));
        if(row.reply)block.append(message(row.status!=="ready"?"本地提示":row.service?"AGE 助手":"本地工具",row.reply,"assistant"));
        if(row.hasSource||row.hasSteps||row.hasBrief){
          const btn=el("button","outline",row.hasSource?"查看源码":row.hasSteps?"查看生成过程":"查看方案");
          btn.prepend(icon(row.hasBrief?"file":"code"));btn.onclick=()=>inspect(row);block.append(btn);
        }
        fragment.append(block);
      }
      log.replaceChildren(fragment);log.scrollTop=0;
      log.querySelector(".linkedTurn")?.scrollIntoView({block:"center"});
    }catch(e){if(version===detail)log.textContent=e.message}
  }
  function draw(){
    const word=search.value.trim().toLowerCase();
    const rows=items.filter(item=>(!filter.value||String(item.uid)===filter.value)&&
      (item.title+" "+item.actor).toLowerCase().includes(word));
    list.replaceChildren();$("chatCount").textContent=rows.length+" 个会话";
    for(const row of rows){
      const btn=el("button");
      btn.dataset.id=row.id;
      btn.append(el("small","",row.actor+" · "+row.turns+" 轮"),el("strong","",row.title),
        el("time","",when(row.stamp)));
      btn.onclick=()=>openThread(row.id);list.append(btn);
    }
    if(!rows.length){
      detail++;log.textContent=items.length?"没有符合筛选条件的会话。":"暂无对话。从启用存档后开始记录。";
      return;
    }
    openThread(rows.find(r=>r.id===selected)?.id||rows[0].id);
  }
  async function load(){
    const version=++request;
    $("chatCount").textContent="正在刷新…";
    try{
      const data=await api("conversations");
      if(version!==request||!chats.open)return;
      const previous=filter.value;
      items=data.items;
      const actors=new Map(items.map(r=>[r.uid,r.actor]));
      filter.replaceChildren(new Option("全部创作者",""));
      for(const [id,label] of [...actors].sort((a,b)=>a[0]-b[0]))filter.add(new Option(label,id));
      if(actors.has(Number(previous)))filter.value=previous;
      draw();
    }catch(e){if(version===request)$("chatCount").textContent=e.message}
  }
  showTranscript=(thread,turn)=>{
    selected=thread;target=turn;
    chats.showModal();load();
  };
  $("openTranscripts").onclick=()=>showTranscript();
  $("reloadChats").onclick=load;filter.onchange=draw;search.oninput=draw;
  $("closeChats").onclick=()=>chats.close();$("closeCode").onclick=()=>code.close();
  code.onclose=()=>{
    inspection++;content={};$("fileBody").textContent="";$("codeModes").replaceChildren();files.replaceChildren();
  };
  chats.onclose=()=>{
    request++;detail++;items=[];selected=null;search.value="";
    list.replaceChildren();log.replaceChildren();filter.replaceChildren();
  };
})();
