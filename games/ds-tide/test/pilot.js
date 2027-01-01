function play(s, ms, config) {
  if (s.result) return '';
  if (!s.started) return 'press:260:300';
  var p = s.player;
  var hold = false;
  var ahead = null;
  for (var i = 0; i < s.gates.length; i++) {
    var g = s.gates[i];
    if (!g.passed && g.x > p.x - 20) {
      ahead = g;
      break;
    }
  }
  if (ahead) {
    var predicted = ahead.baseY + Math.sin(ahead.phase + ahead.waveSpeed * 0.35) * ahead.waveAmp;
    if (p.y > predicted + 10) hold = true;
    if (p.y < predicted - 10) hold = false;
  } else {
    if (p.y > 300) hold = true;
  }
  if (p.y > 640) hold = true;
  if (p.y < 120) hold = false;
  if (hold && !s.hold) return 'press:260:300';
  if (!hold && s.hold) return 'release:260:300';
  return '';
}