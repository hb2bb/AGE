function play(s,ms,config){
  if(!s.started) return 'press:270:480';
  if(s.result) return '';
  // build phase: construct towers whenever possible
  if(!s.waveActive && s.wave<3){
    // prioritize frost if low on firefly and no frost built
    if(s.towers.length===0 && s.firefly>=30){
      if(s.selectedSlot===-1) return 'press:80:420';
      else if(s.selectedCard==='') return 'press:380:850';
      else return 'press:270:920';
    }
    // otherwise build shooter if firefly >= 40
    if(s.firefly>=40){
      if(s.selectedSlot===-1) return 'press:160:320';
      else if(s.selectedCard==='') return 'press:150:850';
      else return 'press:270:920';
    }
    // if firefly less than 40 but >=30, build frost at next available slot
    if(s.firefly>=30){
      let emptySlot = -1;
      for(let i=0; i<s.towerSlots.length; i++){
        if(!s.towerSlots[i].built){ emptySlot = i; break; }
      }
      if(emptySlot>=0){
        let slot = s.towerSlots[emptySlot];
        if(s.selectedSlot===-1) return 'press:'+slot.x+':'+slot.y;
        else if(s.selectedCard==='') return 'press:380:850';
        else return 'press:270:920';
      }
    }
  }
  return '';
}