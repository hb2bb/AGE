const price=[40,60,30];
function init(c){
  return {t:0,energy:210,life:3,sel:0,wave:1,next:0,kills:0,placed:0,uid:1,entities:[],fx:[],income:2};
}
function add(s,obj){s.entities.push({...obj,id:s.uid++})}
function flash(s,x,y,c){s.fx.push({x,y,c,start:s.t})}
function input(s,e){
  if(e.type==="down"&&["1","2","3"].includes(e.key))s.sel=Number(e.key)-1;
  if(e.type!=="press")return;
  if(e.y>740&&e.y<873){s.sel=Math.floor(e.x/180);return}
  let lane=Math.floor((e.y-201)/101),col=Math.floor((e.x-40)/64);
  if(lane<0||lane>4||col<0||col>=7)return;
  let old=s.entities.find(o=>o.kind==="tower"&&o.lane===lane&&o.col===col);
  if(old){s.energy+=Math.floor(price[old.type]/2);old.hp=0;emit("refund");return}
  if(s.energy<price[s.sel]){emit("dry");s.warn=s.t+.5;return}
  s.energy-=price[s.sel];s.placed++;
  add(s,{kind:"tower",lane,col,x:72+col*64,y:252+lane*101,type:s.sel,hp:s.sel===2?270:95,cool:0});
  flash(s,72+col*64,252+lane*101,"#97fadc");emit("build");
}
function update(s,dt){
  s.t+=dt;
  if(s.t>=s.income){s.income+=2;s.energy+=8}
  if(s.next<20&&s.t>=1+s.next*1.35){
    let i=s.next++,lane=[2,0,4,1,3,2,4,0,3,1,2,2,0,1,3,4,2,0,4,1][i],boss=i===16;
    s.wave=i<5?1:i<12?2:3;
    let hp=boss?420:i%4===2?128:64+s.wave*12;
    add(s,{kind:"enemy",x:538,y:252+lane*101,lane,boss,hp,max:hp,speed:boss?23:i%4===2?29:38+s.wave*4,slow:0});
    emit("arrive",{lane});
  }
  const foes=s.entities.filter(o=>o.kind==="enemy"),towers=s.entities.filter(o=>o.kind==="tower"&&o.hp>0);
  for(let a of towers){
    a.cool-=dt;
    if(a.type===2||a.cool>0||!foes.some(b=>b.lane===a.lane&&b.x>a.x-20))continue;
    a.cool=a.type?1.22:.74;
    add(s,{kind:"ray",lane:a.lane,x:a.x+13,y:a.y-12,type:a.type,hp:1});emit("shoot",{pitch:a.type?.78:1.1});
  }
  for(let p of s.entities.filter(o=>o.kind==="ray")){
    p.x+=dt*405;
    let hit=foes.find(b=>b.hp>0&&b.lane===p.lane&&Math.abs(b.x-p.x)<26);
    if(hit){
      p.hp=0;hit.hp-=p.type?17:21;
      if(p.type)hit.slow=2;
      hit.blink=.1;flash(s,p.x,p.y,"#ffdc84");emit("hit");
    }else if(p.x>566)p.hp=0;
  }
  for(let b of foes){
    if(b.hp<=0){s.energy+=14;s.kills++;flash(s,b.x,b.y,"#ff9083");emit("sink");continue}
    b.blink=Math.max(0,(b.blink||0)-dt);b.slow=Math.max(0,b.slow-dt);
    let t=towers.find(a=>a.lane===b.lane&&Math.abs(a.x-b.x)<38);
    if(t)t.hp-=dt*(b.boss?64:28);
    else b.x-=dt*b.speed*(b.slow?.42:1);
    if(b.x<22){s.life--;b.hp=0;emit("dry")}
  }
  s.entities=s.entities.filter(o=>o.hp>0);
  s.fx=s.fx.filter(f=>s.t-f.start<.28);
  if(!s.life)s.result="LOSE";
  else if(s.next===20&&!s.entities.some(o=>o.kind==="enemy"))s.result="WIN";
}
