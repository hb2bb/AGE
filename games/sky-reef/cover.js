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
  sky([20,16,64],[70,48,145]);
  for(let i=0;i<79;i++){
    const x=random()*W,y=random()*H;
    line(x,y,x-14,y+5,"#acccff85",2);
  }
  circle(411,144,166,"#a4fff1");
  circle(421,151,170,"#2770af");
  for(let i=0;i<12;i++){
    const x=random()*129+353,y=random()*288;
    line(x,y,x+110,y-39,"#65c7d2",6+random()*17);
  }
  for(let i=0;i<3;i++){
    const x=49+i*48;
    poly([x-36,288,x,165+random()*110,x+69,288],"#352776");
  }
  line(-15,237,177,163,"#ff4865",43);
  line(-15,237,177,163,"#ffc368",25);
  line(-15,237,177,163,"#fffcca",10);
  sprite("pilot",188,151,198,1.18);
  for(let i=0;i<3;i++){
    line(267+i*38,119-i*14,289+i*38,111-i*14,"#57fff1",8);
    line(267+i*38,119-i*14,289+i*38,111-i*14,"#ffffff",3);
  }
  sprite("manta",412,74,135,1.05);
  sprite("drone",382,167,85,.43);
  sprite("cell",310,222,57,.24);
  spark(215,134,26,"#ffffff");
}
