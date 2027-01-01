function init(c){return {cfg:c,started:false,time:0,result:'',wave:0,waveActive:false,waveTimer:0,spawnTimer:0,enemies:[],towers:[],towerSlots:[{x:80,y:420,built:false},{x:160,y:320,built:false},{x:300,y:480,built:false},{x:420,y:380,built:false},{x:450,y:550,built:false}],projectiles:[],effects:[],firefly:90,coreHp:10,maxCoreHp:10,spawnQueue:[],nextTowerId:1,nextEnemyId:1,waveBreakTimer:0,waveAnnounced:false,selectedSlot:-1,selectedCard:'',msg:'点击塔位开始布阵',msgTimer:0,lastFireTime:0}}
function update(s,dt){
  if(!s.started||s.result)return;
  s.time+=dt;
  if(s.msgTimer>0){s.msgTimer-=dt; if(s.msgTimer<=0)s.msg='';}
  handleWaves(s,dt);
  updateEnemies(s,dt);
  updateTowers(s,dt);
  updateProjectiles(s,dt);
  updateEffects(s,dt);
  if(s.coreHp<=0){s.result='defeat'; s.msg='树心已枯萎，点击重开'; return;}
  if(s.wave>=3&&!s.waveActive&&s.enemies.length===0){s.result='victory'; s.msg='你守住了树心！点击重开';}
}
function input(s,e){
  if(s.result){
    if(e.type==='press'||e.type==='down:space'){
      s.started=false; s.result=''; s.time=0; s.enemies=[]; s.towers=[]; s.projectiles=[]; s.effects=[]; s.spawnQueue=[]; s.wave=0; s.waveActive=false; s.waveTimer=0; s.spawnTimer=0; s.firefly=90; s.coreHp=10; s.maxCoreHp=10; s.selectedSlot=-1; s.selectedCard=''; s.msg='点击塔位开始布阵'; s.msgTimer=0; s.waveBreakTimer=0; s.waveAnnounced=false; s.lastFireTime=0; s.nextTowerId=1; s.nextEnemyId=1; for(let sl of s.towerSlots){sl.built=false;}
    }
    return;
  }
  if(e.type==='press'||e.type==='down:space'){
    if(!s.started){
      s.started=true;
      s.msg='选择塔位';
      s.msgTimer=1.5;
      return;
    }
    let x=e.x,y=e.y;
    if(x===undefined||y===undefined)return;
    for(let i=0;i<s.towerSlots.length;i++){
      let sl=s.towerSlots[i];
      if(Math.hypot(x-sl.x,y-sl.y)<30){
        if(!sl.built){
          s.selectedSlot=i;
          s.selectedCard='';
          s.msg='选择植物卡';
          s.msgTimer=2;
        } else {
          s.msg='此塔位已占用';
          s.msgTimer=1.5;
        }
        return;
      }
    }
    if(y>800&&y<900){
      if(x>=60&&x<=240){
        if(s.selectedSlot>=0){
          s.selectedCard='shooter';
          s.msg='点击确认布置';
          s.msgTimer=1.5;
          return;
        }
      }
      if(x>=300&&x<=480){
        if(s.selectedSlot>=0){
          s.selectedCard='frost';
          s.msg='点击确认布置';
          s.msgTimer=1.5;
          return;
        }
      }
    }
    if(y>900&&y<950&&x>=200&&x<=340){
      if(s.selectedSlot>=0&&s.selectedCard){
        let cost=s.selectedCard==='shooter'?40:30;
        if(s.firefly>=cost){
          let sl=s.towerSlots[s.selectedSlot];
          sl.built=true;
          sl.type=s.selectedCard;
          s.firefly-=cost;
          s.towers.push({id:s.nextTowerId++, type:s.selectedCard, x:sl.x, y:sl.y, cooldown:0, radius:s.selectedCard==='shooter'?90:70, triggered:false});
          s.msg=s.selectedCard==='shooter'?'萤火射手已布置':'冰霜爆破菇已布置';
        } else {
          s.msg='萤光不足';
        }
        s.msgTimer=1.5;
        s.selectedSlot=-1;
        s.selectedCard='';
      }
      return;
    }
    if(s.selectedSlot>=0){
      s.selectedSlot=-1;
      s.selectedCard='';
      s.msg='点击塔位开始布阵';
      s.msgTimer=0;
    }
  }
}
function handleWaves(s,dt){
  if(s.result)return;
  if(!s.waveActive&&s.wave<3){
    if(!s.waveAnnounced){
      s.waveAnnounced=true;
      s.waveBreakTimer=3.0;
      s.msg='第'+(s.wave+1)+'波虫群即将来袭';
      s.msgTimer=3;
    }
    if(s.waveBreakTimer>0){
      s.waveBreakTimer-=dt;
      if(s.waveBreakTimer<=0){
        s.waveActive=true;
        s.spawnTimer=0;
        s.spawnQueue=[];
        if(s.wave===0){
          for(let i=0;i<8;i++){ s.spawnQueue.push({type:'fly', path:0, delay:i*0.6}); }
        } else if(s.wave===1){
          for(let i=0;i<10;i++){ s.spawnQueue.push({type:'beetle', path:1, delay:i*0.7}); }
          for(let i=0;i<3;i++){ s.spawnQueue.push({type:'fly', path:2, delay:5+i*0.8}); }
        } else {
          for(let i=0;i<8;i++){ s.spawnQueue.push({type:'beetle', path:0, delay:i*0.5}); }
          for(let i=0;i<5;i++){ s.spawnQueue.push({type:'brute', path:1, delay:6+i*1.2}); }
          for(let i=0;i<4;i++){ s.spawnQueue.push({type:'fly', path:2, delay:4+i*0.6}); }
        }
        s.waveAnnounced=false;
      }
    }
  }
  if(s.waveActive&&s.spawnQueue.length>0){
    s.spawnTimer-=dt;
    while(s.spawnTimer<=0&&s.spawnQueue.length>0){
      let item=s.spawnQueue.shift();
      spawnEnemy(s,item);
      if(s.spawnQueue.length>0){
        s.spawnTimer=s.spawnQueue[0].delay;
      } else s.spawnTimer=999;
    }
  }
  if(s.waveActive&&s.spawnQueue.length===0&&s.enemies.length===0){
    s.waveActive=false;
    s.wave++;
    s.waveBreakTimer=1.5;
    s.msg='第'+(s.wave+1)+'波来袭！';
    s.msgTimer=2;
  }
}
function spawnEnemy(s,item){
  let path=item.path;
  let startX=-20;
  let startY=0;
  if(path===0) startY=420;
  else if(path===1) startY=640;
  else startY=230;
  let hp=0,speed=0,reward=0,dmg=0,type=item.type;
  if(type==='fly'){ hp=30; speed=55; reward=8; dmg=1; }
  else if(type==='beetle'){ hp=60; speed=35; reward=14; dmg=2; }
  else { hp=120; speed=25; reward=25; dmg=3; }
  s.enemies.push({id:s.nextEnemyId++, type:type, path:path, x:startX, y:startY, hp:hp, maxHp:hp, speed:speed, reward:reward, dmg:dmg, slowTimer:0, slowFactor:1, targetIndex:0, frozen:false});
}
function updateEnemies(s,dt){
  for(let i=s.enemies.length-1;i>=0;i--){
    let e=s.enemies[i];
    if(e.slowTimer>0){
      e.slowTimer-=dt;
      if(e.slowTimer<=0)e.slowFactor=1;
    }
    let sp=e.speed*e.slowFactor;
    let waypoints=getWaypoints(e.path);
    let target=waypoints[e.targetIndex];
    if(!target){
      s.coreHp-=e.dmg;
      s.enemies.splice(i,1);
      continue;
    }
    let dx=target.x-e.x;
    let dy=target.y-e.y;
    let dist=Math.hypot(dx,dy);
    if(dist<5){
      e.targetIndex++;
      if(e.targetIndex>=waypoints.length){
        s.coreHp-=e.dmg;
        s.enemies.splice(i,1);
        continue;
      }
      target=waypoints[e.targetIndex];
      dx=target.x-e.x;
      dy=target.y-e.y;
      dist=Math.hypot(dx,dy);
    }
    if(dist>0){
      e.x+=dx/dist*sp*dt;
      e.y+=dy/dist*sp*dt;
    }
  }
}
function updateTowers(s,dt){
  for(let tw of s.towers){
    if(tw.type==='shooter'){
      tw.cooldown-=dt;
      if(tw.cooldown<=0){
        let target=null;
        let minDist=200;
        for(let e of s.enemies){
          let d=Math.hypot(e.x-tw.x,e.y-tw.y);
          if(d<minDist){
            minDist=d;
            target=e;
          }
        }
        if(target){
          s.projectiles.push({x:tw.x,y:tw.y,targetId:target.id,speed:280,damage:15});
          tw.cooldown=0.9;
          emit('shoot',{pitch:1});
        }
      }
    } else if(tw.type==='frost'){
      if(!tw.triggered){
        let trigger=false;
        for(let e of s.enemies){
          if(Math.hypot(e.x-tw.x,e.y-tw.y)<tw.radius){
            trigger=true;
            break;
          }
        }
        if(trigger){
          tw.triggered=true;
          triggerFrost(s,tw);
        }
      }
    }
  }
}
function triggerFrost(s,tw){
  s.effects.push({type:'frost',x:tw.x,y:tw.y,radius:tw.radius,timer:0.5});
  emit('frost',{pitch:1});
  for(let e of s.enemies){
    let d=Math.hypot(e.x-tw.x,e.y-tw.y);
    if(d<tw.radius){
      e.hp-=40;
      e.slowTimer=2.5;
      e.slowFactor=0.5;
    }
  }
  tw.remove=false;
}
function updateProjectiles(s,dt){
  for(let i=s.projectiles.length-1;i>=0;i--){
    let p=s.projectiles[i];
    let target=null;
    for(let e of s.enemies){
      if(e.id===p.targetId){
        target=e;
        break;
      }
    }
    if(!target){
      s.projectiles.splice(i,1);
      continue;
    }
    let dx=target.x-p.x;
    let dy=target.y-p.y;
    let dist=Math.hypot(dx,dy);
    if(dist<8){
      target.hp-=p.damage;
      s.effects.push({type:'hit',x:target.x,y:target.y,timer:0.1});
      s.projectiles.splice(i,1);
      if(target.hp<=0){
        s.firefly+=target.reward;
        s.msg='获得萤光+'+target.reward;
        s.msgTimer=0.8;
        for(let j=s.enemies.length-1;j>=0;j--){
          if(s.enemies[j].id===target.id){
            s.enemies.splice(j,1);
            break;
          }
        }
      }
      continue;
    }
    let move=p.speed*dt;
    p.x+=dx/dist*move;
    p.y+=dy/dist*move;
  }
}
function updateEffects(s,dt){
  for(let i=s.effects.length-1;i>=0;i--){
    s.effects[i].timer-=dt;
    if(s.effects[i].timer<=0)s.effects.splice(i,1);
  }
}
function getWaypoints(path){
  if(path===0) return [{x:100,y:420},{x:250,y:380},{x:340,y:450},{x:470,y:420},{x:560,y:420}];
  if(path===1) return [{x:120,y:640},{x:250,y:600},{x:360,y:660},{x:480,y:640},{x:560,y:640}];
  return [{x:80,y:230},{x:200,y:220},{x:300,y:260},{x:420,y:230},{x:560,y:230}];
}