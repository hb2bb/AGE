function assets(config){
  return {
    sprites: {
      firefly_shooter: {
        colors: ['#2e6b3f','#f5d0a0','#f5e9c0','#ffeeb0','#fff5d0'],
        frameMs: 120,
        frames: [
          ['0010','0120','1230','1210','0010','0000'],
          ['0010','0120','1230','1210','0010','0000'],
          ['0010','0120','1230','1210','0010','0000']
        ]
      },
      frost_shroom: {
        colors: ['#5a8ab0','#7ca6cc','#d0e8f0','#a0c8e0'],
        frameMs: 120,
        frames: [
          ['0110','1331','1331','0330'],
          ['0110','1331','1331','0330']
        ]
      },
      fly: {
        colors: ['#c0e8b0','#609060','#a0e8f0','#e0f0ff'],
        frameMs: 100,
        frames: [
          ['0200','2000','2000','0000','0000'],
          ['0000','0202','2000','2000','0000']
        ]
      },
      beetle: {
        colors: ['#5a3a2a','#4c2f20','#6a4a3a','#3d281a'],
        frameMs: 150,
        frames: [
          ['3000','1200','0330','0000'],
          ['3000','1200','0330','0000']
        ]
      },
      brute: {
        colors: ['#4a3020','#3d281a','#2d1a10','#e0e0e0'],
        frameMs: 200,
        frames: [
          ['3100','1200','0310','0000'],
          ['3100','1200','0310','0000']
        ]
      }
    },
    sounds: {
      shoot: { wave: 'chime', start: 1200, end: 180, ms: 120, gain: 80 },
      frost: { wave: 'noise', start: 300, end: 80, ms: 350, gain: 85 },
      hit: { wave: 'thump', start: 220, end: 60, ms: 80, gain: 70 },
      place: { wave: 'sine', start: 500, end: 250, ms: 150, gain: 75 },
      split: { wave: 'triangle', start: 700, end: 200, ms: 180, gain: 65 }
    }
  };
}