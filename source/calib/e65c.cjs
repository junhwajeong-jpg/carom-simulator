const {P}=require('./calib.cjs');const DT=1/480,D=65.5,base=P.DEFAULTS;
// stop shot: object ball 100 mm ahead (the cue ball is still sliding when it arrives), centre tip
function stop(cfg,V,gap=100){const e=new P([{x:300,y:900},{x:300+gap+D,y:900}],cfg);e.record=()=>{};e.launch(0,0,V,{a:0,b:0});let n=0,hx=null,again=false,spin=0;
  while(n++<120000){e.step(DT);const c=e.balls[0];if(hx===null){if(e.ballHits){hx=c.x;}continue;}if(e.ballHits>1){again=true;break;}if(Math.hypot(c.vx,c.vy)<1)break;}
  return Math.round(e.balls[0].x-hx)+(again?'*':'');}
for(const eb of [.95,.93,.9,.85,.8,.75,.7,.65]){const cfg={...base,ballRestitution:eb};
  console.log(`e=${eb} | stop shot from 100 mm, cue ball runs on (mm): 2500 -> ${stop(cfg,2500)}, 4000 -> ${stop(cfg,4000)}, 6000 -> ${stop(cfg,6000)}`);}
