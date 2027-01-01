function assets(config) {
  return {
    sprites: {},
    sounds: {
      rotate: { wave: "triangle", start: 800, end: 300, ms: 150, gain: 70 },
      laser_move: { wave: "sine", start: 500, end: 700, ms: 80, gain: 60 },
      crystal_clear: { wave: "chime", start: 1200, end: 800, ms: 200, gain: 85 },
      loop_warn: { wave: "noise", start: 300, end: 400, ms: 200, gain: 80 },
      block_hit: { wave: "thump", start: 200, end: 80, ms: 120, gain: 90 }
    }
  };
}