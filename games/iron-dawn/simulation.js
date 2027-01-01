function fighter(id,x){
  return {id,x,y:595,hp:100,meter:0,act:"idle",age:0,stun:0,combo:0,chain:0,blocking:false,lift:0,step:0};
}
function init(){
  return {t:0,entities:[fighter("red",122),fighter("blue",425)],ai:1.8,turn:0,hits:0,uppercuts:0,keys:{},freeze:0,fx:null,queue:""};
}
function input(s,e){
  let key=e.key;
  if(e.type==="press"){key=["a","d","s","j","k"][Math.floor(e.x/108)];s.touch=key}
  if(e.type==="release"){key=s.touch;s.touch=""}
  if(e.type==="drag")return;
  if(!key)return;
  s.keys[key]=e.type==="down"||e.type==="press";
  if(s.keys[key]&&["j","k"].includes(key)){s.queue=key;s.expire=s.t+.17}
}
const moves={
 jab:{wind:.095,end:.31,dmg:7,reach:139},
 smash:{wind:.26,end:.61,dmg:15,reach:158},
 lift:{wind:.19,end:.65,dmg:27,reach:166},
 tell:{wind:.52,end:.96,dmg:18,reach:153}
};
function start(o,kind){o.act=kind;o.age=0;o.struck=false;o.blocking=false}
function update(s,dt){
  if(s.freeze>0){s.freeze-=dt;return}
  s.t+=dt;
  let [a,b]=s.entities;
  for(let o of [a,b]){
    o.age+=dt;o.stun-=dt;o.chain-=dt;o.lift=Math.max(0,o.lift-dt);
    o.step=0;
    if(o.chain<=0)o.combo=0;
    if(moves[o.act]&&o.age>=moves[o.act].end||o.act==="hurt"&&o.stun<=0)start(o,"idle");
  }
  if(a.act==="idle"){
    a.blocking=!!s.keys.s;
    let dir=(s.keys.d||s.keys.right?1:0)-(s.keys.a||s.keys.left?1:0);
    a.step=dir;a.x=clamp(a.x+dir*dt*(a.blocking?62:217),54,b.x-84);
    if(s.queue&&s.t<=s.expire){
      start(a,s.queue==="j"?"jab":a.combo>=2?"lift":"smash");
      s.queue="";emit("swing");
    }
  }
  if(b.act==="idle"){
    let gap=b.x-a.x;
    b.blocking=s.ai-s.t>.81&&s.turn%3===2;
    b.step=gap>114?-1:gap<94?1:0;
    b.x=clamp(b.x+b.step*dt*118,a.x+84,486);
    if(s.t>=s.ai&&gap<134){
      start(b,++s.turn%3===0?"smash":"tell");s.ai=s.t+1.53;emit("warn");
    }
  }
  for(let [o,v,d] of [[a,b,1],[b,a,-1]]){
    let m=moves[o.act];
    if(!m||o.struck||o.age<m.wind)continue;
    o.struck=true;
    if(b.x-a.x>m.reach){o.combo=0;continue}
    let guard=v.blocking&&o.act!=="lift",upper=o.act==="lift";
    v.hp=Math.max(0,v.hp-(guard?2:m.dmg));
    if(!guard){
      start(v,"hurt");v.stun=upper?.52:.18;v.lift=upper?.48:0;
      v.x=clamp(v.x+d*(upper?58:12),54,486);
      if(o===a){s.hits++;if(upper)s.uppercuts++}
      o.combo=o.act==="jab"?o.combo+1:0;o.chain=.74;
    }
    s.fx={t:s.t,x:v.x-d*29,y:443,upper,guard,d};
    s.freeze=guard?.028:upper?.115:.065;
    emit(guard?"block":upper?"uppercut":"hit",{pitch:o===a?1:.82});
    if(v.hp<=0){s.result=v===b?"WIN":"LOSE";break}
  }
  if(s.t>=60)s.result=a.hp>b.hp?"WIN":"LOSE";
}
