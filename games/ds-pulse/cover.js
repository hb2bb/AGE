function cover() {
  function sky(a,b) {
    for (let i=0;i<48;i++) {
      const color=a.map((v,j)=>Math.round(lerp(v,b[j],i/47)).toString(16).padStart(2,"0")).join("");
      rect(0,i*6,W,7,"#"+color);
    }
  }
  function glow(x,y,r,c) {
    for(let i=5;i>0;i--) circle(x,y,r*i/5,c+"25");
  }
  sky([21,8,52],[151,16,88]);
  for(let x=-130;x<610;x+=90){
    line(254,260,x,0,"#7633ab",3);
    line(x,27,x+26,27,"#fd8aff",6);
  }
  for(let y of [133,168,209]) line(0,y,512,y,"#ff4d8d",6);
  glow(256,132,134,"#ee186a");
  // Opponent and illuminated headguard.
  poly([108,279,129,169,200,130,310,130,376,169,405,279],"#211434");
  poly([189,60,220,24,296,24,324,62,310,137,273,169,231,158,200,127],"#ff6264");
  poly([197,71,222,40,293,40,317,69,299,129,267,151,231,146,209,118],"#321538");
  poly([210,75,255,91,247,101,217,94],"#ffeab9");
  poly([304,75,264,91,271,101,298,94],"#ffeab9");
  line(244,124,274,124,"#f54e75",6);
  function glove(x,y,d,s,edge,c,hi){
    const box=(u,v,w,h,r,color)=>rect(x+(d<0?-u-w:u)*s,y+v*s,w*s,h*s,color,r*s);
    box(-39,22,83,72,10,edge);
    box(-34,36,73,43,5,c);
    box(-54,-56,105,112,35,edge);
    box(-48,-50,93,93,32,c);
    box(25,-4,41,53,18,edge);
    box(27,1,34,41,16,c);
    box(-38,-40,64,22,10,hi);
    box(-35,-10,11,25,6,hi);
  }
  glove(162,122,1,.8,"#ff214c","#ba1641","#ff8364");
  glove(354,122,-1,.8,"#ff214c","#ba1641","#ff8364");
  glove(78,217,1,1.43,"#20cfff","#244ed2","#8beaff");
  glove(415,222,-1,1.34,"#20cfff","#244ed2","#8beaff");
  poly([127,119,141,147,188,109,156,157,197,165,158,173,172,211,126,171,83,178,119,157],"#fff4b7");
}
