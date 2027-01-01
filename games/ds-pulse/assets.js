function assets(config) {
  return {
    sprites: {},
    sounds: {
      beat: { wave: 'thump', start: 180, end: 55, ms: 180, gain: 85 },
      windup: { wave: 'triangle', start: 220, end: 850, ms: 280, gain: 60 },
      attack: { wave: 'noise', start: 1100, end: 90, ms: 180, gain: 70 },
      dodge: { wave: 'chime', start: 520, end: 220, ms: 130, gain: 60 },
      success_dodge: { wave: 'chime', start: 800, end: 1000, ms: 280, gain: 70 },
      punch: { wave: 'sine', start: 130, end: 60, ms: 140, gain: 80 },
      hit: { wave: 'noise', start: 280, end: 85, ms: 200, gain: 85 },
      hit_weak: { wave: 'noise', start: 230, end: 75, ms: 140, gain: 70 },
      uppercut_hit: { wave: 'sine', start: 280, end: 1300, ms: 420, gain: 90 },
      miss: { wave: 'sine', start: 110, end: 45, ms: 90, gain: 70 },
      fake: { wave: 'triangle', start: 380, end: 180, ms: 180, gain: 50 },
      player_hit: { wave: 'noise', start: 140, end: 70, ms: 140, gain: 80 },
      round_end: { wave: 'chime', start: 620, end: 420, ms: 280, gain: 70 },
      round_restart: { wave: 'chime', start: 520, end: 300, ms: 200, gain: 70 },
      victory: { wave: 'sine', start: 380, end: 1900, ms: 900, gain: 90 },
      defeat: { wave: 'triangle', start: 520, end: 100, ms: 800, gain: 70 }
    }
  };
}