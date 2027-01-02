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
  sky([243,90,101],[255,225,131]);
  circle(320,120,88,"#ffefb2");
  for(let x=-20;x<550;x+=38) circle(x,201+random()*28,40+random()*31,"#ffcca1");
  rect(0,213,W,75,"#248eac");
  for(let x=0;x<570;x+=28){
    circle(x,269+15*Math.sin(x*.03),43,"#15587b");
    circle(x,294+14*Math.sin(x*.03),37,"#143b61");
  }
  for(let i=0;i<13;i++){
    const x=random()*183;
    line(x,224-x*.32,x+66,195-x*.32,"#fff5df",3);
  }
  for(const x of [24,465]){
    const d=x===24?1:-1;
    line(x,290,x,152,"#ff6c52",26);
    line(x,238,x+38*d,212,"#ff6c52",21);
    line(x+38*d,212,x+40*d,177,"#ff6c52",21);
    circle(x,151,13,"#ffa762");
  }
  poly([156,168,108,124,111,171,132,185,123,215,170,190],"#2f6ac6");
  poly([143,176,213,99,300,78,361,101,344,140,276,177,205,192],"#165695");
  poly([159,172,221,109,301,87,350,104,319,137,219,180],"#55e5ed");
  poly([173,185,286,145,350,104,337,136,270,174,205,185],"#fff9d5");
  poly([245,135,192,66,98,54,157,92,146,100,193,140],"#297acd");
  poly([233,129,184,76,121,61,203,121],"#a2fbff");
  circle(305,110,16,"#ffffff");
  circle(309,108,11,"#102756");
  circle(312,104,4,"#ffffff");
  glow(392,62,54,"#ffd23a");
  spark(392,62,34,"#fffcc8");
}
