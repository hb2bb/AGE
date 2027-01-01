function limb(x,y,u,v,w,c){
  line(x,y,u,v,"#1d1628",w+9);line(x,y,u,v,c,w);
  circle(x,y,w/2,c);circle(u,v,w/2,c);
}
function robot(o,d,t,dx){
  let col=d>0?"#ef5334":"#327fca",light=d>0?"#ff9957":"#7bcdf2",dark=d>0?"#8d3033":"#284680",steel="#3a3140",ink="#1d1628";
  let {act,age}=o,wind={jab:.095,smash:.26,lift:.19,tell:.52}[act];
  let punch=wind?clamp(1-Math.abs(age-wind)/(age<wind?wind*.55:.19),0,1):0;
  let stun=act==="hurt",upper=act==="lift",step=Math.sin(t*.017)*o.step;
  let x=o.x+dx,y=604-83*Math.sin(o.lift/.48*Math.PI);
  let chest=x+d*(stun?-24:o.blocking?-4:11+12*punch),cy=y-121+Math.sin(t*.007)*4+(upper?23-43*punch:0);
  let fist=chest+d*(o.blocking?39:55+69*punch),fy=cy-(o.blocking?49:23)-(upper?78*punch:8*punch);
  rect(x-77,610,154,15,"#321d2fc9",7);
  for(let k of [-1,1]){
    let fx=x+k*d*(39+step*15),knee=fx+19*d;
    limb(x,y-80,knee,y-49,25,steel);limb(knee,y-49,fx,y-7,29,k<0?dark:col);
    rect(fx-22+6*d,y-11,44,22,ink,6);rect(fx-17+6*d,y-9,33,11,k<0?dark:light,4);
  }
  limb(chest+d*15,cy,fist-d*19,fy+9,23,steel);
  sprite(d>0?"ember":"ice",fist,fy,62,-punch*d*.36,d<0);
  limb(x,y-81,chest,cy-9,59,ink);
  rect(chest-36,cy-21,72,52,col,14);rect(chest-26,cy-18,53,9,light,4);
  rect(x-32,y-98,64,17,dark,4);rect(x-7,y-98,15,14,"#ffdb79",4);
  let head=chest+d*(stun?-12:11);
  sprite(d>0?"red":"blue",head,cy-58,82,stun?-d*.32:0,d<0);
  let elbow=chest-39*d,hx=chest+d*(o.blocking?21:7),hy=cy-(o.blocking?60:12);
  limb(chest-20*d,cy-6,elbow,cy+21,27,dark);
  limb(elbow,cy+21,hx,hy,22,steel);circle(chest-25*d,cy,20,light);circle(chest-25*d,cy,13,col);
  sprite(d>0?"ember":"ice",hx,hy,64,0,d<0);
  if(act==="tell"&&age<wind)text("!",x,cy-125,54,"#ffed8c");
}
function draw(s,ms){
  const ink="#20192c",gold="#ffda7b",white="#fff0da",red="#fe663e",blue="#60caf7";
  const [a,b]=s.entities;
  let age=s.fx?s.t-s.fx.t:10,dx=age<.14?Math.sin(age*93)*(s.fx.upper?13:5):0;
  rect(0,0,540,960,ink);
  rect(0,155,540,458,"#a54250");rect(0,263,540,347,"#dc654d");rect(0,340,540,272,"#fc9358");
  circle(270,339,127,"#ffe19a");
  for(let i=0;i<10;i++){
    let x=i*66-50+dx,y=377+Math.sin(i*2.2)*45;
    poly([x-98,519,x+30,y,x+141,520],"#ac4752");
    rect(x,y+44,58,201,"#613244");rect(x+9,y+64,36,5,"#e17647");
  }
  for(let i=0;i<3;i++)rect(0,475+i*53,W,8,"#3b233c");
  rect(0,584,W,128,"#754041");
  for(let j=-3;j<=3;j++)line(270+j*57,584,270+j*124,718,"#45253b",3);
  for(let j=0;j<3;j++)rect(0,590+j*41,W,5,"#9c5450");
  robot(b,-1,ms,dx);robot(a,1,ms,dx);
  if(age<.22){
    let f=s.fx;
    for(let i=0;i<13;i++){
      let d=i*2.4,r=24+age*310;
      line(f.x+Math.cos(d)*r,f.y+Math.sin(d)*r,f.x+Math.cos(d)*(r+27),f.y+Math.sin(d)*(r+27),i%2?gold:white,4);
    }
    text(f.guard?"格挡":f.upper?"升龙！":"命中",270,295,33,ink);
  }
  text("赤 砂 擂 台",270,49,26,white);
  text("赤焰",64,93,21,red);text("寒锋",471,93,21,blue);text(Math.max(0,60-Math.floor(s.t)),270,121,36,gold);
  rect(25,110,198,15,"#47334c");rect(317,110,198,15,"#47334c");
  rect(25,110,1.98*a.hp,15,red);rect(515-1.98*b.hp,110,1.98*b.hp,15,blue);
  text(a.combo>=2?"重击释放升龙！":"轻拳  →  轻拳  →  重击",270,768,22,gold);
  ["左移","右移","防守","轻拳","重击"].forEach((k,i)=>{
    let x=54+i*108;
    rect(x-46,802,92,115,s.keys["adsjk"[i]]?gold:i===4?red:i===3?"#e3974f":"#433851",16);
    let fg=s.keys["adsjk"[i]]||i===3?ink:white;
    text(k,x,853,21,fg);text("ADSJK"[i],x,891,20,fg);
  });
  if(s.result){rect(61,352,418,156,ink,19);text(s.result==="WIN"?"胜 利":"惜 败",270,423,41,gold);text("上勾拳 "+s.uppercuts+" 次    ·    点击重赛",270,473,19,white)}
}
