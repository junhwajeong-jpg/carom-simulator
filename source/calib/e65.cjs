// What the ball elasticity changes: the user's lap criterion, and a stop shot (which a real table answers without instruments).
const {laps,tips,P}=require('./calib.cjs');
const DT=1/240,D=65.5,base=P.DEFAULTS;
function stop(cfg,V,gap){   // dead-centre hit, centre tip, object ball `gap` mm away: how far the cue ball still travels after the hit, and the speeds right after it
  const e=new P([{x:500,y:612},{x:500+gap+D,y:612}],cfg);e.record=()=>{};e.launch(0,0,V,{a:0,b:0});let n=0,hx=null,v0=0,vc=0,vo=0;
  while(e.moving()&&n++<60000){const pv=e.balls[0].vx;e.step(DT);if(hx===null&&e.ballHits){hx=e.balls[0].x;v0=pv;vc=e.balls[0].vx;vo=e.balls[1].vx;}}
  return {cue_keeps_pct:+(100*vc/v0).toFixed(1),object_gets_pct:+(100*vo/v0).toFixed(1),cue_runs_on_mm:Math.round(e.balls[0].x-hx),object_runs_mm:Math.round(e.distance[1])};
}
for(const eb of [.95,.9,.85,.8,.75,.65]){
  const cfg={...base,ballRestitution:eb},a=laps(cfg,7400,1/3),b=laps(cfg,7400,1/12),h=laps(cfg,7400,1/2);
  console.log(`e=${eb} | laps at full power: 1/3 thick ${a.laps} (${a.cushions} cushions, ${a.dist_m} m) · 1/2 thick ${h.laps} · very thin ${b.laps} | stop shot 300 mm away, medium (3000 mm/s):`,JSON.stringify(stop(cfg,3000,300)),'| hard (6000):',JSON.stringify(stop(cfg,6000,300)));
}
