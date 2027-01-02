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
  sky([13,12,40],[62,43,116]);
  for(let i=0;i<89;i++) circle(random()*W,random()*H,random()*2,"#b5bdff");
  glow(145,205,170,"#ffc166");
  circle(113,239,132,"#ffcc83");
  circle(101,251,134,"#f38b55");
  for(const [x,y,r] of [[52,170,18],[107,239,33],[187,202,13],[39,271,17]]){
    circle(x,y,r,"#ffb56e");
    circle(x,y+4,r,"#c85f47");
  }
  circle(429,84,55,"#6bffde");
  circle(429,84,48,"#225e7c");
  circle(429,84,38,"#23265a");
  spark(429,84,24,"#aaffeb");
  for(let i=0;i<26;i++){
    const a=3.25+i*.13;
    circle(210+166*Math.cos(a),170+114*Math.sin(a),i%2?2:4,"#8dffde");
  }
  line(203,174,246,133,"#fa8e42",34);
  line(202,177,249,127,"#ffef7d",15);
  poly([232,124,210,88,263,88,308,155,294,207,261,176],"#ef485e");
  poly([216,139,245,93,301,65,339,61,329,98,284,152,244,172],"#e2f7ff");
  poly([244,172,329,98,285,153],"#71b3e8");
  poly([301,65,339,61,329,98],"#ff5852");
  circle(278,113,23,"#1e3855");
  circle(278,113,17,"#4ed7ec");
  circle(273,107,6,"#f8ffeb");
  rect(312,163,79,52,"#ffca87",6);
  rect(312,158,79,50,"#fff9da",6);
  poly([312,161,352,195,391,161],"#ff865b");
  poly([312,158,352,185,391,158],"#fff3ca");
  spark(155,52,27,"#ffed93");
  spark(415,201,25,"#ffcb49");
  spark(365,64,18,"#ffffff");
}
