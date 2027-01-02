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
  sky([9,21,63],[30,149,212]);
  for(let i=0;i<50;i++){
    const x=random()*540,y=random()*300;
    line(x,y,x-95,y+75,"#74dcff58",2+random()*3);
  }
  for(let x=-20;x<570;x+=56) circle(x,299,44+random()*49,"#83cbec");
  for(let i=0;i<2;i++){
    const x=145+302*i;
    const p=[x,0,x-91,106,x-46,93,x-155,258];
    for(let j=0;j<6;j+=2){
      line(...p.slice(j,j+4),"#54caff69",23);
      line(...p.slice(j,j+4),"#d7faff",6);
    }
  }
  sprite("carrier",411,63,144,.32);
  sprite("hunter",70,68,77,.4);
  sprite("hunter",137,34,54,.26);
  for(let i=0;i<4;i++){
    const x=367+i*36,y=145+i*12;
    glow(x,y,25,"#ff355a");
    circle(x,y,10,"#ff3351");
    circle(x,y,6,"#ffe991");
  }
  for(let x of [205,240,275]){
    line(x,172,x-104,306,"#09cdff",28);
    line(x,172,x-104,306,"#faffff",9);
  }
  sprite("hero",235,138,225,.61);
  spark(273,64,21,"#ffffff");
}
