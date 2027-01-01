const X=i=>i%7, Y=i=>Math.floor(i/7);
function flip(b,i,j){[b[i],b[j]]=[b[j],b[i]]}
function runs(b){
  const groups=[];
  for(let d of [1,7])for(let i=0;i<49;i++){
    if(i>=d && (d===7||X(i)) && b[i-d]%10===b[i]%10)continue;
    const ids=[i];
    for(let j=i+d;j<49&&(d===7||X(j))&&b[j]%10===b[i]%10;j+=d)ids.push(j);
    if(ids.length>=3)groups.push({d,ids});
  }
  return groups;
}
function hint(s){
  let best=0,pair=[];
  for(let i=0;i<49;i++)for(let j of [i+1,i+7]){
    if(j>=49||j===i+1&&X(j)===0)continue;
    flip(s.b,i,j);
    let weight=runs(s.b).flatMap(a=>a.ids).reduce((v,k)=>v+1+8*s.ice.includes(k),0);
    if(s.b[i]>=40||s.b[j]>=40)weight+=10;
    if(weight>best){best=weight;pair=[i,j]}
    flip(s.b,i,j);
  }
  return pair;
}
function roll(s){return Math.floor(random()*s.colors)}
function reset(s){
  do{
    s.b=[];
    for(let i=0;i<49;i++){
      let n;
      do n=roll(s);while(X(i)>1&&n===s.b[i-1]&&n===s.b[i-2]||i>=14&&n===s.b[i-7]&&n===s.b[i-14]);
      s.b.push(n);
    }
    s.hint=hint(s);
  }while(!s.hint.length);
}
function init(c){
  let s={moves:c.moves,target:c.target,colors:c.colors,ice:c.frost.slice(),score:0,collected:0,chain:0,best:0,phase:"ready",t:0,selected:-1};
  reset(s);return s;
}
function phase(s,name){s.t=0;s.phase=name}
function input(s,e){
  if(s.phase!=="ready"||!["press","drag"].includes(e.type))return;
  let x=Math.floor((e.x-18)/72),y=Math.floor((e.y-224)/72),j=x+7*y,i=s.selected;
  if(x<0||x>6||y<0||y>6)return;
  if(i<0||Math.abs(x-X(i))+Math.abs(y-Y(i))!==1){
    if(e.type==="press")s.selected=i===j?-1:j;
    return;
  }
  s.selected=-1;s.pair=[i,j];s.chain=0;phase(s,"swap");emit("swap");
}
function resolve(s,first){
  let b=s.b,groups=runs(b),hit=new Set(),bonus={},[a,z]=s.pair;
  if(first&&(b[a]>=40||b[z]>=40)){
    let k=b[a]>=40?z:a;
    for(let i=0;i<49;i++)if(b[k]>=40||b[i]%10===b[k]%10)hit.add(i);
    hit.add(a);hit.add(z);
  }
  for(let g of groups){
    let ids=g.ids,center=ids.find(i=>hit.has(i)),key=center??(first&&ids.includes(z)?z:first&&ids.includes(a)?a:ids[Math.floor(ids.length/2)]);
    if(center!==undefined||ids.length>3)bonus[key]=(ids.length>=5?40:center!==undefined?30:g.d===1?10:20)+b[key]%10;
    ids.forEach(i=>hit.add(i));
  }
  if(!hit.size)return false;
  let blast=false;
  for(let i of hit){
    let power=Math.floor(b[i]/10);
    if(!power)continue;
    blast=true;
    for(let j=0;j<49;j++)if(power===1&&Y(i)===Y(j)||power===2&&X(i)===X(j)||power===3&&Math.abs(X(i)-X(j))<=1&&Math.abs(Y(i)-Y(j))<=1)hit.add(j);
  }
  s.hit=[...hit];s.bonus=bonus;s.chain++;s.best=Math.max(s.best,s.chain);
  s.collected+=hit.size;s.score+=10*hit.size*s.chain;
  s.ice=s.ice.filter(k=>!hit.has(k));
  emit(blast?"blast":"clear",{pitch:1+.11*s.chain,count:hit.size});phase(s,"pop");return true;
}
function update(s,dt){
  s.t+=dt;
  if(s.phase==="ready")return;
  if(s.phase==="swap"&&s.t>=.15){
    flip(s.b,...s.pair);
    if(!resolve(s,true)){phase(s,"back");emit("reject")}else s.moves--;
  }else if(s.phase==="back"&&s.t>=.15){
    flip(s.b,...s.pair);phase(s,"ready");
  }else if(s.phase==="pop"&&s.t>=.2){
    s.drop=[];
    for(let x=0;x<7;x++){
      let dest=42+x;
      for(let i=dest;i>=0;i-=7)if(!s.hit.includes(i)||i in s.bonus){
        s.b[dest]=s.bonus[i]??s.b[i];s.drop[dest]=(dest-i)/7;dest-=7;
      }
      for(let j=dest;j>=0;j-=7){s.b[j]=roll(s);s.drop[j]=1+Y(dest)}
    }
    phase(s,"fall");
  }else if(s.phase==="fall"&&s.t>=.25&&!resolve(s,false)){
    if(s.collected>=s.target&&!s.ice.length)s.result="WIN";
    else if(!s.moves)s.result="LOSE";
    if(s.result)emit(s.result.toLowerCase());
    else if(!(s.hint=hint(s)).length){reset(s);emit("shuffle")}
    phase(s,"ready");
  }
}
