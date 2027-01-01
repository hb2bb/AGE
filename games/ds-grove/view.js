function draw(s,ms,config){
  // 夜空渐变背景
  rect(0,0,540,960,'#0d1f14');
  rect(0,0,540,300,'#122b1c');
  rect(0,300,540,660,'#0d1f14');
  // 深色树冠剪影
  for(let i=0;i<5;i++){
    let x=40+i*120;
    circle(x,80,120,'#0e2516');
    circle(x-45,60,85,'#0c1f12');
    circle(x+50,65,90,'#0f2818');
  }
  // 中层树冠
  for(let i=0;i<6;i++){
    let x=70+i*85;
    circle(x,160,70,'#153522');
    circle(x-30,140,50,'#123020');
    circle(x+35,145,55,'#173a24');
  }
  // 草地纹理细节
  for(let i=0;i<60;i++){
    let gx=(i*37)%540;
    let gy=180+(i*23)%700;
    circle(gx,gy,2,'#1d3b26');
    line(gx,gy,gx+9,gy-7,'#244a30',1);
    if(i%3==0) circle(gx+4,gy-4,1,'#2e5a3a');
  }
  // 远山轮廓
  poly([0,260,60,230,120,250,200,220,280,255,360,225,440,248,540,220,540,280,0,280],'#0a1e12');
  // 三条弯曲路径
  drawPathWay(s,0);
  drawPathWay(s,1);
  drawPathWay(s,2);
  // 塔位石台
  for(let i=0;i<s.towerSlots.length;i++){
    drawSlot(s.towerSlots[i],s.selectedSlot===i,ms);
  }
  // 已建塔
  for(let tw of s.towers){
    drawTower(tw,ms);
  }
  // 敌人（带血条）
  for(let e of s.enemies){
    drawEnemy(e,ms);
  }
  // 弹丸
  for(let p of s.projectiles){
    drawProjectile(p);
  }
  // 特效
  for(let ef of s.effects){
    drawEffect(ef,ms);
  }
  // 树心
  drawCore(s,ms);
  // 底部卡牌面板
  drawCards(s,ms);
  // HUD
  drawHUD(s,ms);
  // 消息提示
  if(s.msg && !s.result){
    rect(150,870,240,40,'#0a140e',16);
    text(s.msg,270,894,16,'#f5e9c0');
  }
  // 结局画面
  if(s.result){
    rect(0,0,540,960,'#000000aa');
    if(s.result==='victory'){
      text('胜利！树心重焕生机',270,360,42,'#d4ffc8');
      circle(270,430,50,'#ffe0a0');
      circle(270,430,30,'#fff0c0');
      text('你守住了这片森林',270,510,28,'#e0ffd9');
      text('点击任意处重新开始',270,600,24,'#b8d9b0');
    } else {
      text('树心枯萎了...',270,380,40,'#f2a0a0');
      circle(270,450,50,'#4a3322');
      circle(270,450,30,'#372617');
      text('森林陷入沉寂',270,520,28,'#f0c0c0');
      text('点击任意处重新开始',270,600,24,'#d9b0b0');
    }
  }
  // 游戏初始引导
  if(!s.started && !s.result){
    rect(70,300,400,220,'#0a140e',20);
    text('萤火守林',270,355,42,'#d4ffc8');
    text('点击屏幕开始守护树心',270,415,22,'#e0ffd9');
    text('布置植物塔，抵挡三波虫群',270,455,20,'#b8d9b0');
    text('选择塔位后点击卡牌确认',270,490,18,'#b8d9b0');
  }
}

function drawPathWay(s,pathIndex){
  let pts = pathIndex===0?[{x:0,y:420},{x:100,y:420},{x:250,y:380},{x:340,y:450},{x:470,y:420},{x:540,y:420}]
    : pathIndex===1?[{x:0,y:640},{x:120,y:640},{x:250,y:600},{x:360,y:660},{x:480,y:640},{x:540,y:640}]
    : [{x:0,y:230},{x:80,y:230},{x:200,y:220},{x:300,y:260},{x:420,y:230},{x:540,y:230}];
  for(let i=0;i<pts.length-1;i++){
    line(pts[i].x,pts[i].y,pts[i+1].x,pts[i+1].y,'#3b6b3e',18);
    line(pts[i].x-2,pts[i].y-2,pts[i+1].x-2,pts[i+1].y-2,'#4c8a50',12);
  }
  // 落叶斑点
  for(let i=0;i<10;i++){
    let t=(i/9);
    let px=lerp(pts[0].x,pts[5].x,t)+ (i%3-1)*8;
    let py=lerp(pts[0].y,pts[5].y,t)+ (i%2)*6;
    circle(px,py,2,'#6b4a32');
    circle(px+3,py+1,2,'#7b5a3e');
    if(i%4==0) circle(px-2,py+3,1,'#5a3a22');
  }
}

