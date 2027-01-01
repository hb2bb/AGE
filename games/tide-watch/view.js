function draw(s,ms){
  const paper="#fef6dc",gold="#ffcd6d",mint="#73f4d6",ink="#0b2033",muted="#8bbcc2";
  rect(0,0,W,H,ink);
  circle(483,14,112,"#12354a");circle(483,14,77,"#194055");
  text("潮 灯 守 望",134,64,32,paper);
  text("第 "+s.wave+" 波    /    3",421,60,19,mint);
  rect(24,98,492,77,"#17374b",18);
  ["能量   "+s.energy,"灯火   "+s.life,"击退   "+s.kills].forEach((v,i)=>text(v,103+166*i,146,21,[s.warn>s.t?"#ff7b6b":gold,paper,mint][i]));
  rect(0,192,W,525,"#134559");
  for(let i=0;i<5;i++){
    let y=252+101*i;
    rect(0,y-49,W,99,i%2?"#194e60":"#155569");
    for(let j=0;j<8;j++){
      let x=540-((j*71+ms*.031+i*21)%560);
      line(x,y+35,x+18,y+35,"#358096",2);
    }
    for(let c=0;c<7;c++){
      let x=72+c*64;
      rect(x-29,y-40,58,80,"#ffffff08",11);
      line(x-5,y,x+5,y,"#69b9ba77",2);line(x,y-5,x,y+5,"#69b9ba77",2);
    }
    rect(2,y-39,29,78,"#a67152",4);
    for(let j=-1;j<=1;j++)rect(3,y+j*24-10,27,21,"#e6a76b",3);
    circle(16,y,9,gold);circle(16,y,5,paper);
  }
  for(let o of s.entities){
    let {x,y,type:k}=o;
    if(o.kind==="ray"){
      line(x-22,y,x,y,k?"#8edbff":"#ffb34e",6);circle(x,y,6,paper);continue;
    }
    circle(x,y+18,24,"#001e367a");
    if(o.kind==="tower"){
      sprite(["lamp","frost","wall"][k],x,y-6,58,0,false,1,k===2?0:-1);
      if(o.hp<(k===2?270:95))rect(x-23,y+31,46*o.hp/(k===2?270:95),4,mint);
    }else{
      let dy=Math.sin(ms*.006+x)*4;
      if(o.slow)circle(x,y,32,"#7edef77d");
      sprite(o.boss?"king":"crab",x,y+dy,o.boss?83:59,o.blink?-.2:0);
      rect(x-23,y-39,46,5,ink);rect(x-23,y-39,46*o.hp/o.max,5,"#ff877f");
    }
  }
  for(let f of s.fx)for(let i=0;i<7;i++){
    let t=(s.t-f.start)/.28;circle(f.x+32*t*Math.cos(i*.9),f.y+32*t*Math.sin(i*.9),5*(1-t),f.c);
  }
  ["灯炮","霜塔","礁墙"].forEach((label,i)=>{
    let x=90+i*180,c=i===s.sel?mint:"#224357";
    rect(x-78,747,156,114,c,15);rect(x-75,750,150,108,ink,13);
    sprite(["lamp","frost","wall"][i],x-35,804,59);
    text(label,x+33,798,20,paper);text([40,60,30][i],x+33,830,20,gold);
  });
  text("选卡后点击空位部署   ·   再点拆除返还一半",270,918,18,muted);
  if(s.result){
    rect(43,371,454,160,ink,18);text(s.result==="WIN"?"航道安全":"灯塔失守",270,443,39,gold);text("点击再次守望",270,495,20,paper);
  }
}
