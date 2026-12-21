// Path of the cue ball after a hit: direction from the hit point to where it is 300 / 600 / 1200 mm on, by engine rule.
const {load}=require('./sep.cjs');
function path(P,cfg,speed,thick,back,tipB,W=2840,H=1420,D=61.5){const off=(1-thick)*D,ob={x:W*.45,y:H*.2},cue={x:ob.x-back,y:ob.y+off};
  const e=new P([cue,ob],{...P.DEFAULTS,ballRestitution:.93,...cfg});e.width=W*3;e.height=H*3;e.radius=D/2;e.record=()=>{};
  e.balls[0].x+=W;e.balls[0].y+=H;e.balls[1].x+=W;e.balls[1].y+=H;   // far from every cushion
  e.launch(0,0,speed,{a:0,b:tipB*6/(D/2)});
  let n=0,hx=null,hy=null,out=[],marks=[300,600,1200];while(e.moving()&&n++<400000){e.step(1/960);const c=e.balls[0];if(hx===null){if(e.ballHits){hx=c.x;hy=c.y;}continue;}
    while(marks.length&&Math.hypot(c.x-hx,c.y-hy)>=marks[0]){out.push(Math.round(Math.atan2(c.y-hy,c.x-hx)*180/Math.PI));marks.shift();}}
  while(out.length<3)out.push('-');return out.join('/');}
if(require.main===module){const N=load('/home/claude/src/spin-engine.js'),O=load('/home/claude/src/spin-engine.v49.bak');
  for(const thick of [.5,.33]){console.log('thickness',thick,'(tangent line',Math.round(Math.acos(1-thick)*180/Math.PI)+' deg) — angle at 300/600/1200 mm after the hit');
  for(const v of [2000,3100,3900,4700]) for(const back of [600,1300,2000]) console.log('  ',v,'mm/s, ball',back,'mm away | 4.9:',path(O,{},v,thick,back,0),'| new:',path(N,{},v,thick,back,0),'| no slide limit (real sliding):',path(O,{slideLimit:1e9},v,thick,back,0));}}
module.exports={path};