function drawSlot(slot,selected,ms){
  // 石台底座
  circle(slot.x,slot.y+6,22,'#202e24');
  rect(slot.x-18,slot.y-3,36,10,'#3f5c46',6);
  circle(slot.x,slot.y+2,16,'#2c4432');
  if(selected){
    circle(slot.x,slot.y,22,'#b8d9b0');
    circle(slot.x,slot.y,15,'#7ca67c');
    for(let i=0;i<8;i++){
      let ang=ms/300+i*0.785;
      let ox=Math.cos(ang)*30;
      let oy=Math.sin(ang)*30;
      circle(slot.x+ox,slot.y+oy,2,'#e0ffd9');
    }
  } else if(!slot.built){
    circle(slot.x,slot.y,14,'#5a7a5e');
    circle(slot.x,slot.y,7,'#3a4a3e');
    // 浮动光点
    for(let i=0;i<5;i++){
      let a=ms/500+i*1.256;
      let ox=Math.cos(a)*24;
      let oy=Math.sin(a)*24;
      circle(slot.x+ox,slot.y+oy,2,'#e0ffd9');
      if(i%2==0) circle(slot.x+ox*0.6,slot.y+oy*0.6,1,'#b0f0b0');
    }
  } else {
    circle(slot.x,slot.y,12,'#405840');
    circle(slot.x,slot.y,5,'#2c3e30');
  }
}

function drawTower(tw,ms){
  if(tw.type==='shooter'){
    // 萤火射手：花朵与萤光
    line(tw.x,tw.y,tw.x,tw.y-35,'#2e6b3f',6);
    let pulse=1+0.12*Math.sin(ms/160);
    for(let i=0;i<6;i++){
      let ang=ms/500+i*1.047;
      circle(tw.x+Math.cos(ang)*16*pulse,tw.y-35+Math.sin(ang)*16*pulse,7,'#f5d0a0');
    }
    circle(tw.x,tw.y-35,16*pulse,'#f5e9c0');
    circle(tw.x,tw.y-35,10*pulse,'#ffeeb0');
    circle(tw.x,tw.y-35,5,'#fff5d0');
    line(tw.x+1,tw.y-3,tw.x+1,tw.y-30,'#5fa86f',2);
    for(let i=0;i<4;i++){
      let a=ms/600+i*1.57;
      let ox=Math.cos(a)*28;
      let oy=Math.sin(a)*28;
      circle(tw.x+ox,tw.y-20+oy,2,'#ffffb0');
    }
  } else {
    // 冰霜爆破菇
    circle(tw.x,tw.y-15,22,'#5a8ab0');
    circle(tw.x,tw.y-15,16,'#7ca6cc');
    for(let i=0;i<4;i++){
      let ang=ms/400+i*1.57;
      line(tw.x+Math.cos(ang)*18,tw.y-15+Math.sin(ang)*18,tw.x+Math.cos(ang)*9,tw.y-15+Math.sin(ang)*9,'#b0d4ef',2);
    }
    rect(tw.x-8,tw.y-15,16,22,'#d0e8f0',4);
    circle(tw.x,tw.y+10,18,'#a0c8e0');
    for(let i=0;i<6;i++){
      let a=ms/700+i*1.04;
      let ox=Math.cos(a)*26;
      let oy=Math.sin(a)*26;
      circle(tw.x+ox,tw.y+oy,2,'#d0e8ff');
    }
  }
}

function drawEnemy(e,ms){
  let moving = ms%300<150;
  if(e.hp < e.maxHp){
    rect(e.x-15,e.y-20,30,5,'#401010',2);
    rect(e.x-14,e.y-19,28*(e.hp/e.maxHp),3,'#e04030');
  }
  if(e.type==='fly'){
    let flap = moving?Math.sin(ms/30)*6:0;
    line(e.x-12,e.y-4,e.x-24,e.y-12+flap,'#a0e8f0',2);
    line(e.x+12,e.y-4,e.x+24,e.y-12+flap,'#a0e8f0',2);
    circle(e.x-4,e.y-2,3,'#e0f0ff');
    circle(e.x+4,e.y-2,3,'#e0f0ff');
    circle(e.x,e.y,8,'#c0e8b0');
    circle(e.x,e.y,3,'#609060');
    line(e.x-3,e.y+6,e.x-6,e.y+12,'#90c890',1);
    line(e.x+3,e.y+6,e.x+6,e.y+12,'#90c890',1);
  } else if(e.type==='beetle'){
    let legLift=moving?2:0;
    circle(e.x,e.y-2,14,'#5a3a2a');
    rect(e.x-12,e.y-5,24,10,'#4c2f20',5);
    circle(e.x-4,e.y-8,5,'#6a4a3a');
    line(e.x-14,e.y+5-legLift*2,e.x-8,e.y+10,'#3d281a',2);
    line(e.x+14,e.y+5-legLift*2,e.x+8,e.y+10,'#3d281a',2);
    line(e.x-6,e.y-16-legLift,e.x-4,e.y-6,'#3d281a',2);
    line(e.x+6,e.y-16-legLift,e.x+4,e.y-6,'#3d281a',2);
  } else if(e.type==='brute'){
    circle(e.x,e.y+2,18,'#4a3020');
    rect(e.x-16,e.y-3,32,14,'#3d281a',7);
    line(e.x-18,e.y+10,e.x-8,e.y+14,'#2d1a10',3);
    line(e.x+18,e.y+10,e.x+8,e.y+14,'#2d1a10',3);
    line(e.x-6,e.y-8,e.x-2,e.y-2,'#2a1a10',2);
    line(e.x+6,e.y-8,e.x+2,e.y-2,'#2a1a10',2);
    circle(e.x-5,e.y-10,7,'#3d281a');
    circle(e.x+5,e.y-10,7,'#3d281a');
    circle(e.x-2,e.y-12,2,'#e0e0e0');
    circle(e.x+2,e.y-12,2,'#e0e0e0');
  }
}

