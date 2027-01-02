function cover() {
  function sky(a,b) {
    for (let i=0;i<48;i++) {
      const color=a.map((v,j)=>Math.round(lerp(v,b[j],i/47)).toString(16).padStart(2,"0")).join("");
      rect(0,i*6,W,7,"#"+color);
    }
  }
  function spark(x,y,r,c) {
    poly([x,y-r,x+r*.2,y-r*.2,x+r*.78,y,x+r*.2,y+r*.2,x,y+r,x-r*.2,y+r*.2,x-r*.78,y,x-r*.2,y-r*.2],c);
  }
  function glow(x,y,r,c) {
    for(let i=5;i>0;i--) circle(x,y,r*i/5,c+"25");
  }
  sky([27,25,75],[236,123,104]);
  glow(131,97,113,"#ffce78");
  circle(131,97,72,"#fff4bb");
  for(let i=0;i<47;i++) circle(random()*512,random()*108,random()*2,"#fff9c8");
  for(let x=-22;x<520;x+=29){
    const y=95+random()*49;
    rect(x,y,29,72,"#35305b");
    for(let i=0;i<4;i++) rect(x+7,y+4+i*9,6,3,"#ffaf68");
  }
  rect(0,159,W,130,"#083251");
  for(let i=0;i<100;i++){
    const x=random()*W;
    rect(x,166+random()*122,8+random()*43,3,Math.abs(x-120)<50?"#ffbe69":"#1a7587",2);
  }
  poly([31,183,47,75,68,75,84,183],"#122740");
  rect(38,53,39,28,"#132642");
  rect(43,59,29,16,"#ffcb59");
  poly([34,53,58,31,81,53],"#ff8257");
  poly([56,68,337,92,337,197],"#ffe68830");
  poly([203,204,434,204,400,245,242,245],"#071a2a");
  rect(212,204,209,9,"#6cffde",4);
  rect(247,185,137,17,"#1e968f",8);
  for(let i=0;i<4;i++) rect(257+35*i,222,18,6,"#ffd876");
  for(let i=0;i<13;i++) circle(81+i*19,113-68*Math.sin(i*.203),4,"#ffe08c");
  glow(318,121,88,"#ffc249");
  circle(318,121,47,"#fff8c8");
  circle(318,121,39,"#ffac2b");
  circle(307,113,25,"#ffdc55");
  spark(301,103,17,"#ffffff");
}
