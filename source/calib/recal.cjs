const {laps,tips,P}=require('./calib.cjs');
const base=P.DEFAULTS;
const show=(tag,cfg,V)=>{const a=laps(cfg,V,1/3),b=laps(cfg,V,1/12);
  console.log(tag,`V=${V} roll=${cfg.rollFriction} ec=${cfg.cushionRestitution} grip=${cfg.cushionGrip} muc=${cfg.cushionFriction} | 1/3: ${a.cushions}c ${a.laps}laps  thin: ${b.cushions}c ${b.laps}laps | tips@2000:`,[0,1,2,3].map(t=>tips(cfg,2000,t,P.TIP)).join(' '),'| @3000:',[0,1,2,3].map(t=>tips(cfg,3000,t,P.TIP)).join(' '));};
show('old(no limit)',{...base,slideLimit:1e9},6800);
show('new default  ',{...base},6800);
for(const V of [6800,7400]) for(const roll of [.006,.007]) for(const grip of [.1,.14,.18]) for(const muc of [.14,.2]) show('cand',{...base,rollFriction:roll,cushionGrip:grip,cushionFriction:muc},V);
