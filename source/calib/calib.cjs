// Reference shots used to tune the spin engine.
const fs=require('fs'),vm=require('vm');const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync(require('path').join(__dirname,'..','src','spin-engine.js'),'utf8'),ctx);
const P=ctx.CaromSpinPhysics,DT=1/240,R=32.75,D=65.5,W=2448,H=1224;
// A. laps: full power, object ball hit at a given thickness (fraction of the ball covered); cushions the cue ball makes afterwards
function laps(cfg,V,thick,tipB=0){
  const counts=[],dists=[];
  for(let k=0;k<36;k++){
    const th=(k*10+5)*Math.PI/180, sgn=k%2?1:-1, dx=Math.cos(th), dy=Math.sin(th);
    const ob={x:W/2+(((k*37)%11)-5)*60,y:H/2+(((k*53)%7)-3)*50}, off=(1-thick)*D*sgn, back=450;
    const cue={x:ob.x-dx*back-dy*off,y:ob.y-dy*back+dx*off};
    if(cue.x<R+5||cue.x>W-R-5||cue.y<R+5||cue.y>H-R-5)continue;
    const e=new P([cue,ob],cfg);e.record=()=>{};e.launch(0,Math.atan2(-dy,dx)*180/Math.PI,V,{a:0,b:tipB});
    let n=0;while(e.moving()&&n++<40000)e.step(DT);
    if(!e.events.some(v=>v.type==='ball'))continue;
    const first=e.events.findIndex(v=>v.type==='ball');
    if(e.events.slice(first+1).some(v=>v.type==='ball'))continue;         // second ball contact: skip this geometry
    counts.push(e.events.slice(first).filter(v=>v.type==='wall'&&v.i===0).length);dists.push(e.distance[0]/1000);
  }
  const avg=a=>a.reduce((s,v)=>s+v,0)/a.length;
  return {n:counts.length,cushions:+avg(counts).toFixed(2),laps:+(avg(counts)/4).toFixed(2),dist_m:+avg(dists).toFixed(1)};
}
// B. side spin: from the middle of one short rail straight at the other short rail; where it comes back, in diamonds from the start line
function tips(cfg,V,tip,TIP){
  const e=new P([{x:R+150,y:H/2}],cfg);e.record=()=>{};e.launch(0,0,V,{a:tip*TIP,b:0});
  let n=0,hit=false;while(e.moving()&&n++<40000){e.step(DT);if(e.cushionHits>=2)break;}
  const ev=e.events[1];if(!ev)return null;
  const b=e.balls[0];
  return ev.axis==='x'?+((b.y-H/2)/306).toFixed(2):('long@'+((b.x)/306).toFixed(1));
}
module.exports={laps,tips,P};
if(require.main===module){
  const base=P.DEFAULTS;
  console.log('--- laps at full power (1/3 thick | very thin 1/12), centre hit');
  for(const V of [4500,5500,6500]) for(const roll of [.008,.012]) for(const ec of [.75,.85]) for(const sin of [.18]){
    const cfg={...base,rollFriction:roll,cushionRestitution:ec,cushionHeight:sin};
    const a=laps(cfg,V,1/3),b=laps(cfg,V,1/12);
    console.log(`V=${V} roll=${roll} ec=${ec}  1/3: ${a.laps} laps (${a.dist_m}m)   thin: ${b.laps} laps (${b.dist_m}m)`);
  }
  console.log('--- tips: return position in diamonds (target about 0.7 / 1.4 / 2.0)');
  for(const V of [2000,3000]) for(const mu of [.14,.2]) for(const sd of [5,10,15]){
    const cfg={...base,cushionFriction:mu,spinDecay:sd};
    console.log(`V=${V} mu_c=${mu} decay=${sd}:`,[0,1,2,3].map(t=>tips(cfg,V,t,P.TIP)).join('  '));
  }
}
