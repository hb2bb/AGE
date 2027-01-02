"use strict";
// Encode both the payload and the WASM module. User-authored strings are never HTML.
function pack(text){
  const bytes=new TextEncoder().encode(text);
  let s="";
  for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));
  return btoa(s);
}
async function exportGame(game,abi){
  const get=async url=>{const r=await fetch(url);if(!r.ok)throw Error("无法读取播放器");return r.text()};
  const [vm,player,license]=await Promise.all(["/vm.js","/player.js","/license.txt"].map(get));
  const doc='<!doctype html><html lang="zh-CN"><meta charset="UTF-8">'+
  '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'+
  '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'unsafe-inline\' \'wasm-unsafe-eval\'; worker-src blob:; style-src \'unsafe-inline\'">'+
  '<title>AGE</title><style>*{box-sizing:border-box}html{background:#0f0f17;-webkit-tap-highlight-color:transparent}button,canvas{-webkit-touch-callout:none;-webkit-user-select:none;user-select:none}body{background:#0f0f17;color:#eeecfc;font:14px system-ui;margin:0;display:grid;place-items:center;height:100dvh;grid-template-rows:42px 1fr 50px}main{position:relative;width:min(100vw,calc((100dvh - 92px)*.5625));aspect-ratio:9/16}canvas{width:100%;height:100%;touch-action:none;outline:none;display:block}button{color:#ede7ff;background:#353147;border:none;padding:7px 15px;border-radius:8px;cursor:pointer}#error{position:absolute;inset:25% 5% auto;background:#1d182dee;padding:16px;text-align:center;white-space:pre-wrap}header{max-width:96vw;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}</style>'+
  '<header></header><main><canvas width="540" height="960" tabindex="0"></canvas><div id="error" hidden></div></main>'+
  '<footer><button id="again">重玩</button> <button id="pause">暂停</button> <button id="audio">静音</button></footer>'+
  '<!--'+license.replaceAll("--","—")+'--><script>'+player+'\n'+
  'const decode=s=>new TextDecoder().decode(Uint8Array.from(atob(s),c=>c.charCodeAt(0)));'+
  'const {game,abi}=JSON.parse(decode("'+pack(JSON.stringify({game,abi}))+'"));'+
  'const url=URL.createObjectURL(new Blob([decode("'+pack(vm)+'")],{type:"text/javascript"}));'+
  'const by=id=>document.getElementById(id),canvas=document.querySelector("canvas");'+
  'document.title=game.title;document.querySelector("header").textContent=game.title+" · "+game.controls;'+
  'const p=new Player(canvas,abi,url,()=>{by("error").hidden=!p.error;by("error").textContent=p.error;by("pause").textContent=p.paused?"继续":"暂停";by("audio").textContent=p.muted?"开启声音":"静音";canvas.dataset.ms=p.ms});'+
  'by("again").onclick=()=>{p.load({game});canvas.focus()};by("pause").onclick=()=>{p.pause();canvas.focus()};by("audio").onclick=()=>{p.mute();canvas.focus()};p.load({game});</script></html>';
  const link=el("a");
  link.download=game.id+".html";
  link.href=URL.createObjectURL(new Blob([doc],{type:"text/html;charset=UTF-8"}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),60000);
}
$("export").onclick=async()=>{
  if(!pkg)return;
  try{await exportGame(pkg.game,abi);toast("已生成独立 HTML，包含游戏代码和资源，不含对话。")}
  catch(e){toast(e.message)}
};
