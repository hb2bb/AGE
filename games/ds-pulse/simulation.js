function init(c) {
  var s = {
    cfg: c,
    started: false,
    result: '',
    round: 1,
    roundState: 'countdown',
    countdownTimer: 2.0,
    playerHp: 100,
    enemyHp: 100,
    reaction: 0,
    reactionMax: 100,
    combo: 0,
    beatIndex: 0,
    beatTimer: 0,
    enemyState: 'idle',
    enemyStateTimer: 0,
    enemyAttackSide: '',
    enemyWindupDuration: 0.5,
    enemyAttackDuration: 0.3,
    enemyRecoverDuration: 0.6,
    enemyFakeDuration: 0.4,
    enemyQueuedAttack: false,
    enemyQueuedSide: '',
    enemyQueuedFake: false,
    playerDodgeSide: '',
    playerDodgeTimer: 0,
    playerPunchSide: '',
    playerPunchTimer: 0,
    punchSuccess: 0,
    comboSequence: [],
    uppercutTriggered: false,
    hitFeedback: 0,
    missFeedback: 0,
    slowmoTimer: 0,
    shakeTimer: 0,
    shakeMag: 0,
    _lastPunchTime: 0,
    rngSeed: c.seed || 1,
    roundConfigs: [
      { enemyBeatInterval: 1.0, windupRatio: 0.5, fakeChance: 0.0, attackSideBias: 0.5 },
      { enemyBeatInterval: 0.9, windupRatio: 0.45, fakeChance: 0.25, attackSideBias: 0.6 },
      { enemyBeatInterval: 0.8, windupRatio: 0.4, fakeChance: 0.4, attackSideBias: 0.5 }
    ]
  };
  return s;
}

function nextRandom(s) {
  s.rngSeed = (s.rngSeed * 1664525 + 1013904223) & 0xFFFFFFFF;
  return (s.rngSeed >>> 0) / 0xFFFFFFFF;
}

function resetRound(s) {
  var rc = s.roundConfigs[s.round - 1];
  s.playerHp = 100;
  s.enemyHp = 100;
  s.reaction = 0;
  s.combo = 0;
  s.beatIndex = 0;
  s.beatTimer = rc.enemyBeatInterval;
  s.enemyState = 'idle';
  s.enemyStateTimer = 0;
  s.enemyAttackSide = '';
  s.enemyQueuedAttack = false;
  s.enemyQueuedSide = '';
  s.enemyQueuedFake = false;
  s.playerDodgeSide = '';
  s.playerDodgeTimer = 0;
  s.playerPunchSide = '';
  s.playerPunchTimer = 0;
  s.comboSequence = [];
  s.uppercutTriggered = false;
  s.hitFeedback = 0;
  s.missFeedback = 0;
  s.slowmoTimer = 0;
  s.shakeTimer = 0;
  s.shakeMag = 0;
  s._lastPunchTime = 0;
}

function startFight(s) {
  s.started = true;
  s.roundState = 'fight';
  resetRound(s);
  emit('beat', { pitch: 1.0 });
}

function startCountdown(s) {
  s.roundState = 'countdown';
  s.countdownTimer = 2.0;
  s.started = true;
}

function input(s, e) {
  if (s.result) return;

  if (!s.started) {
    if (e.type === 'down' && (e.key === 'j' || e.key === 'k' || e.key === 'left' || e.key === 'right')) {
      startFight(s);
      if (e.key === 'left') handleDodge(s, 'left');
      else if (e.key === 'right') handleDodge(s, 'right');
      else if (e.key === 'j') handlePunch(s, 'left');
      else if (e.key === 'k') handlePunch(s, 'right');
      return;
    }
    if (e.type === 'press' || e.type === 'drag') {
      var side = (e.x < 270) ? 'left' : 'right';
      startFight(s);
      if (s.enemyState === 'windup' || s.enemyState === 'attack') {
        handleDodge(s, side);
      } else {
        handlePunch(s, side);
      }
      return;
    }
    return;
  }

  if (s.roundState === 'countdown') return;
  if (s.roundState === 'ko' || s.roundState === 'won' || s.roundState === 'lost') return;

  if (e.type === 'down') {
    if (e.key === 'left' || e.key === 'a') handleDodge(s, 'left');
    else if (e.key === 'right' || e.key === 'd') handleDodge(s, 'right');
    else if (e.key === 'j') handlePunch(s, 'left');
    else if (e.key === 'k') handlePunch(s, 'right');
  } else if (e.type === 'press') {
    var side = (e.x < 270) ? 'left' : 'right';
    if ((s.enemyState === 'windup' || s.enemyState === 'attack') && side === s.enemyAttackSide) {
      handleDodge(s, side);
    } else {
      handlePunch(s, side);
    }
  } else if (e.type === 'drag') {
    var side = (e.x < 270) ? 'left' : 'right';
    handleDodge(s, side);
  }
}

