"use strict";
(()=>{
  const dialog=$("stats");
  const fmt=n=>(n||0).toLocaleString("zh-CN");
  const time=t=>new Date(t*1000).toLocaleString("zh-CN",{month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit",hour12:false});
  const ops={visit:"打开工作台",hall:"浏览大厅",arcade:"打开试玩",discuss:"讨论",generate:"生成",author:"修改",commit:"保存",playtest:"自动测试",resume:"恢复"};
  const outcomes={ready:"成功",failed:"失败",blocked:"已拦截",unchanged:"无改动",pending:"处理中",interrupted:"已中断"};
  let data,range=7,view="recent",serial=0,timer,pausedPlayer;
  const numbers=[["visitors","访客人数"],["visit","访问次数"],["messages","AI 交互"],["discuss","讨论"],["blocked","话题拦截"],
    ["generate","生成请求"],["created","生成成功"],["author","修改请求"],["updated","修改成功"],["saved","保存成功"],["hall","浏览大厅"],["arcade","打开试玩"],["playtest","自动测试"]];
  function chart(){
    if(!data)return;
    const key=$("statSeries").value;
    const list=data.daily,values=list.map(d=>d[key]||0);
    const max=Math.max(1,...values),high=120;
    const make=(kind,attrs,text)=>{
      const n=document.createElementNS("http://www.w3.org/2000/svg",kind);
      for(const [a,v] of Object.entries(attrs))n.setAttribute(a,v);
      if(text!==undefined)n.textContent=text;
      return n;
    };
    const w=Math.max(320,$("trend").clientWidth);
    const svg=make("svg",{viewBox:"0 0 "+w+" 178",role:"img","aria-label":list.map((d,i)=>d.day+" "+values[i]).join("，")});
    const step=(w-40)/values.length,bw=Math.min(46,step*.59);
    const ticks=[...new Set([0,Math.round(max/2),max])];
    for(const n of ticks){
      const y=144-high*n/max;
      svg.append(make("line",{x1:34,x2:w-3,y1:y,y2:y,stroke:"#383945"}),make("text",{x:26,y:y+4,"text-anchor":"end"},fmt(n)));
    }
    values.forEach((value,i)=>{
      const x=34+step*(i+.5),h=high*value/max;
      const col=make("g",{}),title=list[i].day+" · "+fmt(value);
      col.append(make("title",{},title),make("rect",{x:x-step/2,y:0,width:step,height:148,fill:"transparent"}));
      col.append(make("rect",{x:x-bw/2,y:144-Math.max(h,2),width:bw,height:Math.max(h,2),rx:Math.min(4,bw/3),fill:value?(i===values.length-1?"#72dfbd":"#b59afe"):"#5b586a"}));
      if(step>33&&value)col.append(make("text",{x,y:136-h,"text-anchor":"middle"},fmt(value)));
      if(i===values.length-1||(!(i%Math.ceil(42/step))&&(values.length-1-i)*step>=37))
        col.append(make("text",{x,y:166,"text-anchor":"middle"},list[i].day.slice(5).replace("-","/")));
      svg.append(col);
    });
    $("trend").replaceChildren(svg);
  }
  function table(){
    if(!data)return;
    const box=$("statTable"),rows=data[view],grid=el("table");
    const headings=view==="users"?["身份","访问","AI 交互","拦截","新游戏","修改成功","打开试玩","最近活动"]:
      view==="games"?["作品","打开试玩","试玩人数","修改成功","保存成功","最近活动"]:
      ["时间","身份","操作","作品","状态","服务","耗时"];
    const head=grid.createTHead().insertRow(),body=grid.createTBody();
    for(const field of headings)head.append(el("th","",field));
    for(const row of rows){
      const line=body.insertRow();
      const cells=view==="users"?[row.actor,...["visit","messages","blocked","created","updated","arcade"].map(k=>fmt(row[k])),time(row.last)]:
        view==="games"?[row.title,fmt(row.opens),fmt(row.players),fmt(row.updates),fmt(row.saves),row.stamp?time(row.stamp):"本期无活动"]:
        [time(row.stamp),row.actor,ops[row.op],row.title||"—",outcomes[row.status],aiNames[row.service]||"—",row.seconds==null?"—":row.seconds.toFixed(1)+" 秒"];
      for(const [i,val] of cells.entries()){
        const cell=line.insertCell();cell.textContent=val;cell.title=val;
        if(row.status&&i===4)cell.className="stat-"+row.status;
      }
    }
    if(!rows.length)box.replaceChildren(el("p","empty","所选范围内暂无记录。"));
    else box.replaceChildren(grid);
  }
  function render(){
    const {counts:c,results:r,spend:s,live}=data;
    const status=live?live.actor+" · "+ops[live.op]+" · "+(stages[live.stage]||"正在处理")+" "+Math.max(0,Math.round(data.stamp-live.started))+" 秒":"当前没有制作任务";
    $("statStatus").textContent=status+(data.queued?"　·　排队 "+data.queued+" 人":"")+"　·　"+time(data.stamp)+" 更新，每 15 秒刷新"+(data.writeErrors?"　·　有统计写入失败，数据可能不完整":"");
    const cards=[
      ["访客人数",c.visitors,"页面访问 "+fmt(c.visit)+" 次"],
      ["AI 交互",c.messages,"讨论 "+fmt(c.discuss)+" · 拦截 "+fmt(c.blocked)],
      ["生成新游戏",c.created,"发起制作 "+fmt(c.authors)+" 人"],
      ["打开试玩",c.arcade,"试玩访客 "+fmt(c.players)+" 人"]
    ];
    $("statCards").replaceChildren(...cards.map(([label,n,sub])=>{
      const box=el("section","statPanel");
      box.append(el("small","",label),el("strong","",fmt(n)),el("small","",sub));return box;
    }));
    const total=(r.generate_ready||0)+(r.generate_failed||0)+(r.generate_interrupted||0);
    $("success").textContent="生成成功率 "+(total?Math.round((c.created||0)/total*100)+"%":"—");
    const failed=["generate","author","commit"].reduce((n,k)=>n+(r[k+"_failed"]||0)+(r[k+"_interrupted"]||0),0);
    const breakdown=[["生成成功 / 请求",fmt(c.created)+" / "+fmt(c.generate)],["修改成功 / 请求",fmt(c.updated)+" / "+fmt(c.author)],
      ["保存成功 / 请求",fmt(c.saved)+" / "+fmt(c.commit)],["制作失败或中断",fmt(failed)],["自动测试",fmt(c.playtest)]];
    $("production").replaceChildren(...breakdown.map(([label,value])=>{
      const row=el("div");row.append(el("span","",label),el("b","",value));return row;
    }));
    $("spend").textContent=(data.catalogSize!=null?"游戏大厅 "+fmt(data.catalogSize)+" 款　·　":"")+"浏览大厅 "+fmt(c.hall)+" 次　·　近 5 分钟活跃 "+fmt(c.active)+" 人　·　"+
      (s.reported?"已回传用量 "+fmt(s.tokens)+" tokens"+(s.usd?"　约 US$"+s.usd.toFixed(4):"")+(s.cny_high?"　约 ¥"+s.cny_low.toFixed(4)+"–"+s.cny_high.toFixed(4):""):"暂无模型用量回传");
    $("statHelp").textContent=(shared?"按服务器日期统计，访客按登录账号去重。":"本机时间，访客按打开工作台的浏览器身份去重。")+"AI 交互含讨论、生成和修改请求。成功率只计已成功、失败或中断的生成。打开试玩按成功加载游戏包统计。动态与任务各列最近 50 条。费用只含回传用量的创作任务，不含审核。访问统计始于 "+time(data.since)+"，更早的制作记录来自原有日志。";
    chart();table();
  }
  async function refresh(){
    const run=++serial;
    clearTimeout(timer);
    try{
      const report=await api("monitor",{days:range,excludeOwner:$("excludeOwner").checked});
      if(run!==serial||!dialog.open)return;
      data=report;$("statContent").hidden=false;$("statsExport").disabled=false;
      render();
    }catch(e){
      if(run===serial){
        $("statStatus").textContent=e.message;$("statContent").hidden=true;$("statsExport").disabled=true;
      }
    }finally{
      if(run===serial&&dialog.open)timer=setTimeout(refresh,15000);
    }
  }
  function reset(){
    $("statContent").hidden=true;$("statsExport").disabled=true;
    $("statStatus").textContent="正在汇总数据…";refresh();
  }
  $("monitor").onclick=()=>{
    if(!admin||$("monitor").hidden||dialog.open)return;
    pausedPlayer=player?.running?player.pkg:null;
    if(pausedPlayer)player.pause();
    dialog.showModal();reset();
  };
  $("statsClose").onclick=()=>dialog.close();
  dialog.onclose=()=>{
    serial++;clearTimeout(timer);data=null;
    if(pausedPlayer&&player.pkg===pausedPlayer&&player.paused&&!document.hidden)player.pause();
    if(location.hash==="#monitor")window.history.replaceState(null,"",location.pathname);
  };
  $("statsRefresh").onclick=refresh;
  $("statSeries").onchange=chart;
  $("excludeOwner").onchange=reset;
  for(const btn of $("ranges").children)btn.onclick=()=>{
    range=Number(btn.dataset.days);
    for(const other of $("ranges").children)other.classList.toggle("active",other===btn);
    reset();
  };
  for(const btn of $("statTabs").children)btn.onclick=()=>{
    view=btn.dataset.list;
    for(const other of $("statTabs").children)other.classList.toggle("active",other===btn);
    table();$("statTable").scrollTop=0;
  };
  $("statsExport").onclick=()=>{
    if(!data)return;
    const rows=[["日期",...numbers.map(n=>n[1])],...data.daily.map(d=>[d.day,...numbers.map(n=>d[n[0]]||0)])];
    const csv="\ufeff"+rows.map(row=>row.join(",")).join("\r\n");
    const link=el("a");link.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
    link.download="AGE-"+data.daily[0].day+"-"+data.daily.at(-1).day+($("excludeOwner").checked?"-guests":"")+".csv";
    link.click();setTimeout(()=>URL.revokeObjectURL(link.href),30000);
  };
  window.addEventListener("resize",()=>{if(dialog.open)chart()});
})();
