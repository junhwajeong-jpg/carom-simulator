// Object ball frozen on the right short cushion, cue ball hits it dead on: how fast and how far the cue ball comes back.
const {P}=require('./calib.cjs');const DT=1/480,R=32.75,D=65.5,W=2448,base=P.DEFAULTS;
function frozen(cfg,V,gap=600){const ox=W-R-.01,e=new P([{x:ox-D-gap,y:612},{x:ox,y:612}],cfg);e.record=()=>{};e.launch(0,0,V,{a:0,b:0});let n=0,vin=0,vback=0,hx=null,minx=null;
  while(e.moving()&&n++<200000){const c=e.balls[0],pv=c.vx;e.step(DT);if(hx===null&&e.ballHits){hx=c.x;vin=pv;}if(hx!==null){if(c.vx<vback)vback=c.vx;if(minx===null||c.x<minx)minx=c.x;if(e.ballHits>2||e.cushionHits>1&&c.vx>=0&&n>50&&Math.abs(c.vx)<1)break;}}
  return {back_speed_pct:Math.round(-100*vback/vin),back_mm:Math.round(hx-minx),ballHits:e.ballHits};}
console.log('defaults: cushionRestitution',base.cushionRestitution,'ballRestitution',base.ballRestitution);
for(const V of [2000,4000]) for(const [eb,ec] of [[.95,.95],[.85,.95],[.75,.95],[.65,.95],[.93,.85],[.93,.75],[.93,.65]]){const r=frozen({...base,ballRestitution:eb,cushionRestitution:ec},V);
  console.log(`V=${V} ball e=${eb} cushion e=${ec} -> cue comes back at ${r.back_speed_pct}% of its speed, travels back ${r.back_mm} mm (ball contacts ${r.ballHits}) | formula ec*((1+e)/2)^2-((1-e)/2)^2 = ${Math.round(100*(ec*((1+eb)/2)**2-((1-eb)/2)**2))}%`);}
