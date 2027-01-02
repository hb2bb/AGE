"use strict";
// Original cover illustrations. Catalog metadata only, no simulation or network access.
function coverTheme(item){
  const title=item.title||"",description=title+(item.detail||"");
  const choices=[
    [/焰羽|小鸟|弹弓/,"bird","动作"],[/棱镜|水晶|折射/,"prism","益智"],
    [/月港|引航/,"port","休闲"],[/云礁|飞船/,"ship","射击"],
    [/雷暴|火力|飞机|射击|战机/,"jet","射击"],[/赤砂/,"duel","动作"],
    [/拳|格斗|擂台/,"boxing","动作"],[/引力|邮差|星球|太空/,"orbit","益智"],
    [/守林|植物|蘑菇|森林/,"forest","策略"],[/飞鱼|珊瑚/,"fish","休闲"],
    [/渔|钓鱼/,"lake","休闲"],[/糖|三消|消除/,"candy","益智"],
    [/灯塔|塔防|防守|策略/,"tower","策略"],[/解谜|谜题|方块|拼图/,"prism","益智"],
    [/跳跃|跑酷|战斗|闪避/,"duel","动作"]
  ];
  const hit=choices.find(([re])=>re.test(title))||choices.find(([re])=>re.test(description));
  return hit?{scene:hit[1],genre:hit[2]}:{scene:"world",genre:"休闲"};
}

