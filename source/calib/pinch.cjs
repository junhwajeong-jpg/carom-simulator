// A ball frozen on a long cushion, hit dead on. The user's reference: the cue ball goes back to the opposite long cushion and stops about halfway back.
const {P}=require('./calib.cjs');const DT=1/480,R=32.75,D=65.5,W=2448,H=1224;
function shot(cfg,pinch,power,back=400,tipB=0){P.PINCH=pinch;const oy=H-R-.01,e=new P([{x:1224,y:oy-D-back},{x:1224,y:oy}],cfg);e.record=()=>{};e.launch(0,-90,P.speedOf(power),{a:0,b:tipB});
  let n=0,hit=false,vin=0,vout=0,miny=1e9,walls=0;while(e.moving()&&n++<300000){const c=e.balls[0],pv=c.vy;e.step(DT);if(!hit&&e.ballHits){hit=true;vin=pv;}if(hit){if(c.vy<vout)vout=c.vy;miny=Math.min(miny,c.y);}}
  const c=e.balls[0],ev=e.events.filter(v=>v.type==='wall'&&v.i===0).length;
  // where it ends, as a share of the table width measured from the cushion the object ball lies on (0) to the opposite cushion (1)
  const pos=y=>+((H-R-D-y)/(H-2*R-D)).toFixed(2);
  return {back_pct:Math.round(-100*vout/vin),reached:pos(miny),cue_cushions:ev,stops_at:pos(c.y),object_runs_mm:Math.round(e.distance[1])};}
module.exports={shot};
if(require.main===module){const base={...P.DEFAULTS,ballRestitution:+(process.argv[2]||.93)};
  for(const f of [1,.7,.6,.5,.45,.4,.35,.3,.25,.2]) console.log(`pinch ${f}:`,[30,50,70].map(p=>{const r=shot(base,f,p);return `${p}% -> back ${r.back_pct}%, farthest ${r.reached}, cushions ${r.cue_cushions}, stops ${r.stops_at}`}).join(' | '));}
