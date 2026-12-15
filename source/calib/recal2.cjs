const {laps,tips,P}=require('./calib.cjs');
const base=P.DEFAULTS;
for(const V of [7400,7800]) for(const grip of [.14,.16]) for(const roll of [.0055,.006]){const cfg={...base,rollFriction:roll,cushionGrip:grip,cushionFriction:.2};const a=laps(cfg,V,1/3),b=laps(cfg,V,1/12);
  console.log(`V=${V} roll=${roll} grip=${grip} | 1/3: ${a.cushions}c ${a.laps}laps thin: ${b.cushions}c ${b.laps}laps | tips@2000:`,[1,2,3].map(t=>tips(cfg,2000,t,P.TIP)).join(' '),'| @3000:',[1,2,3].map(t=>tips(cfg,3000,t,P.TIP)).join(' '),'| @4500:',[1,2,3].map(t=>tips(cfg,4500,t,P.TIP)).join(' '));}
