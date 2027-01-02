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
  sky([162,47,57],[255,181,98]);
  circle(255,149,120,"#ffe28a");
  for(let i=0;i<26;i++){
    const x=random()*512,y=random()*236;
    rect(x,y,random()*84+12,4,"#fff3a450",2);
  }
  for(let x=-60;x<550;x+=71) poly([x-89,229,x,77+random()*85,x+107,229],"#9f4142");
  for(let x of [37,475]){
    rect(x-8,49,16,223,"#482333");
    rect(x-42,65,82,11,"#482333");
    poly([x-60,64,x,23,x+60,64],"#482333");
  }
  rect(0,229,W,59,"#552438");
  for(let y of [229,235,267]) rect(0,y,W,4,"#df7041");
  sprite("red",142,143,211,-.13);
  sprite("blue",368,146,210,.13,true);
  for(let i=0;i<16;i++){
    const a=i*.3927, r=53+random()*92;
    poly([256,128,256+Math.cos(a)*r,128+Math.sin(a)*r,262+Math.cos(a+.2)*41,137+Math.sin(a+.2)*41],i%2?"#ffe9a4":"#ff9d45");
  }
  glow(256,128,51,"#ffb744");
  spark(256,128,63,"#fff8c4");
  spark(256,128,31,"#ffffff");
}
