function assets(){
 const red=["#20192b","#803338","#ef5033","#ff9856","#ffda84","#ffface"],blue=["#20192b","#274578","#2f77c5","#73c7fd","#76eeee","#e6fcff"];
 const head=["....00000...","..00233220..",".0233322220.",".03222222220","022222000000","022120455550","021120044440",".0122222000.",".0011222210.","..00111110..","....00000..."];
 const fist=["..000000..",".03333220.","0332222220","0322222220","0222222210","0122222110",".01111110.","..044440..","..000000.."];
 function tile(colors,rows){return {colors,frameMs:270,frames:[rows,rows.map(l=>l.replaceAll("5","4"))]}}
 const sprites={red:tile(red,head),blue:tile(blue,head),ember:tile(red,fist),ice:tile(blue,fist)};
 function blow(ms,hz){
   return pcm(ms,(t,u)=>Math.tanh(1.6*Math.sin(t*hz*(1-.46*u))+1.1*(2*random()-1)*Math.exp(-22*u))*(1-u)**2);
 }
 const sounds={hit:blow(225,980),block:blow(125,2140),uppercut:blow(440,635),
   swing:pcm(115,(t,u)=>.22*(2*random()-1)*Math.sin(Math.PI*u)),warn:blow(105,2950)};
 return {sprites,sounds};
}