function drawCover(item){
  const canvas=el("canvas");
  canvas.width=512;canvas.height=288;canvas.setAttribute("aria-hidden","true");
  const c=canvas.getContext("2d"),scene=item.scene;
  c.scale(2,2);c.lineJoin="round";c.lineCap="round";
  let seed=93;
  for(const ch of item.game||item.title||"")seed=(Math.imul(seed,31)+ch.charCodeAt(0))>>>0;
  const rand=n=>((seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296)*n;
  const grad=(y,h,...colors)=>{
    const g=c.createLinearGradient(0,y,0,h);
    colors.forEach((col,i)=>g.addColorStop(i/(colors.length-1),col));return g;
  };
  const box=(color,x,y,w,h)=>{c.fillStyle=color;c.fillRect(x,y,w,h)};
  const sky=(...colors)=>box(grad(0,144,...colors),0,0,256,144);
  function path(color,d,line,width=1){
    const p=new Path2D(d);
    if(color){c.fillStyle=color;c.fill(p)}
    if(line){c.strokeStyle=line;c.lineWidth=width;c.stroke(p)}
  }
  function dot(color,x,y,r,ry=r){
    c.fillStyle=color;c.beginPath();c.ellipse(x,y,r,ry,0,0,Math.PI*2);c.fill();
  }
  function glow(color,x,y,r){
    const g=c.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,color);g.addColorStop(1,color.slice(0,7)+"00");dot(g,x,y,r);
  }
  function at(x,y,k,angle,fn){
    c.save();c.translate(x,y);c.rotate(angle);c.scale(k,k);fn();c.restore();
  }
  function star(x,y,k,color="#fff"){
    at(x,y,k,0,()=>path(color,"M0 -7L1 -1L5 0L1 1L0 7L-1 1L-5 0L-1 -1Z"));
  }
  function dust(count,bottom=144,col="#fff"){
    for(let i=0;i<count;i++){
      const x=rand(256),y=rand(bottom);
      if(i%12)dot(col+"a0",x,y,.2+rand(.65));else star(x,y,.28+rand(.55),col);
    }
  }
  function hills(y,color,height){
    let d="M-5 150";
    for(let x=-5;x<270;x+=8)d+=" L"+x+" "+(y-rand(height)-Math.abs(x-130)*.1);
    path(color,d+" V150Z");
  }
  function clouds(y,color){
    for(let i=0;i<11;i++){
      const x=rand(280)-20,b=y+rand(29);
      for(let j=0;j<5;j++)dot(color,x+j*6,b-j%2*3,5+rand(13),2+rand(6));
    }
  }
  function pine(x,y,k,color){
    at(x,y,k,0,()=>path(color,"M0 -45L7 -27H4L12 -16H7L16 -3H2V1H-2V-3H-16L-7 -16H-12L-4 -27H-7Z"));
  }
  function sea(y,color,shine,x){
    box(color,0,y,256,144-y);
    for(let i=0;i<130;i++)box("#ffffff24",rand(256),y+rand(144-y),2+rand(21),.25+rand(1));
    for(let i=0;i<45;i++){
      const h=rand(144-y),w=4+rand(16);
      box(shine,x+(rand(1)-.5)*(h+18)-w/2,y+h,w,rand(1.6));
    }
  }
  function tower(x,y,k){
    at(x,y,k,0,()=>{
      path("#223056","M-29 4L-13 -4L-7 -5L-5 -40H5L8 -8L14 -6L26 1Z");
      path("#ffdbae","M-6 -6L-4 -36H4L5 -6Z");
      path("#eb574e","M-6 -14L-5 -21L5 -25V-17ZM-4 -31V-36H4Z");
      box("#152349",-8,-39,16,3);box("#ffed7f",-5,-47,10,8);
      path("#202448","M-9 -47L0 -54L9 -47Z");glow("#ffb431b0",0,-43,19);
    });
  }
  if(scene==="bird"){
    sky("#d54143","#ffa449","#ffe18d");glow("#fff089",166,61,85);dot("#fff3ac",166,61,44);
    clouds(58,"#ffed9b70");hills(101,"#e67942",12);hills(121,"#af3d3e",21);
    for(let i=0;i<11;i++)pine(152+i*11,134+rand(15),.4+rand(.8),"#7b2637");
    path("#701f39","M0 42L140 65L0 121Z");path("#ff8a28","M0 52L143 65L0 108L59 76Z");
    path("#fffaa4","M0 72L141 65L0 94L49 79Z");
    at(131,67,1,-.17,()=>{
      path("#b52131","M-7 -21Q-47 -62 -78 -56Q-69 -31 -57 -25L-71 -29Q-57 1 -32 7L-55 28L-18 21Z","#6f1633",3);
      path("#fe6b22","M-48 -20L-70 -49Q-38 -42 -15 -22L-18 -6L-52 -12L-35 -14Z");
      path("#ffda53","M-38 -28L-65 -46L-38 -38L-48 -36Z");
      path(grad(-38,34,"#ffab28","#fc4525","#b9133b"),"M-38 18Q-42 -7 -26 -17L-44 -35L-22 -30L-33 -47Q-6 -43 6 -30Q32 -27 37 1L21 24L8 26L-14 42L-10 28L-35 38L-24 23Z","#6e1834",2.8);
      path("#fff3b1","M-17 21Q-9 11 12 9L31 8Q17 33 -17 21");
      path("#ffbd29","M27 -5L56 5L25 12L33 5L22 1Z","#742637",2);
      path("#fff9da","M-7 -12Q1 14 19 1L25 -9L14 -5Z","#612439",2);
      dot("#32142b",15,-2,4);dot("#fff",16,-3,1.4);
      path("#73182d","M-16 -23L18 -9L29 -15L24 -5L14 -3L-8 -12Z");
    });
    dust(35,144,"#fff9be");
  }else if(scene==="prism"){
    sky("#160e40","#4f2699","#150f36");glow("#7b45ff",125,75,102);dust(92);
    for(let i=0;i<18;i++){
      const x=rand(256);
      at(x,156,.4+rand(1),rand(.7)-.35,()=>path("#281757","M-15 0L-11 -28L0 -50L10 -24L15 0Z","#9066ed",.6));
    }
    const colors=["#ff4678","#ff9428","#ffe851","#62fbaa","#47dfff","#9685ff"];
    colors.forEach((color,i)=>{
      const d="M139 74L270 "+(0+i*25);
      path(null,d,color+"44",12);path(null,d,color,5);path(null,d,"#ffffff77",1.2);
    });
    path(null,"M-1 61L108 73","#a4dfff66",12);path(null,"M-1 61L108 73","white",3);
    at(126,72,1,.09,()=>{
      path(grad(-49,45,"#f1fdff","#54cdff","#7e45e8"),"M0 -54L52 30L-8 47L-59 20Z","#d4f2ff",2);
      path("#4137b9","M-59 20L-8 47L-1 -52Z");
      path("#65f5ff","M-59 20L-28 9L0 -54L-43 15Z");
      path("#4f21a1","M-28 9L-8 47L52 30L5 17Z");
      path("#ff98ec","M-28 9L28 7L52 30L5 17Z");
      path("#b9caff","M0 -53L-28 9L-9 2Z");
      path("#87e5ff","M-59 20L-28 9L-8 47Z");
      path(null,"M0 -54L-8 47L-28 9L52 30L0 -54L-59 20L-8 47L52 30","#fff",1.2);
      glow("#ffffffcd",-28,9,22);star(-28,9,1.7);star(0,-53,1.3);star(52,30,1.3);
    });
  }else if(["port","tower","lake"].includes(scene)){
    const gold=scene==="lake",pink=scene==="tower";
    sky(...(gold?["#37255e","#ee7164","#ffcf6e"]:pink?["#322768","#d664ac","#ffbc6d"]:["#0e1a51","#286b9c","#66fbe3"]));
    dust(57,79);glow(gold?"#ffc367":"#75eeff88",151,53,77);dot(gold?"#fff2a3":"#e0fff6",151,53,32);
    clouds(60,"#ffe9d233");hills(94,gold?"#c55650":"#4a659b",12);hills(108,gold?"#682e54":"#27376b",23);
    sea(97,grad(95,144,gold?"#fa8b58":"#42bfc2","#172453"),"#fff6b699",151);
    if(gold){
      for(let j=0;j<6;j++)pine(13*j-5,107,1+rand(.9),"#261c45");
      path("#261739","M64 107L144 106L133 116H79Z");dot("#331c3a",103,88,6);
      path("#321b3a","M92 105L96 93L109 93L117 104ZM91 86L101 78L115 86Z");
      path(null,"M104 101Q149 45 180 114","#231834",1.2);glow("#ffcb4799",84,100,16);box("#ffed7d",82,98,4,6);
    }else{
      path("#fff7ac50","M86 35L260 0L260 57Z");
      for(let i=0;i<12;i++){
        const y=61+rand(24);
        box("#131b43",i*6,y,8,40);box("#ffd178",i*6+1,y+3,2,3);
      }
      tower(86,102,1.55);for(let j=0;j<6;j++)pine(10*j,103,.6+rand(.7),"#101837");
      path("#101537","M0 100L34 87L99 97L131 114L0 127Z");
      path("#201939","M178 101H205L199 105H184Z");path("#ffc56f","M190 98V79L180 98ZM192 98V83L199 98Z");
    }
    for(let j=0;j<14;j++)dot("#100f30",rand(110)-30,145-rand(11),rand(35),rand(10));
  }else if(scene==="jet"||scene==="ship"){
    if(scene==="jet"){
      sky("#0a3686","#28a6ff","#c4f6ff");
      clouds(80,"#92daff");clouds(95,"#ecffff");clouds(115,"#89c3fd");
    }else{sky("#0c103c","#5439c4","#d3469c");glow("#de50bf",107,102,110);dust(86)}
    for(let i=0;i<18;i++)at(rand(290),rand(140),1,-.55,()=>box("#ffffff75",0,0,rand(68),rand(2)));
    function fighter(x,y,k){
      at(x,y,k,-.55,()=>{
        const accent=scene==="jet"?"#ed324f":"#10deca";
        for(const sign of [-1,1]){
          c.save();c.scale(1,sign);
          path("#fff5a6","M-51 4L-136 11L-55 16Z");
          path("#ff8246","M-40 2L-88 12L-39 14Z");
          path("#262547","M-55 0L-64 25L-33 18L-45 50L25 10L45 8L75 0Z","#112758",2);
          path("#aed7ff","M-24 10L-42 47L21 10Z");
          path("#fafaff","M-24 11L-34 32L9 11Z");
          path(accent,"M-37 36L-42 47L-18 32L-11 19Z");
          path("#e9edff","M-52 4L-60 23L-24 10L-33 0Z");
          path(accent,"M-52 3L-59 22L-51 19L-43 6Z");
          path("#283363","M-49 7H-2L-16 14H-53Z");path("#56e4ff","M-51 9H-12L-33 11H-54Z");
          path(accent,"M-22 1L5 13L34 6L75 0Z");c.restore();
        }
        path("#f6fbff","M-35 -5L25 -11L76 0L28 8L-34 3Z");
        path("#87a4d8","M-35 2L58 0L28 8Z");path("#233256","M0 0Q15 -17 42 -1L22 4Z");
        path("#6cf3fc","M8 -3Q23 -12 36 -2L24 0Z");
      });
    }
    fighter(45,52,.3);fighter(198,107,.4);fighter(131,69,1.1);
  }else if(scene==="boxing"||scene==="duel"){
    const red=scene==="duel";
    sky(...(red?["#4b1934","#fc7638","#581a25"]:["#090d38","#61248c","#1e1239"]));
    glow(red?"#fff190":"#ff47cc",128,71,70);dust(65);
    for(let i=0;i<3;i++){
      const y=90+i*17;
      path(null,"M-5 "+y+" Q125 "+(y+16)+" 261 "+y,"#180f38",6);
      path(null,"M-5 "+y+" Q125 "+(y+16)+" 261 "+y,i%2?"#84e9fc":"#ff5062",2);
    }
    for(let i=0;i<27;i++)at(128,70,1,rand(6.28),()=>path("#ffefb899","M35 0L177 -2V2Z"));
    function glove(side,base,light,shadow){
      c.save();c.translate(128,66);c.scale(side,1);c.rotate(.64);
      path(shadow,"M-86 -21L-19 -16L-12 10L-64 34L-87 25Z","#1f1033",4);
      path(base,"M-100 -20L-57 -15V25L-120 33Z","#180d30",4);
      path("#e1ddf1","M-79 -21H-68L-69 29H-80Z");box("#251835",-67,-11,10,28);
      path(grad(-39,25,light,base,shadow),"M-52 15Q-72 -10 -57 -26Q-47 -40 -25 -38Q-3 -39 -2 -22L-2 5Q-4 18 -20 21Z","#170e2e",3);
      path(base,"M-58 17Q-43 -5 -21 5Q-10 15 -34 29L-53 26Z","#220d2e",3);
      path(light,"M-56 -12Q-53 -38 -15 -31L-40 -24ZM-46 11Q-35 3 -22 10L-32 10Z");
      path("#fff9e9","M-48 -25Q-41 -34 -27 -31Z");c.restore();
    }
    glove(1,"#f5244b","#ff9361","#730e3b");
    glove(-1,red?"#eb4830":"#3259e3",red?"#ffca54":"#49eaff","#231461");
    glow("#ffdd72",128,54,28);star(128,54,5,"#fff26e");star(128,54,3);
  }else if(scene==="orbit"){
    sky("#24114c","#803788","#ff8660");dust(85);
    at(159,71,1,-.32,()=>{
      dot(grad(-50,50,"#ffda90","#fc6c46","#a32a65"),0,0,49);
      c.save();c.beginPath();c.arc(0,0,49,0,7);c.clip();
      for(let i=0;i<7;i++)dot("#ffdd8840",rand(80)-40,rand(80)-40,rand(44),rand(6));
      dot("#712b7755",14,32,51,46);c.restore();
      path("#ffbd78","M-46 -8C-174 25 167 33 46 -8Q66 -7 72 0C68 34 -88 33 -78 1Q-70 -6 -46 -8");
      path(null,"M-82 4C-80 36 84 34 78 2","#fff2ab",1.5);
    });
    at(77,69,1,-.73,()=>{
      path("#ff6735","M-16 -7L-79 0L-16 9Z");path("#ffef80","M-15 -5L-65 0L-9 6Z");
      path("#ed3659","M-17 0L-30 23L15 3V-3L-30 -23Z","#33193c",2);
      path("#fffbe9","M-23 -8Q10 -19 35 0Q14 19 -23 8Z","#2a1445",2);
      path("#fa4959","M13 -10L35 0L13 10Z");dot("#311746",0,0,8);dot("#40d1ff",0,0,5);dot("#fff",1,-2,2);
      box("#353567",-22,-10,4,20);
    });star(209,35,1.4);
  }else if(scene==="forest"){
    sky("#085562","#57c791","#fbf487");
    glow("#ffffac",122,75,78);
    for(let i=0;i<22;i++){
      const x=rand(256),w=rand(15)+4;
      box("#09445444",x,0,w,128);dot("#113e5055",x,0,w*2,w*3);
    }
    hills(138,"#20725b",16);hills(150,"#123e40",12);
    for(const x of [0,223]){
      box("#092f3a",x,0,30,144);
      for(let i=0;i<35;i++)dot("#083642",x+rand(132)-52,rand(39)-14,rand(19));
    }
    function mushroom(x,y,k,cap){
      at(x,y,k,0,()=>{
        dot("#143438",0,4,30,5);
        path("#ffe5a4","M-15 -27Q-29 8 0 3Q29 9 14 -29Z","#14383d",2.5);
        dot("#312436",-6,-10,2.1,3.6);dot("#312436",6,-10,2.1,3.6);
        path(cap,"M-34 -24Q-34 -40 -12 -55Q0 -62 12 -56Q32 -46 35 -24Q34 -15 0 -19Q-35 -14 -34 -24Z","#113737",2.5);
        dot("#fff1bb",-14,-40,7,6);dot("#fff1bb",12,-30,8,5);dot("#ffe696",4,-51,5,3);
        path(null,"M-27 -33Q-13 -56 2 -55","#fff7be",2);
      });
    }
    mushroom(110,122,1.48,"#f35a36");mushroom(168,123,.87,"#34dfcf");mushroom(57,127,.59,"#ffb325");
    for(let i=0;i<36;i++){
      const x=rand(256),y=rand(134);
      glow("#e2ff56a0",x,y,8);dot("#fffab0",x,y,.6+rand(1.1));
    }
  }else if(scene==="fish"){
    sky("#068bc7","#61e4ef","#fff3c1");clouds(10,"#ffffff99");
    for(let i=0;i<18;i++)dot(i%2?"#007eca":"#1961a3",i*16,148,24,30+rand(15));
    dust(33);
    at(129,72,1.25,-.26,()=>{
      path("#ffa337","M-17 -7L-59 -25L-51 -3L-58 16L-20 6Z","#174276",2);
      path("#23c3ef","M-27 -8L-29 -36Q-7 -34 13 -21Z","#174276",2);
      path(grad(-20,20,"#197ee8","#5cefff","#fffde8"),"M-39 0Q3 -38 36 -14Q59 12 22 22Q-4 28 -39 0Z","#163a6a",2);
      path("#e6fbff","M-2 1L-42 -22Q-37 -1 -15 9Z","#14408a",2);
      dot("#fff",22,-4,10);dot("#1c3152",24,-4,7);dot("#fff",26,-6,2.6);
      path(null,"M26 10Q35 14 40 6","#19426a",1.6);
    });
  }else if(scene==="candy"){
    sky("#b734a1","#ff95b1","#8f43ba");dust(76);
    for(let i=0;i<24;i++){
      const x=i%6,y=Math.floor(i/6);
      at(x*49+1,y*46+2,1,rand(.8)-.4,()=>{
        const colors=["#3dd9ef","#f84477","#91dc4a","#ffba29","#a884fd"];
        const candy=colors[(x+2*y)%5];
        c.fillStyle="#fff3";c.beginPath();c.roundRect(-20,-20,40,40,11);c.fill();
        c.fillStyle=candy;c.beginPath();c.roundRect(-16,-16,32,32,9);c.fill();
        path("#fff9","M-13 -5Q-16 -16 6 -13Q-8 -11 -13 -5");path("#400e6b44","M-11 11Q10 13 14 -7Q20 22 -11 11");
      });
    }
    at(128,72,1,.18,()=>{
      path("#ffbc24","M0 -43L13 -16L44 -13L22 8L27 37L0 23L-27 37L-22 8L-44 -13L-13 -16Z","#fff3a9",4);
      dot("#4b2159",-9,0,3,6);dot("#4b2159",9,0,3,6);star(-28,-15,2);
    });
  }else{
    const hue=Math.floor(rand(360)),tone=(offset,l)=>"hsl("+((hue+offset)%360)+" 63% "+l+"%)";
    sky(tone(0,22),tone(35,65),tone(80,82));dust(60);
    dot("#ffebb2",82+rand(100),50,28+rand(15));
    for(let j=0;j<4;j++)hills(94+j*19,tone(7*j,46-j*10),18);
    for(let j=0;j<22;j++)pine(rand(256),155,.3+rand(1.2),tone(0,11));
  }
  return canvas;
}
