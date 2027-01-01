function input(s,e){
  if(e.type==="down"&&["1","2","3"].includes(e.key))s.sel=Number(e.key)-1;
  if(e.type!=="press")return;
  if(e.y>740&&e.y<873){s.sel=Math.floor(e.x/180);return}
  let lane=Math.floor((e.y-201)/101),col=Math.floor((e.x-40)/64);
  if(lane<0||lane>4||col<0||col>=7)return;
  let old=s.entities.find(o=>o.kind==="tower"&&o.lane===lane&&o.col===col);
  if(old){s.energy+=Math.floor(price[old.type]/2);old.hp=0;emit("refund");return}
  if(s.energy<price[s.sel]){emit("dry");s.warn=s.t+.5;return}
  s.energy-=price[s.sel];s.placed++;
  add(s,{kind:"tower",lane,col,x:72+col*64,y:252+lane*101,type:s.sel,hp:s.sel===2?270:95,cool:0});
  flash(s,72+col*64,252+lane*101,"#97fadc");emit("build");
}
