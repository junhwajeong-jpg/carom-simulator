// Reproduce the shot in the user's screenshot (large table, power 100, centre tip, 185.63 deg).
// Read off the picture (mm): cue start (2182,392), cue centre at the hit (1125,495), first cushion after the hit: top cushion at x≈400,
// cue ball ends at about (2333,190) after 8 cushions: R T L B R T L R (as seen on the phone, rotated).
const {P}=require('./free.cjs');const DT=1/480,W=2840,H=1420,D=61.5,R=D/2;
function go(cfg,thick,side,patch){const a=185.63*Math.PI/180,dx=Math.cos(a),dy=-Math.sin(a),hit={x:1125,y:495},off=(1-thick)*D*side;
  const ob={x:hit.x+dx*Math.sqrt(D*D-off*off)-dy*off,y:hit.y+dy*Math.sqrt(D*D-off*off)+dx*off};
  const e=new P([{x:2182,y:392},ob],cfg);e.width=W;e.height=H;e.radius=R;e.record=()=>{};if(patch)patch(e);e.launch(0,185.63,P.speedOf(100),{a:0,b:0});
  let n=0;while(e.moving()&&n++<400000)e.step(DT);
  const ev=e.events,seq=ev.filter(v=>v.i===0||v.j===0).map(v=>v.type==='ball'?'o':(v.axis==='x'?(v.side>0?'R':'L'):(v.side>0?'B':'T'))).join('');
  const fw=ev.find(v=>v.type==='wall'&&v.i===0);
  return {thick,seq,cue_cushions:ev.filter(v=>v.type==='wall'&&v.i===0).length,all_cushions:e.cushionHits,ballHits:e.ballHits,end:[Math.round(e.balls[0].x),Math.round(e.balls[0].y)],obj_end:[Math.round(e.balls[1].x),Math.round(e.balls[1].y)],t:+e.time.toFixed(2),firstWallAt:fw?fw.at:null};}
module.exports={go};
if(require.main===module){const cfg={...P.DEFAULTS,ballRestitution:.93};
  for(const side of [1,-1]) for(const th of [.1,.15,.2,.25,.3,.35,.4,.5,.6,.7]) console.log('side',side,JSON.stringify(go(cfg,th,side)));}
