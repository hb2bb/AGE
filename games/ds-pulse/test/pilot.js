function play(s, ms, config) {
  if (!s || !s.started) {
    return 'press:350:400';
  }
  if (s.result) return '';
  if (s.roundState === 'countdown') return '';
  if (s.roundState === 'ko' || s.roundState === 'won' || s.roundState === 'lost') return '';

  if (s.enemyState === 'windup' || s.enemyState === 'attack') {
    var attackSide = s.enemyAttackSide || s.enemyQueuedSide || '';
    if (attackSide) {
      var dodgeX = (attackSide === 'left') ? 150 : 390;
      return 'press:' + dodgeX + ':400';
    } else {
      return 'press:150:400';
    }
  } else if (s.enemyState === 'recover') {
    if (s.comboSequence.length === 1 && s.comboSequence[0] === 'left') {
      return 'press:350:400';
    } else if (s.comboSequence.length === 2 && s.comboSequence[0] === 'left' && s.comboSequence[1] === 'right') {
      return 'press:150:400';
    } else {
      return 'press:150:400';
    }
  } else {
    return 'press:150:400';
  }
}