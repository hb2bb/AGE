function init(c){
  return {t:0,keys:{},next:0,spawn:0,fire:0,score:0,hp:5,power:1,pulse:1,shield:0,lastTap:-1,blast:-1,id:0,
    entities:[{id:"pilot",kind:"ship",x:270,y:745}],hits:[],kills:0};
}
function input(s,e){
  const p=s.entities[0];
  if(e.type==="down"||e.type==="up")s.keys[e.key]=e.type==="down";
  if(e.type==="press"||e.type==="drag"){p.x=clamp(e.x,22,518);p.y=clamp(e.y,180,892)}
  if(s.pulse&&(e.raw==="down:space"||e.type==="press"&&s.t-s.lastTap<.28)){
    s.pulse--;s.blast=s.t;emit("pulse");
    for(let b of s.entities)if(b.kind==="bullet")b.dead=true;else if(b.kind==="enemy")b.hp-=12;
  }
  if(e.type==="press")s.lastTap=s.t;
}
function spawn(s,kind,x,y,more){s.entities.push({id:++s.id,kind,x,y,vx:0,vy:0,...more})}
function update(s,dt){
  let p=s.entities[0],k=s.keys;
  s.t+=dt;s.shield-=dt;
  p.x=clamp(p.x+dt*365*((k.right||k.d?1:0)-(k.left||k.a?1:0)),25,515);
  p.y=clamp(p.y+dt*365*((k.down||k.s?1:0)-(k.up||k.w?1:0)),160,892);
  if(s.t>=s.next&&s.spawn<=18){
    let i=s.spawn++,boss=i===18;
    spawn(s,"enemy",boss?270:80+i*97%381,-30,{boss,hp:boss?54:3,vy:boss?85:100+i%3*20,cd:1.3,age:0});
    s.next=s.t+1.08;
  }
  if(s.t>=s.fire){
    s.fire=s.t+.145;
    for(let d=1-s.power;d<s.power;d++)spawn(s,"laser",p.x+d*14,p.y-35,{vy:-730,vx:65*d});
    emit("laser");
  }
  const enemies=s.entities.filter(o=>o.kind==="enemy");
  for(let o of s.entities.slice(1)){
    o.x+=dt*o.vx;o.y+=dt*o.vy;
    if(o.kind==="enemy"){
      o.age+=dt;
      if(o.boss&&o.y>158)o.vy=0;
      o.x+=dt*(o.boss?120:59)*Math.cos(o.age*(o.boss?.85:2));
      if((o.cd-=dt)<=0){
        o.cd=o.boss?.76:2;
        const a=Math.atan2(p.y-o.y,p.x-o.x);
        for(let j=o.boss?-2:0;j<=(o.boss?2:0);j++)spawn(s,"bullet",o.x,o.y,{vx:190*Math.cos(a+.27*j),vy:190*Math.sin(a+.27*j)});
      }
    }
    if(o.kind==="laser"){
      let e=enemies.find(b=>b.hp>0&&Math.hypot(o.x-b.x,o.y-b.y)<(b.boss?60:27));
      if(e){e.hp--;e.flash=s.t+.06;o.dead=true}
    }else if(!o.dead&&Math.hypot(o.x-p.x,o.y-p.y)<(o.kind==="bullet"?19:37)){
      if(o.kind==="cell"){
        if(s.power===3)s.pulse=Math.min(3,s.pulse+1);
        s.power=Math.min(3,s.power+1);o.dead=true;emit("charge");
      }else if(s.shield<=0){
        s.hp--;s.shield=1.55;emit("hurt");if(!o.boss)o.dead=true;
      }
    }
    if(o.y>990||o.y< -90||o.x< -65||o.x>605)o.dead=true;
  }
  for(let e of enemies)if(e.hp<=0){
    s.score+=e.boss?1000:100;s.kills++;e.dead=true;s.hits.push({x:e.x,y:e.y,t:s.t});emit("burst");
    if(s.kills%2===1)spawn(s,"cell",e.x,e.y,{vy:145});
    if(e.boss)s.result="WIN";
  }
  s.hits=s.hits.filter(h=>s.t-h.t<.5);
  s.entities=s.entities.filter(o=>!o.dead);
  if(s.hp<=0)s.result="LOSE";
}
