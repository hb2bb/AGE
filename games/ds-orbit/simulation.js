function init(c) {
  const cfg = {
    seed: c.seed !== undefined ? c.seed : 7,
    power: c.power !== undefined ? c.power : 4,
    maxSpeed: c.maxSpeed !== undefined ? c.maxSpeed : 900,
    maxDragDist: c.maxDragDist !== undefined ? c.maxDragDist : 200,
    shipRadius: c.shipRadius !== undefined ? c.shipRadius : 12,
    goalRadius: c.goalRadius !== undefined ? c.goalRadius : 40,
    goalPull: c.goalPull !== undefined ? c.goalPull : 400,
    goalPullRadius: c.goalPullRadius !== undefined ? c.goalPullRadius : 220,
    maxLevel: c.maxLevel !== undefined ? c.maxLevel : 2,
    maxRetries: c.maxRetries !== undefined ? c.maxRetries : 3,
    planetGravity: c.planetGravity !== undefined ? c.planetGravity : 15000000,
    starGravity: c.starGravity !== undefined ? c.starGravity : 12000000,
    planetRadius: c.planetRadius !== undefined ? c.planetRadius : 70,
    starRadius: c.starRadius !== undefined ? c.starRadius : 55
  };
  const s = {
    cfg: cfg,
    started: false,
    result: '',
    time: 0,
    level: 1,
    retries: cfg.maxRetries,
    shots: 0,
    hits: 0,
    phase: 'aim',
    startX: 200,
    startY: 820,
    ship: {x:0, y:0, vx:0, vy:0, radius:cfg.shipRadius},
    bodies: [],
    goal: {x:0, y:0, radius:cfg.goalRadius},
    drag: null,
    prediction: []
  };
  loadLevel(s, 1);
  return s;
}

function loadLevel(s, level) {
  s.level = level;
  s.startX = 200;
  s.startY = 820;
  s.ship.x = s.startX;
  s.ship.y = s.startY;
  s.ship.vx = 0;
  s.ship.vy = 0;
  s.phase = 'aim';
  s.drag = null;
  s.prediction = [];
  s.retries = s.cfg.maxRetries;
  if (level === 1) {
    s.bodies = [
      {id:'planet1', type:'planet', x:320, y:480, radius:s.cfg.planetRadius, mass:s.cfg.planetGravity}
    ];
    s.goal.x = 420;
    s.goal.y = 160;
    s.goal.radius = s.cfg.goalRadius;
  } else {
    s.bodies = [
      {id:'planet2a', type:'planet', x:280, y:500, radius:s.cfg.planetRadius * 0.85, mass:s.cfg.planetGravity * 0.8},
      {id:'planet2b', type:'planet', x:430, y:580, radius:s.cfg.planetRadius * 0.7, mass:s.cfg.planetGravity * 0.6},
      {id:'star2', type:'star', x:380, y:220, radius:s.cfg.starRadius, mass:s.cfg.starGravity}
    ];
    s.goal.x = 220;
    s.goal.y = 120;
    s.goal.radius = s.cfg.goalRadius;
  }
}

function gravityAt(s, x, y) {
  let ax = 0;
  let ay = 0;
  for (let i=0; i<s.bodies.length; i++) {
    const b = s.bodies[i];
    const dx = b.x - x;
    const dy = b.y - y;
    const dist2 = dx*dx + dy*dy;
    const minDist = b.radius + s.cfg.shipRadius + 5;
    const d2 = Math.max(dist2, minDist*minDist);
    const acc = b.mass / d2;
    const dist = Math.sqrt(dist2) || 1;
    ax += (dx/dist) * acc;
    ay += (dy/dist) * acc;
  }
  const gx = s.goal.x - x;
  const gy = s.goal.y - y;
  const gdist = Math.sqrt(gx*gx + gy*gy) || 1;
  if (gdist < s.cfg.goalPullRadius) {
    const pull = s.cfg.goalPull * (1 - gdist/s.cfg.goalPullRadius);
    ax += (gx/gdist) * pull;
    ay += (gy/gdist) * pull;
  }
  return {ax:ax, ay:ay};
}

function predict(s) {
  const pts = [];
  const drag = s.drag;
  if (!drag || !drag.active) return pts;
  const pullx = s.ship.x - drag.dx;
  const pully = s.ship.y - drag.dy;
  let vx = pullx * s.cfg.power;
  let vy = pully * s.cfg.power;
  const sp = Math.sqrt(vx*vx + vy*vy);
  if (sp > s.cfg.maxSpeed) {
    const sc = s.cfg.maxSpeed / sp;
    vx *= sc;
    vy *= sc;
  }
  let x = s.ship.x;
  let y = s.ship.y;
  const dt = 1/60;
  const steps = 150;
  for (let i=0; i<steps; i++) {
    const a = gravityAt(s, x, y);
    vx += a.ax * dt;
    vy += a.ay * dt;
    x += vx * dt;
    y += vy * dt;
    if (i % 2 === 0) pts.push({x:x, y:y});
    if (x < -60 || x > W+60 || y < -60 || y > H+60) break;
  }
  return pts;
}