function getDangerSide(s) {
  return s.enemyAttackSide || s.enemyQueuedSide || '';
}

function handleDodge(s, side) {
  if (s.playerDodgeTimer > 0) return;
  s.playerDodgeSide = side;
  s.playerDodgeTimer = 0.25;
  emit('dodge', { pitch: 0.8 });
  if ((s.enemyState === 'attack' || s.enemyState === 'windup') && s.enemyAttackSide === side) {
    s.reaction = Math.min(s.reactionMax, s.reaction + 15);
    s.combo += 1;
    emit('success_dodge', { pitch: 1.2 });
    if (s.enemyState === 'attack') {
      s.enemyState = 'recover';
      s.enemyStateTimer = 0.3;
    }
  }
}

function handlePunch(s, side) {
  if (s.playerPunchTimer > 0) return;
  s.playerPunchSide = side;
  s.playerPunchTimer = 0.2;
  s.punchSuccess += 1;
  emit('punch', { pitch: 1.0 });

  var inOpening = (s.enemyState === 'recover' || s.enemyState === 'windup');
  if (inOpening) {
    var hit = false;
    var isUppercut = false;

    if (side === 'left') {
      s.comboSequence.push('left');
      if (s.comboSequence.length >= 3) {
        var lastThree = s.comboSequence.slice(-3);
        if (lastThree[0] === 'left' && lastThree[1] === 'right' && lastThree[2] === 'left') {
          isUppercut = true;
          s.uppercutTriggered = true;
          s.comboSequence = [];
          hit = true;
          s.enemyHp -= 35;
          s.reaction = Math.min(s.reactionMax, s.reaction + 40);
          s.combo += 3;
          emit('uppercut_hit', { pitch: 1.5 });
        }
      }
    } else if (side === 'right') {
      s.comboSequence.push('right');
    }

    if (!isUppercut && s.enemyState === 'recover') {
      hit = true;
      s.enemyHp -= 15;
      s.reaction = Math.min(s.reactionMax, s.reaction + 20);
      s.combo += 1;
      emit('hit', { pitch: 1.0 });
    } else if (!isUppercut && s.enemyState === 'windup') {
      hit = true;
      s.enemyHp -= 8;
      s.reaction = Math.min(s.reactionMax, s.reaction + 10);
      s.combo += 1;
      emit('hit_weak', { pitch: 0.9 });
    }

    if (hit) {
      s.hitFeedback = 0.3;
      s.slowmoTimer = 0.15;
      s.shakeTimer = 0.2;
      s.shakeMag = 5;
      s.enemyState = 'recover';
      s.enemyStateTimer = 0.4;
      s.enemyQueuedAttack = false;
      s.enemyQueuedFake = false;
      if (s.enemyHp <= 0) {
        s.enemyHp = 0;
        s.roundState = 'ko';
      }
    } else {
      s.missFeedback = 0.3;
      s.combo = 0;
      s.comboSequence = [];
      emit('miss', { pitch: 0.6 });
    }
  } else {
    s.missFeedback = 0.3;
    s.combo = 0;
    s.comboSequence = [];
    emit('miss', { pitch: 0.6 });
  }

  s._lastPunchTime = 0;
}

