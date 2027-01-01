function draw(s, ms, config) {
  rect(0, 0, 540, 960, "#0E1E2F");
  // 顶部氛围光
  for (let i = 0; i < 10; i++) {
    rect(0, i * 20, 540, 20, "#102636" + (20 + i * 4).toString(16).padStart(2, '0'));
  }

  // 背景齿轮
  drawGear(70, 110, 42, 0.5, "#1A3040", 0.30);
  drawGear(470, 120, 30, 1.3, "#1A3040", 0.25);
  drawGear(85, 860, 24, 2.2, "#1A3040", 0.30);
  drawGear(465, 840, 38, 0.9, "#1A3040", 0.25);
  drawGear(270, 950, 50, 1.8, "#1A3040", 0.15);

  text("棱镜工坊", 270, 125, 42, "#C9A44C");
  text("点击镜子旋转，把激光导入水晶", 270, 175, 17, "#7ED0E6");

  let levelNames = ["第一关 · 单镜导光", "第二关 · 阻挡与多镜", "第三关 · 三镜折返"];
  text(levelNames[s.level] || "", 270, 208, 16, "#FFFFFF");

  drawBoard(s);

  if (s.beam && s.beam.length > 0) {
    drawBeam(s, ms);
  }

  if (s.started && s.loop && s.loop.length > 0) {
    let lp = cellCenter(s.loop[0].c, s.loop[0].r);
    drawLoopPulse(lp.x, lp.y, ms);
  }

  if (s.mirrors) {
    for (let m of s.mirrors) {
      drawMirror(s, m);
    }
  }

  if (s.rocks) {
    for (let r of s.rocks) {
      drawRock(s, r);
    }
  }

  if (s.src) drawSource(s);
  if (s.dst) drawDestination(s);

  if (s.started && s.blockFlash > 0) {
    drawBlockSpark(s, ms);
  }

  rect(200, 790, 140, 60, "#1F3A4C", 12);
  line(215, 820, 325, 820, "#7ED0E6", 2);
  text("重置", 270, 815, 20, "#7ED0E6");

  if (s.result === 'WIN') {
    drawWinPanel(s, ms);
  } else if (s.pendingClear) {
    drawClearPanel(s, ms);
  }
}

function drawBoard(s) {
  let left = 45, top = 220, size = 90, cols = 5, rows = 5;
  rect(left - 8, top - 8, cols * size + 16, rows * size + 16, "#6B5320", 10);
  rect(left - 4, top - 4, cols * size + 8, rows * size + 8, "#5A4520", 8);
  for (let c = 0; c < cols; c++) {
    for (let r = 0; r < rows; r++) {
      let x = left + c * size, y = top + r * size;
      let base = (c + r) % 2 === 0 ? "#1A2E3C" : "#152834";
      rect(x, y, size, size, base, 4);
      rect(x + 3, y + 3, size - 6, size - 6, "#12222D", 3);
      line(x, y + size - 1, x + size, y + size - 1, "#25404F", 1);
      line(x + size - 1, y, x + size - 1, y + size, "#25404F", 1);
      circle(x + 9, y + 9, 2.5, "#C9A44C");
      circle(x + size - 9, y + 9, 2.5, "#C9A44C");
      circle(x + 9, y + size - 9, 2.5, "#C9A44C");
      circle(x + size - 9, y + size - 9, 2.5, "#C9A44C");
    }
  }
}

function drawMirror(s, m) {
  let p = cellCenter(m.c, m.r);
  let rot = m.dir === 0 ? -Math.PI / 4 : Math.PI / 4;
  circle(p.x, p.y, 32, "#6B5320");
  circle(p.x, p.y, 26, "#4A3A1A");
  circle(p.x, p.y, 22, "#2A241A");
  circle(p.x, p.y, 6, "#C9A44C");
  circle(p.x, p.y, 3, "#FFF2D9");
  let ax = Math.cos(rot), ay = Math.sin(rot);
  line(p.x - ax * 18, p.y - ay * 18, p.x + ax * 18, p.y + ay * 18, "#C9A44C", 5);
  line(p.x - ax * 16, p.y - ay * 16, p.x + ax * 16, p.y + ay * 16, "#7ED0E6", 3);
  circle(p.x + ax * 18, p.y + ay * 18, 4, "#D9C06A");
  circle(p.x - ax * 18, p.y - ay * 18, 4, "#D9C06A");
}

function drawSource(s) {
  if (!s.src) return;
  let p = cellCenter(s.src.c, s.src.r);
  circle(p.x, p.y, 22, "#2A4A60");
  circle(p.x, p.y, 16, "#1F3A4C");
  circle(p.x, p.y, 8, "#C9A44C");
  let dx = 0, dy = 0;
  if (s.src.dir === 1) dx = 30;
  if (s.src.dir === 3) dx = -30;
  if (s.src.dir === 2) dy = -30;
  if (s.src.dir === 4) dy = 30;
  line(p.x, p.y, p.x + dx, p.y + dy, "#C9A44C", 4);
  circle(p.x + dx, p.y + dy, 5, "#FFE08A");
}

function drawDestination(s) {
  if (!s.dst) return;
  let p = cellCenter(s.dst.c, s.dst.r);
  let flash = s.clearFlash > 0 || s.result === 'WIN';
  drawCrystal(p.x, p.y, 20, flash ? "#FFFFFF" : "#7ED0E6", flash);
}

