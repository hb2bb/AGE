var SCREEN_W = 540;
var SCREEN_H = 960;
var PLAYER_X = 150;
var PLAYER_R = 17;
var SEA_Y = 780;
var GRAVITY = 620;
var THRUST = 900;
var MAX_UP = 190;
var MAX_DOWN = 270;
function circleRect(cx, cy, r, rx, ry, rw, rh) {
  var nx = clamp(cx, rx, rx + rw);
  var ny = clamp(cy, ry, ry + rh);
  var dx = cx - nx;
  var dy = cy - ny;
  return dx * dx + dy * dy <= r * r;
}
function makeGate(x, y, gap, wv, amp, ph) {
  return { x: x, y: y, baseY: y, gap: gap, waveSpeed: wv, waveAmp: amp, phase: ph, passed: false };
}
function makeStar(x, y, r, ph) {
  return { x: x, y: y, r: r, phase: ph, collected: false };
}
function hitPlayer(s) {
  if (s.player.inv > 0 || s.result) return;
  s.lives -= 1;
  s.player.inv = 1.4;
  s.flash = 0.25;
  s.shake = 0.2;
  emit('hit', { pitch: 0.4 });
  if (s.lives <= 0) {
    s.result = 'lose';
    emit('lose', { pitch: 0.1 });
  }
}
function init(c) {
  var s = {
    cfg: c,
    started: false,
    time: 0,
    result: '',
    hold: false,
    score: 0,
    lives: 3,
    gateCount: 0,
    totalGates: 8,
    scrollSpeed: 130,
    shake: 0,
    flash: 0,
    player: { x: PLAYER_X, y: 360, vy: 0, r: PLAYER_R, inv: 0, tilt: 0, wingT: 0 },
    gates: [],
    stars: []
  };
  var st = makeStar(290, 300, 12, 0);
  st.id = 's0';
  s.stars.push(st);
  var g0 = makeGate(620, 330, 185, 0.9, 20, 0.5);
  g0.id = 'g0';
  s.gates.push(g0);
  var i;
  for (i = 1; i < 8; i++) {
    var x = 620 + i * 390 + (i % 2) * 20;
    var baseY = 260 + random() * 300;
    var gap = Math.max(115, 175 - i * 8);
    var amp = Math.min(48, 14 + i * 5);
    var wv = 0.75 + i * 0.05;
    var g = makeGate(x, baseY, gap, wv, amp, random() * 6.283);
    g.id = 'g' + i;
    s.gates.push(g);
    var starY = clamp(baseY - gap * 0.5 - 60 + random() * 120, 120, 640);
    var s1 = makeStar(x - 70, starY, 8 + random() * 8, random() * 6.283);
    s1.id = 's' + i + '_a';
    s.stars.push(s1);
    if (i % 2 === 0) {
      var sy = clamp(baseY + gap * 0.5 + 40 + random() * 70, 150, 680);
      var s2 = makeStar(x + 60, sy, 8 + random() * 8, random() * 6.283);
      s2.id = 's' + i + '_b';
      s.stars.push(s2);
    }
  }
  return s;
}
function input(s, e) {
  if (s.result) return;
  if (e.type === 'down' || e.type === 'press') {
    s.hold = true;
    if (!s.started) {
      s.started = true;
      s.time = 0;
      emit('flap', { pitch: 0.3 });
    }
  } else if (e.type === 'up' || e.type === 'release') {
    s.hold = false;
  }
}
function update(s, dt) {
  if (s.result) return;
  if (!s.started) {
    s.time += dt;
    return;
  }
  s.time += dt;
  if (s.player.inv > 0) s.player.inv = Math.max(0, s.player.inv - dt);
  if (s.flash > 0) s.flash = Math.max(0, s.flash - dt);
  if (s.shake > 0) s.shake = Math.max(0, s.shake - dt);
  s.scrollSpeed = Math.min(175, 130 + s.time * 1.1);
  var p = s.player;
  var a = GRAVITY;
  if (s.hold) a -= THRUST;
  p.vy += a * dt;
  if (p.vy < -MAX_UP) p.vy = -MAX_UP;
  if (p.vy > MAX_DOWN) p.vy = MAX_DOWN;
  p.y += p.vy * dt;
  var minY = 70;
  var maxY = SEA_Y - p.r - 4;
  if (p.y < minY) {
    p.y = minY;
    if (p.vy < 0) p.vy = 0;
  }
  if (p.y > maxY) {
    p.y = maxY;
    if (p.inv <= 0) {
      hitPlayer(s);
      if (s.result) return;
    } else {
      p.vy = 0;
    }
  }
  p.tilt = clamp(p.vy / MAX_DOWN, -1, 1) * 0.8;
  p.wingT += dt * (s.hold ? 16 : 7);
  var scroll = s.scrollSpeed * dt;
  var i, g, gw, topY, bottomY;
  for (i = 0; i < s.gates.length; i++) {
    g = s.gates[i];
    if (g.x > -200) g.x -= scroll;
    g.phase += g.waveSpeed * dt;
    g.y = clamp(g.baseY + Math.sin(g.phase) * g.waveAmp, g.gap * 0.5 + 90, SEA_Y - 40 - g.gap * 0.5);
    if (!g.passed && g.x + 32 < p.x - p.r) {
      g.passed = true;
      s.gateCount += 1;
      s.shake = 0.15;
      emit('gate', { pitch: 0.1 });
      if (s.gateCount >= s.totalGates) {
        s.result = 'win';
        emit('win', { pitch: 0.15 });
        return;
      }
    }
    if (!g.passed && p.inv <= 0) {
      gw = 62;
      topY = g.y - g.gap * 0.5;
      bottomY = g.y + g.gap * 0.5;
      if (circleRect(p.x, p.y, p.r, g.x - gw * 0.5, -200, gw, topY + 200) ||
          circleRect(p.x, p.y, p.r, g.x - gw * 0.5, bottomY, gw, 1200 - bottomY)) {
        hitPlayer(s);
        if (s.result) return;
      }
    }
  }
  var st2, stY, dx, dy, rr;
  for (i = 0; i < s.stars.length; i++) {
    st2 = s.stars[i];
    if (st2.x > -200) st2.x -= scroll;
    st2.phase += 2.2 * dt;
    if (!st2.collected) {
      stY = st2.y + Math.sin(st2.phase) * 6;
      dx = st2.x - p.x;
      dy = stY - p.y;
      rr = p.r + st2.r;
      if (dx * dx + dy * dy <= rr * rr) {
        st2.collected = true;
        s.score += 10;
        s.flash = 0.15;
        emit('star', { pitch: 0.1 });
      }
    }
  }
}