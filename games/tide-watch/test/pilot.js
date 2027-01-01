// Pick a free tile in a threatened lane. Use only normal player inputs.
function play(s,ms,config){
  if(!ms)return "down:space";
  if(s.energy<40)return "";
  const towers=s.entities.filter(e=>e.kind==="tower");
  const threats=s.entities.filter(e=>e.kind==="enemy").sort((a,b)=>a.x-b.x);
  for(const lane of threats.map(e=>e.lane).concat([2,0,4,1,3])){
    const row=towers.filter(t=>t.lane===lane);
    const demand=threats.filter(e=>e.lane===lane).length;
    if(row.length>=Math.min(3,Math.max(1,demand)))continue;
    for(let col=0;col<3;col++)
      if(!row.some(t=>t.col===col))return "press:"+(72+64*col)+":"+(252+101*lane);
  }
  return "";
}