function input(s, e) {
  if (s.result) return;
  if (e.type === 'press' && e.x !== undefined && e.y !== undefined) {
    s.started = true;
    if (s.phase === 'aim') {
      const dx = e.x - s.ship.x;
      const dy = e.y - s.ship.y;
      if (Math.sqrt(dx*dx + dy*dy) < 80) {
        const bounded = clampDrag(s, e.x, e.y);
        s.drag = {active:true, sx:s.ship.x, sy:s.ship.y, dx:bounded.x, dy:bounded.y, startTime:s.time};
        s.prediction = predict(s);
      }
    }
  }
  if (e.type === 'drag' && s.drag && s.drag.active) {
    const bounded = clampDrag(s, e.x, e.y);
    s.drag.dx = bounded.x;
    s.drag.dy = bounded.y;
    s.prediction = predict(s);
  }
  if (e.type === 'release' && s.drag && s.drag.active) {
    if (e.x !== undefined && e.y !== undefined) {
      const bounded = clampDrag(s, e.x, e.y);
      s.drag.dx = bounded.x;
      s.drag.dy = bounded.y;
    }
    const pullx = s.ship.x - s.drag.dx;
    const pully = s.ship.y - s.drag.dy;
    let vx = pullx * s.cfg.power;
    let vy = pully * s.cfg.power;
    const sp = Math.sqrt(vx*vx + vy*vy);
    if (sp > s.cfg.maxSpeed) {
      const sc = s.cfg.maxSpeed / sp;
      vx *= sc;
      vy *= sc;
    }
    s.ship.vx = vx;
    s.ship.vy = vy;
    s.phase = 'fly';
    s.shots++;
    s.drag = null;
    s.prediction = [];
    emit('launch', {pitch:1});
  }
}

function clampDrag(s, x, y) {
  const dx = x - s.ship.x;
  const dy = y - s.ship.y;
  const dist = Math.sqrt(dx*dx + dy*dy);
  const maxDrag = s.cfg.maxDragDist;
  if (dist > maxDrag) {
    const scale = maxDrag / dist;
    return {x: s.ship.x + dx * scale, y: s.ship.y + dy * scale};
  }
  return {x: x, y: y};
}

function update(s, dt) {
  if (s.result) return;
  if (!s.started) return;
  s.time += dt * 1000;
  if (s.phase === 'aim' && s.drag && s.drag.active) {
    s.prediction = predict(s);
  }
  if (s.phase !== 'fly') return;
  const sub = 4;
  const h = dt / sub;
  for (let i=0; i<sub; i++) {
    const acc = gravityAt(s, s.ship.x, s.ship.y);
    s.ship.vx += acc.ax * h;
    s.ship.vy += acc.ay * h;
    s.ship.x += s.ship.vx * h;
    s.ship.y += s.ship.vy * h;
    const gdx = s.ship.x - s.goal.x;
    const gdy = s.ship.y - s.goal.y;
    const gdist = Math.sqrt(gdx*gdx + gdy*gdy);
    if (gdist < s.goal.radius + s.ship.radius) {
      handleSuccess(s);
      return;
    }
    for (let j=0; j<s.bodies.length; j++) {
      const b = s.bodies[j];
      const dx = s.ship.x - b.x;
      const dy = s.ship.y - b.y;
      const d = Math.sqrt(dx*dx + dy*dy);
      if (d < b.radius + s.ship.radius) {
        handleFail(s);
        return;
      }
    }
    if (s.ship.x < -60 || s.ship.x > W+60 || s.ship.y < -60 || s.ship.y > H+60) {
      handleFail(s);
      return;
    }
  }
}

function handleSuccess(s) {
  s.hits++;
  emit('delivery', {pitch:1});
  if (s.level >= s.cfg.maxLevel) {
    s.result = 'win';
    s.phase = 'done';
    emit('win', {pitch:1});
  } else {
    s.level++;
    loadLevel(s, s.level);
  }
}

function handleFail(s) {
  s.retries--;
  emit('crash', {pitch:0.6});
  if (s.retries <= 0) {
    s.result = 'lose';
    s.phase = 'done';
    emit('lose', {pitch:0.4});
  } else {
    s.ship.x = s.startX;
    s.ship.y = s.startY;
    s.ship.vx = 0;
    s.ship.vy = 0;
    s.phase = 'aim';
    s.drag = null;
    s.prediction = [];
  }
}