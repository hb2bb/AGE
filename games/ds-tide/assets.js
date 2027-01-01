function assets(config){
  return {
    sprites: {},
    sounds: {
      flap: {wave:'noise', start:1800, end:600, ms:110, gain:65},
      star: {wave:'sine', start:1500, end:2600, ms:130, gain:55},
      gate: {wave:'triangle', start:620, end:1180, ms:150, gain:75},
      hit: {wave:'noise', start:1400, end:180, ms:220, gain:85},
      win: {wave:'chime', start:600, end:1600, ms:900, gain:70},
      lose: {wave:'sine', start:500, end:90, ms:1100, gain:65}
    }
  };
}