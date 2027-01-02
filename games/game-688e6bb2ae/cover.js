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
  sky([19,97,146],[3,15,46]);
  circle(392,54,44,"#ffdf9c");
  rect(0,74,W,38,"#33b7b8");
  for(let x=-20;x<540;x+=27) circle(x,105+random()*7,23,"#0e6d88");
  for(let i=0;i<9;i++){
    const x=random()*W;
    poly([x,84,x+random()*47,84,x-50,288,x-108,288],"#97ffe914");
  }
  sprite("boat",133,49,151);
  line(198,36,265,62,"#ffc378",3);
  line(265,62,265,159,"#fff8dc",2);
  glow(265,164,36,"#fdba52");
  sprite("hook",265,167,29);
  for(let i=0;i<40;i++) circle(random()*W,102+random()*188,random()*3,"#abf7eb88");
  sprite("fish5",384,184,230,-.18,true);
  sprite("fish2",161,196,149,-.15);
  sprite("fish1",45,138,69,.12);
  sprite("fish0",52,232,83,-.18);
  spark(253,165,14,"#fffcd0");
}
