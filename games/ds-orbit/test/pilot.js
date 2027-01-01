let stage = 0;
let attempt = 0;
let lastLevel = 0;

function play(s, ms, config) {
  if (s.result) return '';
  if (!s.started) {
    if (stage === 0) {
      stage = 1;
      return 'press:' + Math.round(s.ship.x) + ':' + Math.round(s.ship.y);
    }
    return '';
  }
  if (s.level !== lastLevel) {
    lastLevel = s.level;
    attempt = 0;
    stage = 0;
  }
  if (s.phase === 'aim') {
    if (s.drag && s.drag.active) {
      if (stage === 1) {
        stage = 0;
        attempt++;
        const dragPoint = computeDragPoint(s, attempt, config);
        return 'release:' + Math.round(dragPoint.x) + ':' + Math.round(dragPoint.y);
      }
    } else {
      if (stage === 0) {
        stage = 1;
        return 'press:' + Math.round(s.ship.x) + ':' + Math.round(s.ship.y);
      }
    }
  }
  return '';
}

function computeDragPoint(s, attempt, config) {
  const power = config.power || 4;
  const maxDrag = config.maxDragDist || 200;
  const maxSpeed = config.maxSpeed || 900;
  const ship = {x:s.ship.x, y:s.ship.y};
  const goal = {x:s.goal.x, y:s.goal.y};
  let baseAngle = Math.atan2(goal.y - ship.y, goal.x - ship.x);
  const offset = angleOffset(s.level, attempt);
  const angle = baseAngle + offset;
  let speed = 600;
  if (s.level === 2) speed = 560;
  if (speed > maxSpeed) speed = maxSpeed;
  let dragMag = speed / power;
  if (dragMag > maxDrag) dragMag = maxDrag;
  return {
    x: ship.x - Math.cos(angle) * dragMag,
    y: ship.y - Math.sin(angle) * dragMag
  };
}

function angleOffset(level, attempt) {
  if (level === 1) {
    const arr = [0, -0.15, 0.15, -0.28, 0.28, 0];
    return arr[(attempt - 1) % arr.length];
  } else {
    const arr = [0, -0.22, 0.22, -0.38, 0.38, 0.1];
    return arr[(attempt - 1) % arr.length];
  }
}