function update(s, dt) {
  if (!s.started) return;
  if (s.result === 'win_game' || s.result === 'lose_game') return;

  if (s.roundState === 'countdown') {
    s.countdownTimer -= dt;
    if (s.countdownTimer <= 0) {
      s.roundState = 'fight';
      resetRound(s);
      emit('beat', { pitch: 1.0 });
    }
    return;
  }

  if (s.roundState === 'ko') {
    if (s.enemyHp <= 0 && s.round < 3) {
      s.round += 1;
      s.roundState = 'countdown';
      s.countdownTimer = 1.5;
      resetRound(s);
      emit('round_end', { pitch: 0.7 });
    } else if (s.enemyHp <= 0 && s.round === 3) {
      s.result = 'win_game';
      s.roundState = 'won';
      emit('victory', { pitch: 2.0 });
    }
    return;
  }

  var rc = s.roundConfigs[s.round - 1];
  s.beatTimer -= dt;
  if (s.beatTimer <= 0) {
    s.beatTimer += rc.enemyBeatInterval;
    s.beatIndex += 1;
    emit('beat', { pitch: 1.0 });
    decideEnemyAction(s, rc);
  }

  if (s.enemyStateTimer > 0) {
    s.enemyStateTimer -= dt;
    if (s.enemyStateTimer <= 0) {
      if (s.enemyState === 'windup') {
        if (s.enemyQueuedFake) {
          s.enemyState = 'fake';
          s.enemyStateTimer = s.enemyFakeDuration;
          s.enemyQueuedFake = false;
          emit('fake', { pitch: 0.4 });
        } else {
          s.enemyState = 'attack';
          s.enemyStateTimer = s.enemyAttackDuration;
          emit('attack', { pitch: 0.5 });
        }
      } else if (s.enemyState === 'attack') {
        s.enemyState = 'recover';
        s.enemyStateTimer = s.enemyRecoverDuration;
      } else if (s.enemyState === 'recover') {
        s.enemyState = 'idle';
        s.enemyStateTimer = 0;
      } else if (s.enemyState === 'fake') {
        s.enemyState = 'idle';
        s.enemyStateTimer = 0;
      }
    }
  }

  if (s.enemyState === 'attack' && s.enemyStateTimer > 0) {
    var attackSide = s.enemyAttackSide;
    if (s.playerDodgeTimer > 0 && s.playerDodgeSide === attackSide) {
      // dodged
    } else {
      s.playerHp -= 20;
      s.combo = 0;
      s.reaction = Math.max(0, s.reaction - 10);
      s.hitFeedback = 0;
      s.missFeedback = 0.5;
      s.shakeTimer = 0.3;
      s.shakeMag = 10;
      emit('player_hit', { pitch: 0.3 });
      s.enemyState = 'recover';
      s.enemyStateTimer = s.enemyRecoverDuration;
      if (s.playerHp <= 0) {
        s.playerHp = 0;
        s.roundState = 'lost';
        if (s.round === 1 || s.round === 2) {
          s.roundState = 'countdown';
          s.countdownTimer = 1.5;
          resetRound(s);
          emit('round_restart', { pitch: 0.6 });
        } else {
          s.result = 'lose_game';
          s.roundState = 'lost';
          emit('defeat', { pitch: 0.5 });
        }
      }
    }
  }

  if (s.playerDodgeTimer > 0) {
    s.playerDodgeTimer -= dt;
    if (s.playerDodgeTimer <= 0) s.playerDodgeSide = '';
  }

  if (s.playerPunchTimer > 0) {
    s.playerPunchTimer -= dt;
    if (s.playerPunchTimer <= 0) s.playerPunchSide = '';
    if (s._lastPunchTime !== undefined) {
      s._lastPunchTime += dt;
      if (s._lastPunchTime > 2.0) {
        s.comboSequence = [];
        s._lastPunchTime = 0;
      }
    }
  }

  if (s.hitFeedback > 0) s.hitFeedback -= dt;
  if (s.missFeedback > 0) s.missFeedback -= dt;
  if (s.slowmoTimer > 0) s.slowmoTimer -= dt;
  if (s.shakeTimer > 0) s.shakeTimer -= dt;
}

function decideEnemyAction(s, rc) {
  if (s.enemyState !== 'idle') return;

  var rand = nextRandom(s);
  if (rand < rc.fakeChance) {
    s.enemyState = 'windup';
    s.enemyStateTimer = rc.windupRatio * rc.enemyBeatInterval;
    s.enemyQueuedFake = true;
    s.enemyQueuedAttack = false;
    s.enemyAttackSide = '';
    s.enemyQueuedSide = '';
    emit('windup', { pitch: 0.8 });
  } else {
    var sideRand = nextRandom(s);
    var side = (sideRand < rc.attackSideBias) ? 'right' : 'left';
    s.enemyState = 'windup';
    s.enemyStateTimer = rc.windupRatio * rc.enemyBeatInterval;
    s.enemyQueuedFake = false;
    s.enemyQueuedAttack = true;
    s.enemyQueuedSide = side;
    s.enemyAttackSide = side;
    emit('windup', { pitch: 0.8 });
  }
}