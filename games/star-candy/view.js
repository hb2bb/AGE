function draw(s,ms){
  const ink="#161331",paper="#fff8e6",gold="#ffdf86",teal="#77f4e2";
  const panel=(x,y,w,h,c)=>rect(x,y,w,h,c,20);
  rect(0,0,W,H,ink);
  for(let i=0;i<70;i++)circle((i*2711)%540,(i*101)%960,1+i%2,"#514472");
  circle(420,75,100,"#2b2354");circle(386,41,95,ink);
  text("★   星 河 糖 坊   ★",270,76,32,gold);
  panel(18,108,504,85,"#302654");
  ["剩余步数","收集糖果","剩余冰晶"].forEach((k,i)=>{
    text(k,108+162*i,137,16,"#c1b6de");
    text([s.moves,s.collected+" / "+s.target,s.ice.length][i],108+162*i,176,30,[gold,paper,teal][i]);
  });
  panel(10,216,520,520,"#4e4479");
  for(let i=0;i<49;i++){
    let x=54+i%7*72,y=260+Math.floor(i/7)*72;
    rect(x-35,y-35,70,70,i%2?"#211e40":"#29234b",9);
    if(s.ice.includes(i)){
      rect(x-34,y-34,68,68,"#42b7ea",10);
      rect(x-30,y-30,60,60,"#325f96",8);
      line(x-27,y-23,x-17,y-29,paper,4);
    }
    if(s.selected===i||s.phase==="ready"&&s.t>3&&s.hint.includes(i))rect(x-31,y-31,62,62,"#ffe39866",12);
  }
  s.b.forEach((n,i)=>{
    let x=54+i%7*72,y=260+Math.floor(i/7)*72,w=54;
    if(["swap","back"].includes(s.phase)&&s.pair.includes(i)){
      let j=s.pair.find(k=>k!==i);
      x+=(j%7-i%7)*72*s.t/.15;y+=(Math.floor(j/7)-Math.floor(i/7))*72*s.t/.15;
    }
    if(s.phase==="fall")y-=s.drop[i]*72*(1-s.t/.25)**2;
    if(y<210)return;
    if(s.phase==="pop"&&s.hit.includes(i)){
      w*=1-s.t/.2;
      for(let k=0;k<6;k++)circle(x+220*s.t*Math.cos(k*1.047),y+220*s.t*Math.sin(k*1.047),4,gold);
    }
    if(n>=10)circle(x,y,32,"#fffacb69");
    sprite("gem"+(n%10),x,y,Math.max(1,w));
    if(n>=10)text(["","↔","↕","✹","★"][Math.floor(n/10)],x,y+9,28,paper);
  });
  text("SCORE   "+String(s.score).padStart(6,"0"),270,793,28,paper);
  text(s.chain>1?"连锁   × "+s.chain:"交换相邻糖果，消除冰晶上的糖果",270,848,20,teal);
  text("四连清行列    ·    五连消同色",270,896,17,"#bfafd9");
  if(s.result){panel(53,395,434,150,ink);text(s.result==="WIN"?"糖果满仓！":"步数用完",270,462,37,gold);text("点击重新开始",270,506,19,paper)}
}
