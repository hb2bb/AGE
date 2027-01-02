// A candy galaxy, built from the board's own animated gems.
function cover() {
  rect(0, 0, W, H, "#140f37");
  for (let i = 16; i > 0; i--) {
    circle(244, 170, 24 * i, "#9357ff0d");
  }
  function star(x, y, r, color) {
    poly([x, y-r, x+r*.23, y-r*.2, x+r*.8, y, x+r*.23, y+r*.2,
          x, y+r, x-r*.23, y+r*.2, x-r*.8, y, x-r*.23, y-r*.2], color);
  }
  for (let i = 0; i < 85; i++) {
    const x = random()*W, y = random()*H;
    if (i%7) circle(x, y, 1+random()*1.6, "#bcbaffaa");
    else star(x, y, 5+random()*6, "#fff7c9");
  }
  function orbit(start, color, width) {
    const pos = a => [256+222*Math.cos(a), 144+82*Math.sin(a)-51*Math.cos(a)];
    for (let i = 0; i < 50; i++) {
      const a = start+Math.PI*i/50;
      line(...pos(a), ...pos(a+Math.PI/50), color, width);
    }
  }
  orbit(Math.PI, "#b3a4ff", 3);
  sprite("gem4", 398, 64, 80, .32);
  sprite("gem3", 118, 218, 81, .24);
  sprite("gem2", 133, 96, 122, -.39);
  sprite("gem5", 374, 176, 129, .45);
  sprite("gem0", 241, 129, 211, -.18);
  orbit(0, "#f782df44", 12);
  orbit(0, "#ffe7fe", 3);
  sprite("gem1", 291, 218, 115, .15);
  star(185, 83, 22, "#ffffff");
  star(344, 138, 18, "#fffccd");
  star(122, 174, 15, "#fffccd");
}
