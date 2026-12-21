// Separation angle: how far the cue ball's path turns away from its line after a half-ball hit, centre tip
// (0 = straight through, 60 = along the tangent line of a half-ball hit, about 34 = a naturally rolling ball).
const fs=require('fs'),vm=require('vm');
function load(f){const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync(f,'utf8'),ctx);return ctx.CaromSpinPhysics;}
function sep(P,speed,thick,back,tipB,W=2840,H=1420,D=61.5){const off=(1-thick)*D,ob={x:W*.62,y:H*.3},cue={x:ob.x-back,y:ob.y+off};
  const e=new P([cue,ob],{...P.DEFAULTS,ballRestitution:.93});e.width=W;e.height=H;e.radius=D/2;e.record=()=>{};e.launch(0,0,speed,{a:0,b:tipB*6/(D/2)});
  let n=0,hx=null,hy=null;while(e.moving()&&n++<200000){e.step(1/960);const c=e.balls[0];if(hx===null){if(e.ballHits){hx=c.x;hy=c.y;}continue;}
    if(e.cushionHits||e.ballHits>1||Math.hypot(c.x-hx,c.y-hy)>=600)return Math.round(Math.atan2(c.y-hy,c.x-hx)*180/Math.PI);}   // direction from the hit to where the ball is 600 mm on (the curve included)
  const c=e.balls[0];return hx===null?null:Math.round(Math.atan2(c.y-hy,c.x-hx)*180/Math.PI);}
module.exports={load,sep};
if(require.main===module){const N=load('/home/claude/src/spin-engine.js'),O=load('/home/claude/src/spin-engine.v49.bak');
  const thick=+(process.argv[2]||.5);
  console.log('thickness',thick,'| rows: speed mm/s | columns: distance to the ball 400 / 800 / 1200 / 1600 / 2000 mm');
  for(const v of [2000,3000,3900,4700]) console.log(' ',v,'mm/s | 4.9:',[400,800,1200,1600,2000].map(b=>sep(O,v,thick,b,0)).join(' '),'| new:',[400,800,1200,1600,2000].map(b=>sep(N,v,thick,b,0)).join(' '));
  console.log('new, by tip at 3900 mm/s, 1200 mm: draw 2',sep(N,3900,thick,1200,-2),'| draw 1',sep(N,3900,thick,1200,-1),'| centre',sep(N,3900,thick,1200,0),'| follow 1',sep(N,3900,thick,1200,1),'| follow 2',sep(N,3900,thick,1200,2));
}
