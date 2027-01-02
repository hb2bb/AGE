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
  sky([13,34,73],[77,168,183]);
  circle(367,91,67,"#e1f8bb");
  for(let i=0;i<49;i++) circle(random()*512,random()*134,random()*2,"#aff5ef");
  poly([0,159,0,134,71,80,154,156,239,90,317,156,430,128,480,67,512,135,512,167],"#29667f");
  rect(0,146,W,142,"#113960");
  for(let i=0;i<110;i++) rect(random()*W,148+random()*145,random()*23+9,3,"#40a1b1",1);
  poly([0,247,76,187,141,184,206,274,176,288,0,288],"#121d36");
  poly([106,75,512,36,512,179],"#ffed9b53");
  glow(110,69,95,"#ffe34e");
  sprite("lamp",108,136,200);
  sprite("king",367,148,192,-.1);
  sprite("crab",240,235,81,-.13);
  sprite("crab",411,230,70,.13);
  for(let i=0;i<4;i++){
    const x=173+33*i,y=80+10*i;
    glow(x,y,25,"#ffb92f");
    circle(x,y,9,"#fff3a0");
  }
  spark(111,70,31,"#ffffff");
}