function drawCrystal(x, y, size, color, glow) {
  if (glow) {
    circle(x, y, size + 12, "#7ED0E6" + "66");
    circle(x, y, size + 6, "#FFFFFF" + "44");
  }
  poly([
    x, y - size,
    x + size * 0.7, y - size * 0.4,
    x + size * 0.5, y + size * 0.8,
    x - size * 0.5, y + size * 0.8,
    x - size * 0.7, y - size * 0.4
  ], color);
  line(x, y - size, x + size * 0.7, y - size * 0.4, "#FFFFFF", 1);
  line(x, y - size, x - size * 0.7, y - size * 0.4, "#FFFFFF", 1);
  line(x, y + size * 0.8, x + size * 0.5, y + size * 0.8, "#FFFFFF", 1);
  line(x, y - size, x, y + size * 0.8, "#FFFFFF44", 1);
}

function drawRock(s, r) {
  let p = cellCenter(r.c, r.r);
  poly([
    p.x - 28, p.y - 3,
    p.x - 12, p.y - 24,
    p.x + 14, p.y - 18,
    p.x + 28, p.y - 4,
    p.x + 22, p.y + 14,
    p.x - 4, p.y + 24,
    p.x - 24, p.y + 10
  ], "#4A5A6A");
  poly([
    p.x - 24, p.y + 6,
    p.x - 10, p.y - 14,
    p.x + 12, p.y - 10,
    p.x + 24, p.y + 4,
    p.x + 10, p.y + 18,
    p.x - 12, p.y + 20
  ], "#3A4A5A");
  circle(p.x - 8, p.y - 6, 5, "#5A6A7A");
  circle(p.x + 10, p.y + 8, 4, "#2A3A4A");
  polygonTexture(p.x - 20, p.y + 10, 8, "#2A3A4A");
}

function drawBeam(s, ms) {
  if (!s.beam) return;
  for (let i = 0; i < s.beam.length; i++) {
    let b = s.beam[i];
    let p = cellCenter(b.c, b.r);
    let color = s.loop && s.loop.length > 0 ? "#FF5555" : (i === s.beam.length - 1 ? "#FFD966" : "#FFA500");
    drawLaserSegment(b, p, color, s, ms, i);
  }
}

function drawLaserSegment(b, p, color, s, ms, idx) {
  if (idx===0) return;
  let prev = s.beam[idx-1];
  line(prev.px,prev.py,p.x,p.y,"#FFA50055",13);
  line(prev.px,prev.py,p.x,p.y,color,6);
  line(prev.px,prev.py,p.x,p.y,"#FFFFFF",2);
  circle(p.x,p.y,5,color);

}

function drawLoopPulse(x, y, ms) {
  let phase = (ms / 200) % 1;
  let r = 20 + phase * 28;
  circle(x, y, r, "#FF5555" + Math.floor((1 - phase) * 255).toString(16).padStart(2, '0'));
  circle(x, y, r * 0.7, "#FF5555" + "55");
}

function drawBlockSpark(s, ms) {
  if (!s.beam || s.beam.length === 0) return;
  let last = s.beam[s.beam.length - 1];
  let p = cellCenter(last.c, last.r);
  for (let i = 0; i < 10; i++) {
    let ang = (i / 10) * Math.PI * 2 + ms / 80;
    let rad = 15 + Math.sin(ms / 90 + i) * 6;
    let sx = p.x + Math.cos(ang) * rad;
    let sy = p.y + Math.sin(ang) * rad;
    circle(sx, sy, 3, "#FFD966");
    circle(sx + 1, sy - 1, 1.5, "#FFFFFF");
  }
}

function drawWinPanel(s, ms) {
  rect(70, 330, 400, 240, "#1F3A4CEE", 22);
  rect(84, 344, 376, 212, "#162835EE", 18);
  circle(270, 380, 26, "#C9A44C33");
  circle(270, 380, 18, "#C9A44C66");
  text("工坊校准完成！", 270, 420, 30, "#C9A44C");
  text("所有水晶已点亮", 270, 465, 18, "#7ED0E6");
  text("点击任意处重新开始", 270, 525, 16, "#FFFFFF");
}

function drawClearPanel(s, ms) {
  rect(90, 350, 360, 190, "#1F3A4CEE", 20);
  rect(102, 362, 336, 166, "#162835EE", 15);
  circle(270, 400, 20, "#7ED0E644");
  text("水晶激活！", 270, 420, 28, "#7ED0E6");
  text("即将进入下一关...", 270, 465, 18, "#FFFFFF");
}

function drawGear(x, y, radius, phase, color, alpha) {
  let teeth = 8;
  for (let i = 0; i < teeth; i++) {
    let ang = phase + (i / teeth) * Math.PI * 2;
    circle(x + Math.cos(ang) * (radius + 5), y + Math.sin(ang) * (radius + 5), 5, color + "AA");
  }
  circle(x, y, radius, color + "88");
  circle(x, y, radius - 8, "#0E1E2F" + "AA");
  circle(x, y, 4, color + "CC");
}

function polygonTexture(x, y, size, color) {
  poly([x, y, x + size, y - 4, x + size * 2, y + 2, x + size, y + size, x - 2, y + size], color);
}

function cellCenter(c, r) {
  let top = 220, left = 45, size = 90;
  return { x: left + c * size + size / 2, y: top + r * size + size / 2 };
}
