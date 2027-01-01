function draw(s, ms, config) {
  rect(0, 0, 540, 960, '#0d1b2a');
  drawBackground(s, ms);
  drawBodies(s, ms);
  drawGoal(s, ms);
  drawShip(s, ms);
  drawDragAndPrediction(s, ms);
  drawUI(s, ms);
  drawResult(s, ms);
}

function drawBackground(s, ms) {
  rect(0, 0, 540, 960, '#0d1b2a');
  rect(30, 60, 480, 220, '#162435', 140);
  rect(180, 280, 340, 280, '#131f30', 160);
  rect(70, 580, 480, 380, '#101b28', 180);
  const seed = s.cfg.seed || 7;
  for (let i = 0; i < 130; i++) {
    const sx = (i * 137 + seed * 97) % 540;
    const sy = (i * 251 + seed * 163) % 960;
    const sr = (i * 7) % 3 + 1;
    const alpha = 0.35 + ((i * 13 + ms * 0.0002 * (i % 5 + 1)) % 1) * 0.65;
    const col = alpha > 0.6 ? '#f4f4f4' : '#9bb3c9';
    circle(sx, sy, sr, col + Math.floor(alpha * 200).toString(16).padStart(2, '0'));
  }
  sprite('post_office', 270, 820, 400, 0, false, 0.95, -1);
}

function drawBodies(s, ms) {
  for (let i = 0; i < s.bodies.length; i++) {
    const b = s.bodies[i];
    if (b.type === 'planet') {
      const frame = Math.floor(ms / 200) % 2;
      sprite('planet', b.x, b.y, b.radius * 2, ms * 0.0001, false, 1, frame);
      circle(b.x, b.y, b.radius * 1.25, '#f4a26130');
      circle(b.x, b.y, b.radius * 0.8, '#2ec4b620');
      for (let k = 0; k < 6; k++) {
        const ang = ms * 0.001 + k * 1.05;
        const rx = b.x + Math.cos(ang) * b.radius * 1.5;
        const ry = b.y + Math.sin(ang) * b.radius * 1.5;
        circle(rx, ry, 2, '#f4a26140');
      }
    } else if (b.type === 'star') {
      const pulse = 1 + Math.sin(ms * 0.003) * 0.1;
      sprite('star', b.x, b.y, b.radius * 2 * pulse, ms * 0.0002, false, 1, -1);
      circle(b.x, b.y, b.radius * 1.4, '#ffb40030');
      circle(b.x, b.y, b.radius * 0.6, '#ff7b0030');
    }
  }
}

function drawGoal(s, ms) {
  const g = s.goal;
  const pulse = 1 + Math.sin(ms * 0.004) * 0.08;
  const rot = ms * 0.001;
  sprite('receiver_ring', g.x, g.y, g.radius * 2 * pulse, rot, false, 1, -1);
  if (s.phase === 'fly') {
    circle(g.x, g.y, g.radius * 0.55, '#2ec4b655');
  }
}

function drawShip(s, ms) {
  if (s.phase === 'done' && s.result) return;
  const ship = s.ship;
  const angle = Math.atan2(ship.vy, ship.vx);
  const fx = ship.x - Math.cos(angle) * ship.radius;
  const fy = ship.y - Math.sin(angle) * ship.radius;
  if (s.phase === 'fly') {
    for (let i = 0; i < 6; i++) {
      const t = ms * 0.001 + i * 0.12;
      const dx = -Math.cos(angle) * (16 + i * 2) + Math.sin(t) * 4;
      const dy = -Math.sin(angle) * (16 + i * 2) - Math.cos(t) * 4;
      const alpha = 0.35 + (i * 0.1) % 0.65;
      circle(fx + dx, fy + dy, 3 + i % 3, '#f4a261' + Math.floor(alpha * 220).toString(16).padStart(2, '0'));
    }
  }
  sprite('post_ship', ship.x, ship.y, ship.radius * 2.2, angle, false, 1, s.phase === 'fly' ? Math.floor(ms / 100) % 2 : 0);
  if (s.phase === 'aim') {
    sprite('envelope_flag', ship.x + 10, ship.y - 10, 24, angle, false, 1, -1);
  }
}

function drawDragAndPrediction(s, ms) {
  if (s.phase === 'aim' && s.drag && s.drag.active) {
    const sx = s.ship.x, sy = s.ship.y;
    const dx = s.drag.dx, dy = s.drag.dy;
    line(sx, sy, dx, dy, '#f4a261', 3);
    circle(dx, dy, 10, '#f4a26155');
    circle(dx, dy, 5, '#f4a261');
    for (let i = 1; i < s.prediction.length; i++) {
      const p0 = s.prediction[i - 1];
      const p1 = s.prediction[i];
      const alpha = Math.max(0.2, 1 - i / s.prediction.length);
      line(p0.x, p0.y, p1.x, p1.y, '#2ec4b6' + Math.floor(alpha * 255).toString(16).padStart(2, '0'), 1.5);
    }
  }
}

function drawUI(s, ms) {
  rect(20, 20, 500, 70, '#0d1b2aCC', 20);
  text('第' + s.level + '关', 60, 55, 28, '#f4f4f4');
  text('重试: ' + s.retries, 280, 55, 28, '#f4a261');
  text('投递: ' + s.hits, 440, 55, 28, '#2ec4b6');
  if (!s.started) {
    rect(60, 880, 420, 60, '#0d1b2aCC', 30);
    text('按住邮船拖拽蓄力，松手弹射', 270, 915, 22, '#f4f4f4');
  } else if (s.phase === 'aim') {
    rect(60, 880, 420, 50, '#0d1b2aCC', 25);
    text('拖拽调整角度，虚线为预测轨迹', 270, 910, 20, '#f4f4f4');
  }
}

function drawResult(s, ms) {
  if (!s.result) return;
  rect(0, 0, 540, 960, '#0d1b2aAA');
  if (s.result === 'win') {
    text('投递成功', 270, 400, 64, '#2ec4b6');
    text('太空邮局感谢您', 270, 470, 32, '#f4f4f4');
    sprite('post_office', 270, 650, 400, 0, false, 1, -1);
    rect(150, 800, 240, 80, '#2ec4b6', 40);
    text('点击重开', 270, 845, 30, '#0d1b2a');
  } else {
    text('退件', 270, 400, 64, '#f4a261');
    text('重试次数已用完', 270, 470, 32, '#f4f4f4');
    rect(150, 800, 240, 80, '#f4a261', 40);
    text('重开本关', 270, 845, 30, '#0d1b2a');
  }
  text('点击任意处重新开始', 270, 920, 24, '#f4f4f4');
}