function draw(s,ms,config){
  var cp=config.palette||['#FF7A5C','#F9D56E','#1B4F72'];
  var T=s.time||0;
  var p=s.player||{x:150,y:360,tilt:0,wingT:0,inv:0,vy:0};
  var started=s.started||false;
  var result=s.result||'';
  function wrap(x,m){return ((x%m)+m)%m;}
  var shakeX=0, shakeY=0;
  if(s.shake>0){shakeX=Math.sin(T*95)*5*s.shake/0.2; shakeY=Math.cos(T*103)*4*s.shake/0.2;}
  function offX(x){return x+shakeX;}
  function offY(y){return y+shakeY;}
  function flatten(pts){var a=[];for(var i=0;i<pts.length;i++){a.push(pts[i][0],pts[i][1]);}return a;}
  function rpPoint(px,py,cx,cy,a){var dx=px-cx,dy=py-cy,ca=Math.cos(a),sa=Math.sin(a);return [cx+dx*ca-dy*sa,cy+dx*sa+dy*ca];}
  var skyColors=['#2C1B55','#552B67','#8B3A6A','#C9565C','#F37E55','#F9C56A'];
  for(var i=0;i<skyColors.length;i++){rect(0,i*130,540,132,skyColors[i]);}
  var sunX=400,sunY=245;
  circle(sunX,sunY,96,'#FFD08A55');
  circle(sunX,sunY,72,'#FFB86B77');
  circle(sunX,sunY,52,'#FFE17A');
  var cloudCols=['#F9A48C88','#FFD8B8AA','#F6B9A188','#F8C8A188'];
  for(var i=0;i<8;i++){
    var cx=wrap(i*260 - T*12, 1160)-130;
    var cy=80+((i*97)%330);
    var sc=0.7+((i*37)%30)/40;
    var ci=i%cloudCols.length;
    var j;
    for(j=0;j<6;j++){circle(cx+Math.sin(j*2.1)*22*sc,cy+Math.cos(j*1.7)*10*sc,(14+j*5)*sc,cloudCols[ci]);}
    circle(cx-26*sc,cy+4*sc,20*sc,cloudCols[ci]);
    circle(cx+28*sc,cy+2*sc,22*sc,cloudCols[ci]);
    circle(cx+6*sc,cy-10*sc,18*sc,cloudCols[ci]);
  }
  rect(0,780,540,180,cp[2]==='#1B4F72'?cp[2]:'#1B4F72');
  for(var d=0;d<5;d++){rect(0,806+d*34,540,34,'#143E5A');}
  for(var x=0;x<540;x+=10){
    var wy=775+Math.sin(x*0.06+T*3.4)*8;
    line(x,wy,x+10,775+Math.sin((x+10)*0.06+T*3.4)*8,'#C7E5F0AA',2);
  }
  for(var r2=0;r2<12;r2++){
    var ry=785+r2*4+Math.sin(T*2+r2)*3;
    line(sunX-20-r2*6,ry,sunX+20+r2*6,ry,'#FFE08A33',3);
  }
  if(s.stars){
    for(var si=0;si<s.stars.length;si++){
      var st=s.stars[si];
      if(st.collected) continue;
      var sty=st.y+Math.sin(st.phase)*6;
      var stx=offX(st.x);
      var str=offY(sty);
      circle(stx,str,st.r+6,'#F9D56E55');
      var pts=[];
      for(var k=0;k<10;k++){
        var ang=st.phase*0.5 + k*Math.PI/5;
        var rad=k%2===0?st.r:st.r*0.45;
        pts.push(stx+Math.cos(ang)*rad,str+Math.sin(ang)*rad);
      }
      poly(pts,'#F9D56E');
    }
  }
  if(s.gates){
    var knobCols=['#F57A5C','#E25D4A','#C9443B'];
    for(var gi=0;gi<s.gates.length;gi++){
      var g=s.gates[gi];
      if(g.x<-140||g.x>680) continue;
      var gx=offX(g.x);
      var topY=offY(g.y - g.gap*0.5);
      var bottomY=offY(g.y + g.gap*0.5);
      poly([gx-24,topY+170,gx+24,topY+170,gx+20,topY,gx-20,topY],'#D84F3C');
      for(var k2=0;k2<5;k2++){
        var ky=topY+20+k2*34;
        circle(gx-18+Math.sin(k2)*8,ky,12,knobCols[k2%3]);
        circle(gx+16+Math.cos(k2)*7,ky+8,10,knobCols[(k2+1)%3]);
      }
      line(gx-28,topY,gx+28,topY,'#FFD9A0',4);
      circle(gx-30,topY,4,'#FFE3A3');
      circle(gx+30,topY,4,'#FFE3A3');
      poly([gx-24,bottomY,gx+24,bottomY,gx+20,bottomY+180,gx-20,bottomY+180],'#D84F3C');
      for(var k3=0;k3<5;k3++){
        var ky2=bottomY+30+k3*36;
        circle(gx-16+Math.sin(k3+2)*9,ky2,13,knobCols[k3%3]);
        circle(gx+14+Math.cos(k3+1)*8,ky2+5,10,knobCols[(k3+2)%3]);
      }
      line(gx-28,bottomY,gx+28,bottomY,'#FFD9A0',4);
      circle(gx+30,bottomY,4,'#FFE3A3');
      circle(gx-30,bottomY,4,'#FFE3A3');
    }
  }
  var px=offX(p.x);
  var py=offY(p.y);
  if(!(p.inv>0 && Math.sin(T*35)>0.5)){
    var a=p.tilt*0.55;
    function rp(px2,py2){return rpPoint(px2,py2,px,py,a);}
    var body=flatten([rp(-16,-7),rp(10,-10),rp(18,0),rp(10,10),rp(-16,7),rp(-20,0)]);
    poly(body,'#4FA3D1');
    var tail=flatten([rp(-16,-5),rp(-27,-13),rp(-22,0),rp(-27,13),rp(-16,5)]);
    poly(tail,'#2E86A6');
    var topWing=flatten([rp(-3,-8),rp(-7,-23-Math.sin(p.wingT)*7),rp(7,-20-Math.sin(p.wingT)*6),rp(11,-8)]);
    poly(topWing,'#3FA7D6');
    var botWing=flatten([rp(-3,7),rp(-8,20+Math.sin(p.wingT)*5),rp(8,16+Math.sin(p.wingT)*4),rp(11,7)]);
    poly(botWing,'#2F8CB8');
    var belly=flatten([rp(-9,4),rp(5,8),rp(5,0),rp(-13,0)]);
    poly(belly,'#F4E8C1');
    var ey=rp(12,-3);
    circle(ey[0],ey[1],3.2,'#FFFFFF');
    circle(ey[0]+0.5,ey[1]-0.5,1.7,'#1B2A4A');
  }
  for(var tr=0;tr<9;tr++){
    var age=(T*2.5+tr*0.37)%1;
    circle(px-22-tr*7,py+7+Math.sin(T*10+tr)*4,(1-age)*6,'#A8D5D088');
  }
  if(!started){
    rect(0,0,540,960,'#2C1B5588');
    text('飞鱼穿云',270,300,52,'#FFE8C2');
    text('长按屏幕或空格振翅上升',270,380,24,'#FFD9A0');
    text('松开滑翔下落 · 穿过八道珊瑚门',270,430,22,'#FFFFFF');
    text('点击任意处开始',270,560,26,'#FFE3A3');
  } else {
    rect(0,16,540,56,'#1B1B2E88');
    text('星贝 '+s.score,80,46,20,'#FFE3A3');
    text('生命 '+s.lives,460,46,20,'#FFB0B0');
    text('门 '+s.gateCount+'/'+s.totalGates,270,46,22,'#F9D56E');
    rect(210,58,120,8,'#FFFFFF55');
    rect(210,58,120*Math.max(0,Math.min(s.gateCount,s.totalGates))/s.totalGates,8,'#F9D56E');
    if(s.time<3.5){text('长按上升 松开下落',270,900,18,'#FFFFFFCC');}
  }
  if(result){
    rect(0,0,540,960,'#1B163ACC');
    if(result==='win'){
      text('穿越云海！',270,340,52,'#F9D56E');
      text('成功穿过 '+s.totalGates+' 道珊瑚门',270,410,26,'#FFE3A3');
    } else {
      text('落入海水',270,340,52,'#FF7A7A');
      text('飞鱼需要休息一下',270,410,26,'#FFCFCF');
    }
    text('星贝 '+s.score+'    生命 '+s.lives,270,470,24,'#FFFFFF');
    text('点击重开',270,580,30,'#FFE3A3');
  }
}