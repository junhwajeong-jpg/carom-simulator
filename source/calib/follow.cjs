// The diagram: cue ball near the centre, red 1 frozen on the right short cushion, hit almost full with follow and side;
// the cue ball bounces back a little, the follow takes it forward again into the cushion, it runs down to the bottom long
// cushion, up to the top long cushion and on to red 2.
const {P}=require('./calib.cjs');const DT=1/480,R=32.75,D=65.5,W=2448,H=1224;
function shot(cfg,opt){const {off=6,power=60,a=0,b=2,cx=1100}=opt;const red1={x:W-R-.01,y:612},cue={x:cx,y:612+off},red2={x:1581,y:141};
  const e=new P([cue,red1,red2,{x:300,y:1100}],cfg);e.record=()=>{};e.launch(0,0,P.speedOf(power),{a:a*P.TIP,b:b*P.TIP});
  let n=0,hit=false,hx=0,back=0,fwdAgain=false,minx=1e9;const path=[];
  while(e.moving()&&n++<400000){e.step(DT);const c=e.balls[0];if(!hit&&e.ballHits){hit=true;hx=c.x;}if(hit&&e.cushionHits===0+e.events.filter(v=>v.type==='wall'&&v.i===1).length&&e.events.filter(v=>v.type==='wall'&&v.i===0).length===0){minx=Math.min(minx,c.x);}}
  const ev=e.events.filter(v=>v.i===0||v.j===0).map(v=>v.type==='ball'?'B'+(v.i===0?v.j:v.i):(v.axis==='x'?(v.side>0?'R':'L'):(v.side>0?'Bot':'Top')));
  return {seq:ev.join(' '),bounced_back_mm:Math.round(hx-minx)};}
module.exports={shot};
if(require.main===module){const base={...P.DEFAULTS,ballRestitution:.93};
  for(const [name,lim,pinch] of [['4.7 (no squeeze rule, follow dropped after 3.5 points)',null,1],['4.8 squeeze rule only',null,.34],['4.8 squeeze rule + follow kept at the hit','reset',.34]]){
    console.log('==',name);
    for(const power of [40,60,80]) for(const b of [0,1,2]) {const r=shot(base,{power,b,a:-1.5,off:6,legacy:lim});console.log(`  power ${power}% follow ${b} tip, left 1.5: back ${r.bounced_back_mm} mm | ${r.seq}`);}
    break;}
}
