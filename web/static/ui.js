"use strict";
const $=id=>document.getElementById(id);
function el(tag,cls,text){
  const node=document.createElement(tag);
  if(cls)node.className=cls;
  if(text!==undefined)node.textContent=text;
  return node;
}
const paths={
 search:"M20 20l-5-5 M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Z",
 person:"M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21v-2a8 5 0 0 1 16 0v2",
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
async function api(op,data={}){
  const res=await fetch(document.body.dataset.api||"/api",{method:"POST",headers:{"Content-Type":"application/json","X-Age":"studio"},body:JSON.stringify({...data,op})});
  const body=await res.json();
  if(body.error||!res.ok){
    const internal=body.kind==="creation"||/代码未通过验证|试玩中断|_quickjs|JSException|SyntaxError:|ReferenceError:|TypeError:|AGE_JS |unexpected token in expression|reply 和 patch JSON/.test(body.error||"");
    const message=internal?"这次没能完成制作，原有内容已保留。请稍后重试。":body.error||"服务未响应";
    throw Object.assign(Error(message),{status:res.status,internal});
  }
  return body;
}
const stages={queued:"已记录需求，正在排队",review:"正在处理",start:"正在处理",discuss:"正在整理创意",generate:"正在编写游戏",simulation:"正在实现玩法和回放",cover:"正在绘制专属封面",presentation:"正在制作美术、动画、音效和封面",repair:"正在调整游戏",test:"正在进行多组试玩",validate:"正在验证游戏与回放"};
