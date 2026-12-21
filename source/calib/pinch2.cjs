const {P,laps}=require('./calib.cjs');const {shot}=require('./pinch.cjs');const DT=1/480,R=32.75,D=65.5,W=2448,H=1224;
const base={...P.DEFAULTS,ballRestitution:.93};
for(const f of [.38,.36,.35,.34,.32]) console.log(`pinch ${f} @50%:`,JSON.stringify(shot(base,f,50)));
const f=.35;
console.log('--- pinch .35: power sweep (cue ball 400 mm away, centre tip)');
for(const p of [20,30,40,50,60,70,80,100]) console.log(` ${p}%`,JSON.stringify(shot(base,f,p)));
console.log('--- distance / tip at 50%');
for(const [back,tb,name] of [[150,0,'150 mm centre'],[400,0,'400 mm centre'],[800,0,'800 mm centre'],[400,P.TIP,'400 mm follow 1 tip'],[400,2*P.TIP,'400 mm follow 2 tips'],[400,-P.TIP,'400 mm draw 1 tip']]) console.log(` ${name}`,JSON.stringify(shot(base,f,50,back,tb)));
// object ball a little off the cushion: the rule fades out by 6 mm
function off(gapC,power){P.PINCH=f;const oy=H-R-gapC,e=new P([{x:1224,y:oy-D-400},{x:1224,y:oy}],base);e.record=()=>{};e.launch(0,-90,150+(P.MAX_SPEED-150)*power/100,{a:0,b:0});let n=0,hit=false,vin=0,vout=0;while(e.moving()&&n++<300000){const c=e.balls[0],pv=c.vy;e.step(DT);if(!hit&&e.ballHits){hit=true;vin=pv;}if(hit&&c.vy<vout)vout=c.vy;}return Math.round(-100*vout/vin);}
console.log('--- object ball off the cushion by (mm) -> cue comes back at % of its speed:',[0.01,1,2,3,4,5,6,8,15,40].map(g=>`${g}: ${off(g,50)}%`).join('  '));
P.PINCH=f;console.log('--- laps at e=.93 with the rule on:',JSON.stringify(laps(base,7400,1/3)),JSON.stringify(laps(base,7400,1/12)));
P.PINCH=1;console.log('--- laps at e=.93 with the rule off:',JSON.stringify(laps(base,7400,1/3)));
