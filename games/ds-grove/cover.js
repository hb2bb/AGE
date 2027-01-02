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
  sky([18,42,59],[43,124,83]);
  for(let x=0;x<=530;x+=57){
    const y=random()*101;
    line(x+11,0,x-19,280,"#183644",21);
    circle(x,y-10,49,"#0c3536");
    circle(x-13,y-35,51,"#1c5541");
  }
  for(let x=0;x<=555;x+=49) circle(x,284,39+random()*35,"#102f32");
  for(let i=0;i<43;i++){
    const x=random()*W,y=random()*H;
    glow(x,y,13,"#bfed45");
    circle(x,y,2,"#fffd8d");
  }
  glow(156,146,133,"#c4f02d");
  line(139,250,157,127,"#83cc41",32);
  poly([145,228,76,218,52,178,112,185],"#48c861");
  poly([145,242,221,220,248,182,183,193],"#a9df4e");
  for(let i=0;i<9;i++){
    const a=i*.698;
    circle(140+Math.cos(a)*53,124+Math.sin(a)*53,29,"#f8ac27");
    circle(140+Math.cos(a)*54,120+Math.sin(a)*54,25,"#ffdc42");
  }
  circle(145,125,55,"#eb8223");
  circle(145,118,51,"#fff389");
  for(let x of [133,166]){
    circle(x,115,9,"#152c34");
    circle(x+2,111,3,"#ffffff");
  }
  circle(155,142,10,"#aa4625");
  for(let i=0;i<3;i++){
    glow(231+i*50,134,25,"#ffee67");
    circle(231+i*50,134,10,"#fff98e");
  }
  for(const [x,y,r] of [[399,113,39],[351,215,26],[466,174,18]]){
    circle(x-r*.5,y-r,r*.69,"#afece0be");
    circle(x+r*.6,y-r,r*.71,"#afece0be");
    circle(x,y,r,"#522447");
    circle(x+6,y-5,r*.79,"#93448b");
    line(x-r*.77,y-r*.38,x-r*.1,y,"#ffde93",6);
  }
}
