function draw(s, ms, config) {
  const W = 540, H = 960;
  const cx = W * 0.5, cy = H * 0.5;

  function hexAlpha(hex, alpha) {
    const a = Math.max(0, Math.min(255, Math.floor(alpha * 255)));
    return hex + a.toString(16).padStart(2, '0');
  }

  function drawBackground(s) {
    // 夜空渐变
    rect(0, 0, W, H, '#0B0F2A');
    for (let i = 0; i < 24; i++) {
      const y = i * 40;
      const alpha = 0.04 + i * 0.012;
      rect(0, y, W, 40, hexAlpha('#2B1550', alpha));
    }
    // 地面
    rect(0, H * 0.72, W, H * 0.28, '#1A0E3A');
    line(0, H * 0.72, W, H * 0.72, '#FF3B3B', 2);
    line(0, H * 0.74, W, H * 0.74, '#FF3B3B', 1);
    // 拳台围绳
    line(0, H * 0.55, W, H * 0.55, '#2B1550', 4);
    line(0, H * 0.57, W, H * 0.57, '#2B1550', 4);
    line(0, H * 0.59, W, H * 0.59, '#2B1550', 4);
    // 霓虹灯条
    line(40, H * 0.55, 200, H * 0.55, '#FF3B3B', 2);
    line(300, H * 0.57, 500, H * 0.57, '#FF3B3B', 2);
    line(100, H * 0.59, 260, H * 0.59, '#FF3B3B', 2);
  }

  function drawSmoke(s, ms) {
    const smoke = [
      { x: 120, y: 210, r: 70, speed: 0.0002, amp: 30, alpha: 0.06 },
      { x: 430, y: 280, r: 90, speed: 0.00015, amp: 25, alpha: 0.08 },
      { x: 80, y: 520, r: 55, speed: 0.00025, amp: 20, alpha: 0.05 },
      { x: 460, y: 340, r: 80, speed: 0.00018, amp: 35, alpha: 0.07 },
      { x: 250, y: 160, r: 100, speed: 0.00012, amp: 20, alpha: 0.09 },
      { x: 380, y: 200, r: 75, speed: 0.00022, amp: 40, alpha: 0.06 }
    ];
    for (let i = 0; i < smoke.length; i++) {
      const sp = smoke[i];
      const phase = (ms * sp.speed + i * 0.15) % 1;
      const angle = phase * Math.PI * 2;
      const x = sp.x + Math.sin(angle) * sp.amp;
      const y = sp.y + Math.cos(angle) * sp.amp * 0.3;
      const alpha = sp.alpha + 0.08 * (0.5 + 0.5 * Math.sin(angle));
      circle(x, y, sp.r, hexAlpha('#2B1550', alpha));
    }
  }

  function drawEnemy(s, ms) {
    const ex = 270, ey = 280;
    const isAttack = s.enemyState === 'attack';
    const isWindup = s.enemyState === 'windup';
    const isRecover = s.enemyState === 'recover';
    const isFake = s.enemyState === 'fake';
    const isKo = s.enemyHp <= 0;

    const bob = Math.sin(ms * 0.004) * 5;
    const lean = isAttack ? -0.25 : isWindup ? 0.2 : isRecover ? 0.1 : 0;
    const armExt = isAttack ? 45 : isWindup ? 20 : 0;

    // 身体阴影
    poly([ex - 70, ey + 90 + bob + 5,
          ex + 70, ey + 90 + bob + 5,
          ex + 55, ey + 190 + bob + 5,
          ex - 55, ey + 190 + bob + 5], hexAlpha('#000000', 0.5));

    // 身体
    poly([ex - 70, ey + 90 + bob,
          ex + 70, ey + 90 + bob,
          ex + 55, ey + 190 + bob,
          ex - 55, ey + 190 + bob], '#0A0A1A');

    // 肌肉线条
    line(ex - 40, ey + 120 + bob, ex - 30, ey + 160 + bob, '#1A1A2E', 2);
    line(ex + 40, ey + 120 + bob, ex + 30, ey + 160 + bob, '#1A1A2E', 2);
    line(ex - 10, ey + 110 + bob, ex + 10, ey + 110 + bob, '#1A1A2E', 2);

    // 头
    circle(ex, ey - 40 + bob, 38, '#0A0A1A');
    circle(ex, ey - 52 + bob, 12, '#11111F');

    // 头部细节
    circle(ex - 12, ey - 58 + bob, 4, '#1A1A2E');
    circle(ex + 12, ey - 58 + bob, 4, '#1A1A2E');
    line(ex - 18, ey - 28 + bob, ex + 18, ey - 28 + bob, '#1A1A2E', 2);

    // 拳套
    const leftGloveX = ex - 60 + (s.enemyAttackSide === 'left' && (isWindup || isAttack) ? armExt : 0);
    const rightGloveX = ex + 60 + (s.enemyAttackSide === 'right' && (isWindup || isAttack) ? armExt : 0);
    const gloveY = ey + 80 + bob;
    circle(leftGloveX, gloveY, 28, '#D8202A');
    circle(leftGloveX - 5, gloveY - 8, 12, '#FF3B3B');
    circle(rightGloveX, gloveY, 28, '#D8202A');
    circle(rightGloveX + 5, gloveY - 8, 12, '#FF3B3B');

    // 拳头高光
    circle(leftGloveX - 8, gloveY - 12, 4, '#FFFFFF');
    circle(rightGloveX + 8, gloveY - 12, 4, '#FFFFFF');

    // 眼睛
    if (isKo) {
      line(ex - 22, ey - 50 + bob, ex - 8, ey - 40 + bob, '#FF3B3B', 3);
      line(ex + 8, ey - 40 + bob, ex + 22, ey - 50 + bob, '#FF3B3B', 3);
    } else {
      circle(ex - 13, ey - 45 + bob, 5, '#FF3B3B');
      circle(ex + 13, ey - 45 + bob, 5, '#FF3B3B');
      // 瞳孔
      circle(ex - 13, ey - 45 + bob, 2, '#FFFFFF');
      circle(ex + 13, ey - 45 + bob, 2, '#FFFFFF');
    }

    // 霓虹轮廓
    line(ex - 70, ey + 90 + bob, ex + 70, ey + 90 + bob, '#FF3B3B', 2);
    line(ex - 55, ey + 190 + bob, ex + 55, ey + 190 + bob, '#FF3B3B', 2);

    // 敌人血条
    const barW = 140, barH = 12;
    rect(ex - barW / 2, ey - 130 + bob, barW, barH, '#444444');
    rect(ex - barW / 2, ey - 130 + bob, barW * (s.enemyHp / 100), barH, '#FF3B3B');
  }

  function drawPlayer(s, ms) {
    const gloveY = 620;
    const leftX = 170, rightX = 370;
    const dodgeOffset = s.playerDodgeSide === 'left' ? -35 : s.playerDodgeSide === 'right' ? 35 : 0;
    const punchOffsetL = s.playerPunchSide === 'left' ? 50 : 0;
    const punchOffsetR = s.playerPunchSide === 'right' ? 50 : 0;

    // 左拳套
    const lx = leftX + dodgeOffset + punchOffsetL;
    const ly = gloveY + 20;
    circle(lx, ly, 42, '#D8202A');
    circle(lx, ly - 12, 32, '#FF3B3B');
    circle(lx + 12, ly - 18, 10, '#FFFFFF');

    // 右拳套
    const rx = rightX + dodgeOffset + punchOffsetR;
    const ry = gloveY + 20;
    circle(rx, ry, 42, '#D8202A');
    circle(rx, ry - 12, 32, '#FF3B3B');
    circle(rx - 12, ry - 18, 10, '#FFFFFF');

    // 手臂
    line(lx, ly - 10, 270, gloveY + 70, '#0A0A1A', 8);
    line(rx, ry - 10, 270, gloveY + 70, '#0A0A1A', 8);

    // 拳套发光
    if (s.playerPunchSide === 'left') {
      circle(lx, ly, 50, hexAlpha('#FF3B3B', 0.3));
    } else if (s.playerPunchSide === 'right') {
      circle(rx, ry, 50, hexAlpha('#FF3B3B', 0.3));
    }
  }

  function drawHitEffects(s, ms) {
    if (s.hitFeedback > 0) {
      rect(0, 0, W, H, hexAlpha('#FFFFFF', s.hitFeedback / 0.3 * 0.8));
      const particles = 12;
      for (let i = 0; i < particles; i++) {
        const angle = (i / particles) * Math.PI * 2 + ms * 0.01;
        const dist = 60 + Math.sin(ms * 0.02 + i) * 30;
        circle(270 + Math.cos(angle) * dist, 350 + Math.sin(angle) * dist, 4, '#FF3B3B');
      }
    }
    if (s.missFeedback > 0) {
      rect(0, 0, W, H, hexAlpha('#FF3B3B', s.missFeedback / 0.3 * 0.35));
    }
    if (s.slowmoTimer > 0) {
      rect(0, 0, W, H, hexAlpha('#2B1550', 0.2));
    }
  }

  function drawHUD(s) {
    // 玩家血量
    rect(30, 30, 220, 18, '#333333');
    rect(30, 30, 220 * (s.playerHp / 100), 18, '#FF3B3B');
    text('生命 ' + Math.floor(s.playerHp), 140, 44, 14, '#FFFFFF');

    // 反应条
    rect(290, 30, 220, 18, '#333333');
    rect(290, 30, 220 * (s.reaction / s.reactionMax), 18, '#2B1550');
    text('反应 ' + Math.floor(s.reaction), 400, 44, 14, '#FFFFFF');

    // 连段
    text('连段 ' + s.combo, 270, 80, 22, '#FFFFFF');
    // 回合
    text('第 ' + s.round + ' 回合', 270, 115, 18, '#FFFFFF');
  }

  function drawStartScreen(s, ms) {
    const pulse = 0.5 + 0.5 * Math.sin(ms * 0.003);
    text('霓虹拳台', 270, 240, 56, '#FF3B3B');
    text('点击屏幕或按 J/K 开始', 270, 340, 24, '#FFFFFF');
    text('左半屏/← 闪避左侧攻击', 270, 440, 18, '#FFFFFF');
    text('右半屏/→ 闪避右侧攻击', 270, 480, 18, '#FFFFFF');
    text('J 左拳  K 右拳', 270, 530, 18, '#FFFFFF');
    text('敌人破绽时快速点 左-右-左', 270, 580, 18, '#FFFFFF');
    text('两拍内完成上勾拳', 270, 620, 18, '#FFFFFF');
    text('点击任意处开始', 270, 720, 20, hexAlpha('#FF3B3B', pulse));
  }

  function drawCountdown(s) {
    const num = Math.ceil(s.countdownTimer);
    text('准备 ' + num, 270, 400, 64, '#FF3B3B');
  }

  function drawEndScreen(s, ms) {
    if (s.result === 'win_game') {
      text('你赢了！', 270, 360, 64, '#FF3B3B');
      text('点击屏幕重新开始', 270, 440, 24, '#FFFFFF');
    } else if (s.result === 'lose_game') {
      text('你输了', 270, 360, 64, '#FF3B3B');
      text('点击屏幕重新开始', 270, 440, 24, '#FFFFFF');
    } else if (s.roundState === 'ko') {
      text('击倒！', 270, 360, 64, '#FF3B3B');
    }
  }

  drawBackground(s);
  drawSmoke(s, ms);
  drawEnemy(s, ms);
  drawPlayer(s, ms);
  drawHitEffects(s, ms);

  if (!s.started) {
    drawStartScreen(s, ms);
  } else if (s.roundState === 'countdown') {
    drawCountdown(s);
  } else if (s.roundState === 'ko' || s.roundState === 'won' || s.roundState === 'lost' || s.result) {
    drawEndScreen(s, ms);
  } else {
    drawHUD(s);
  }
}