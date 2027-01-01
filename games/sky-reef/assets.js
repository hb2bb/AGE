function assets(){
 const colors=["#102746","#24718a","#67faf2","#eefcfa","#2d5398","#ffb34a","#f56a5a","#8e3961","#ffeb86"];
 const tile=rows=>({colors,frameMs:90,frames:[rows,rows.map(l=>l.replaceAll("2","3").replaceAll("5","8").replaceAll("6","5"))]});
 let drone=["7..........7","67..7777..76","767766667767",".6675555766.",".7663883667.","..87666678..","..7.7667.7..",".....77....."];
 let sprites={
  pilot:tile([".....33.....",".....33.....","....3223....","....3223....",".2..3443..2.",".3.340043.3.",".3344224433.","233433334332","231345543132","24.141141.42","...25..52...","....2..2...."]),
  drone:tile(drone),manta:tile(drone.map(l=>l.replaceAll("7","4").replaceAll("6","7"))),
  cell:tile(["..5555..",".533335.","53.88.35","53888835","53888835","53.88.35",".533335.","..5555.."])
 };
 let sounds={laser:pcm(88,(t,u)=>.26*Math.sin(t*(5500-2530*u))*(1-u)**2),
  burst:pcm(270,(t,u)=>.7*(random()*2-1+Math.sin(t*500))*(1-u)**3),
  pulse:pcm(490,(t,u)=>.77*Math.sin(850*t+54*Math.sin(38*t))*(1-u)),
  charge:pcm(200,(t,u)=>.5*Math.sin(t*(2600+6000*u))*(1-u)),
  hurt:pcm(240,(t,u)=>.82*Math.sin(1350*t-610*t*u)*(1-u))};
 return {sprites,sounds};
}
