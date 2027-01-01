function draw(s,ms){
 const gold="#ffd276",mint="#70f7f2",white="#eefaff",ink="#09152c";
 rect(0,0,W,H,ink);
 for(let i=0;i<7;i++){
   let y=(i*293+ms*.028)%1350-175,x=i%2?22:534;
   poly([x-129,y,x-24,y-102,x+134,y-60,x+85,y+93,x-33,y+139],"#102947");
   poly([x-129,y,x-24,y-102,x-36,y+22],"#17345a");
 }
 for(let i=0;i<90;i++){
   let x=i*179%540,y=(i*211+ms*(.07+i%4*.066))%960;
   line(x,y,x,y+5+i%8,i%5?"#38618a":"#a7e0ec",i%2+1);
 }
 for(let o of s.entities){
   let {x,y}=o;
   switch(o.kind){
    case "ship":
     circle(x,y,36,"#56e6ff20");sprite("pilot",x,y,77,0,false,s.shield>0&&Math.floor(ms/100)%2?.4:1);circle(x,y,4,white);break;
    case "laser":
     line(x,y,x,y+26,"#14ecdf55",10);line(x,y,x,y+19,mint,4);break;
    case "bullet":circle(x,y,11,"#ff598655");circle(x,y,7,"#ff535b");circle(x,y,4,white);break;
    case "cell":sprite("cell",x,y,39,ms/800);break;
    default:
     sprite(o.boss?"manta":"drone",x,y,o.boss?149:60,0,false,o.flash>s.t?.55:1);
     if(o.boss){rect(70,115,400,7,"#45284a");rect(70,115,400*o.hp/54,7,"#ff657c")}
   }
 }
 for(let h of s.hits)for(let i=0;i<13;i++){
   let a=i*2.4,u=2*(s.t-h.t),d=u*(60+i*3);
   circle(h.x+Math.cos(a)*d,h.y+Math.sin(a)*d,9*(1-u),i%2?gold:"#ff6742");
 }
 if(s.t-s.blast<.31)circle(s.entities[0].x,s.entities[0].y,3100*(s.t-s.blast),"#8ef7ff42");
 rect(15,21,510,80,"#0e2341ee",15);
 text("云 礁 突 围",112,70,24,white);text(String(s.score).padStart(6,"0"),281,70,26,gold);
 for(let i=0;i<5;i++)rect(389+i*23,51,16,23,i<s.hp?mint:"#2c445c",4);
 rect(24,899,492,45,"#0d243fdd",12);text("拖动飞行    ·    双击脉冲  × "+s.pulse+"    /    火力 "+s.power,270,929,17,mint);
 if(s.result){rect(42,394,456,144,ink,22);text(s.result==="WIN"?"成功突围":"护盾耗尽",270,459,38,gold);text("点击重试",270,505,17,white)}
}