function drawProjectile(p){
  circle(p.x,p.y,5,'#fff5a0');
  circle(p.x,p.y,2,'#ffffff');
  line(p.x-8,p.y,p.x-15,p.y,'#ffffc0',2);
}

function drawEffect(ef,ms){
  if(ef.type==='frost'){
    circle(ef.x,ef.y,ef.radius*0.9,'#b4dcff55');
    circle(ef.x,ef.y,ef.radius*0.6,'#a0c8f0aa');
    for(let i=0;i<10;i++){
      let ang=ms/200+i*0.628;
      let r=ef.radius*(0.4+0.3*Math.sin(ms/100+i));
      circle(ef.x+Math.cos(ang)*r,ef.y+Math.sin(ang)*r,2,'#e0f0ff');
    }
  } else if(ef.type==='hit'){
    circle(ef.x,ef.y,8,'#fff5a0');
    line(ef.x-12,ef.y,ef.x+12,ef.y,'#fff5a0',2);
    line(ef.x,ef.y-12,ef.x,ef.y+12,'#fff5a0',2);
  }
}

function drawCore(s,ms){
  let x=270,y=60;
  circle(x,y,48,'#3d5a2e');
  circle(x,y,32,'#4e6b3a');
  circle(x-18,y-12,28,'#2e6b3f');
  circle(x+18,y-12,28,'#2e6b3f');
  circle(x,y-22,34,'#3a8050');
  circle(x,y-30,16,'#4c9950');
  let pulse=1+0.25*Math.sin(ms/300);
  circle(x,y,10*pulse,'#ffe0a0');
  circle(x,y,5*pulse,'#fff0c0');
  for(let i=0;i<8;i++){
    let a=ms/500+i*0.785;
    circle(x+Math.cos(a)*40,y+Math.sin(a)*40,1,'#ffeeb0');
  }
  rect(x-35,y+42,70,10,'#1a2f1d',5);
  rect(x-34,y+43,68*Math.max(0,s.coreHp/s.maxCoreHp),8,'#c0e8a0',5);
  text('树心 '+s.coreHp+'/'+s.maxCoreHp,x,y+65,16,'#e0ffd9');
}

function drawCards(s,ms){
  rect(10,780,520,170,'#0f1912',18);
  line(10,780,530,780,'#4c8a50',2);
  rect(50,800,190,100, s.selectedCard==='shooter'?'#b8d9b0':'#2e4a34',10);
  text('萤火射手',145,832,17,'#f5e9c0');
  text('40',145,868,15,'#ffeeb0');
  circle(95,825,12,'#f5e9c0');
  circle(95,825,6,'#fff5d0');
  for(let i=0;i<6;i++){
    let ang=i*1.047;
    circle(95+Math.cos(ang)*10,825+Math.sin(ang)*10,4,'#f5d0a0');
  }
  rect(300,800,190,100, s.selectedCard==='frost'?'#b8d9b0':'#2a3e44',10);
  text('冰霜爆破菇',395,832,17,'#f5e9c0');
  text('30',395,868,15,'#ffeeb0');
  circle(350,825,14,'#5a8ab0');
  circle(350,825,8,'#a0c8e0');
  circle(345,822,3,'#d0e8ff');
  rect(200,910,140,36, s.selectedCard?'#4c8a50':'#2a3a2e',18);
  text('确认布置',270,934,18,'#e0ffd9');
}

function drawHUD(s,ms){
  rect(8,8,120,64,'#0f1912',14);
  text('萤光 '+s.firefly,68,32,16,'#ffeeb0');
  text('波次 '+s.wave+'/3',68,56,14,'#e0ffd9');
  if(s.selectedSlot>=0 && s.selectedSlot < s.towerSlots.length){
    let slot=s.towerSlots[s.selectedSlot];
    text('已选塔位',slot.x,slot.y-40,14,'#b8d9b0');
  }
  if(s.selectedCard){
    text('已选卡牌',270,775,14,'#b8d9b0');
  }
}