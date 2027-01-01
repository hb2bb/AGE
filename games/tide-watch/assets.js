function assets(){
  const colors=["#0c2234","#295969","#4c92a3","#95e3cf","#fdf6df","#ffce59","#ff9144","#d85445","#762f45","#9ee6ff","#4286f2"];
  function tile(lines,anim){
    const frames=[lines];
    if(anim)frames.push(lines.map(anim));
    return {colors,frames,frameMs:240};
  }
  const tower=[
    ".....55.....","....5665....","...553355...","..33344333..","..11111111..","...054450...","...054450...","..33222233..","...221122...","...123321...","..11122111..",".3222222223."
  ];
  const glow=line=>line.replaceAll("5","4");
  const beast=[
    "............","..8......8..",".768....867.","7766.77.6677","677777777776",".8707007078.",".8707007078.","..87788778..",".7787777877.","87.888888.78","8..87..78..8","..87....78.."
  ];
  const wave=(line,i)=>i>8?[...line.slice(1),line[0]].join(""):line;
  const sprites={
    lamp:tile(tower,glow),
    frost:tile(tower.map(l=>l.replaceAll("5","9").replaceAll("6","a").replaceAll("3","a")),l=>l.replaceAll("9","4")),
    wall:tile(["............","............","..33....33..",".3223..3223.",".2211331122.","321122221123","211322223112","212211112212","111222222111","121112211121","111111111111","............"]),
    crab:tile(beast,wave),
    king:tile(beast.map((l,i)=>i<3?["...5.55.5...","...655556...","...666666..."][i]:l.replaceAll("7","a").replaceAll("6","9")),wave)
  };
  const zap=(hz,n)=>pcm(n,(t,u)=>.62*Math.sin(6.283*t*(hz-hz*.38*u))*(1-u)**2);
  const sounds={build:zap(790,220),refund:zap(340,130),dry:zap(170,140),hit:zap(220,85),shoot:zap(420,96),
    sink:pcm(300,(t,u)=>(.5*Math.sin(t*390)+.36*(random()*2-1))*(1-u)**2)};
  return {sprites,sounds};
}
