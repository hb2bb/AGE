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
  sky([11,21,52],[20,61,86]);
  for(let i=-320;i<560;i+=42){
    line(i,0,i+288,288,"#4288a02f",1);
    line(i,288,i+288,0,"#4288a02f",1);
  }
  function beam(x,y,u,v,color){
    line(x,y,u,v,color+"25",30);
    line(x,y,u,v,color+"4a",18);
    line(x,y,u,v,color,8);
    line(x,y,u,v,"#ffffffcd",2);
  }
  glow(228,159,144,"#427eff");
  beam(0,207,243,146,"#72ffff");
  beam(241,146,483,0,"#ff4f9d");
  beam(241,146,512,114,"#ffbf39");
  beam(241,146,511,254,"#48ffca");
  poly([227,25,349,219,106,219],"#b9faff");
  poly([227,39,227,168,120,211],"#317ec5");
  poly([227,39,227,168,335,211],"#a1dcfc");
  poly([120,211,227,168,335,211],"#514eca");
  poly([146,165,224,110,227,142,127,191],"#9ceaff");
  beam(155,168,236,148,"#ffffff");
  for(const [x,y,c] of [[411,44,"#ff84ce"],[449,122,"#ffe89a"],[395,207,"#7fffe8"],[67,190,"#81e6ff"]]){
    glow(x,y,48,c);
    poly([x,y-33,x+22,y,x,y+33,x-22,y],c);
    poly([x,y-33,x-22,y,x,y-5],"#ffffff");
    poly([x,y-5,x+22,y,x,y+33],"#25348166");
  }
  spark(228,146,44,"#ffffff");
  spark(227,31,18,"#ffffff");
}
