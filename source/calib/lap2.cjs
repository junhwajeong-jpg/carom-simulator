// Laps at a given power, thickness and distance to the first ball, on either table; and a cue ball alone.
const fs=require('fs'),vm=require('vm');const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync('/home/claude/src/spin-engine.js','utf8'),ctx);const P=ctx.CaromSpinPhysics;const DT=1/240;
const T={mid:[2448,1224,65.5],big:[2840,1420,61.5]};
function mk(t,pos,cfg){const [W,H,D]=T[t];const e=new P(pos,cfg);e.width=W;e.height=H;e.radius=D/2;e.record=()=>{};return e;}
function laps(t,cfg,power,thick,back=450,tipB=0){const [W,H,D]=T[t],R=D/2,V=P.speedOf(power),counts=[];
  for(let k=0;k<36;k++){const th=(k*10+5)*Math.PI/180,sgn=k%2?1:-1,dx=Math.cos(th),dy=Math.sin(th);const ob={x:W/2+(((k*37)%11)-5)*60,y:H/2+(((k*53)%7)-3)*50},off=(1-thick)*D*sgn;
    const cue={x:ob.x-dx*back-dy*off,y:ob.y-dy*back+dx*off};if(cue.x<R+5||cue.x>W-R-5||cue.y<R+5||cue.y>H-R-5)continue;
    const e=mk(t,[cue,ob],cfg);e.launch(0,Math.atan2(-dy,dx)*180/Math.PI,V,{a:0,b:tipB*6/R});let n=0;while(e.moving()&&n++<80000)e.step(DT);
    const f=e.events.findIndex(v=>v.type==='ball');if(f<0||e.events.slice(0,f).length)continue;if(e.events.slice(f+1).some(v=>v.type==='ball'))continue;counts.push(e.events.slice(f).filter(v=>v.type==='wall'&&v.i===0).length);}
  return counts.length?+(counts.reduce((s,v)=>s+v,0)/counts.length/4).toFixed(2):null;}
function free(t,cfg,power){const [W,H,D]=T[t];const c=[];for(let k=0;k<24;k++){const e=mk(t,[{x:W*(.2+.6*((k*7)%10)/10),y:H*(.25+.5*((k*3)%7)/7)}],cfg);e.launch(0,k*15+7,P.speedOf(power),{a:0,b:0});let n=0;while(e.moving()&&n++<80000)e.step(DT);c.push(e.cushionHits);}return +(c.reduce((s,v)=>s+v,0)/c.length/4).toFixed(2);}
// separation angle of the cue ball right after the hit settles (direction of travel 400 mm after contact), half-ball, centre tip
function sep(t,cfg,power,thick,back,tipB=0){const [W,H,D]=T[t],off=(1-thick)*D;const ob={x:W*.6,y:H*.5},cue={x:ob.x-back,y:ob.y+off};if(cue.x<D)return null;
  const e=mk(t,[cue,ob],cfg);e.launch(0,0,P.speedOf(power),{a:0,b:tipB*6/(D/2)});let n=0,hx=null,hy=null;while(e.moving()&&n++<80000){e.step(1/960);const c=e.balls[0];if(hx===null){if(e.ballHits){hx=c.x;hy=c.y;}continue;}if(e.cushionHits||Math.hypot(c.x-hx,c.y-hy)>=350)return +(Math.atan2(c.vy,c.vx)*180/Math.PI).toFixed(1);}
  const c=e.balls[0];return hx===null?null:+(Math.atan2(c.y-hy,c.x-hx)*180/Math.PI).toFixed(1);}
module.exports={P,laps,free,sep,T,mk};
if(require.main===module){const cfg={...P.DEFAULTS,ballRestitution:.93};const args=process.argv.slice(2);
  if(args[0])P.SKID_AT_LIMIT=args[0]==='1';if(args[1]){P.FADE=+args[1];P.FADE_FROM=+(args[2]||3000);}if(args[3])cfg.cushionRestitution=+args[3];if(args[4])P.MAX_SPEED=+args[4];
  console.log('SKID_AT_LIMIT',P.SKID_AT_LIMIT,'FADE',P.FADE,'from',P.FADE_FROM,'ec',cfg.cushionRestitution,'vmax',P.MAX_SPEED);
  for(const t of ['mid','big']) for(const power of [100,70,50,30]){
    console.log(t,'power',power,'| laps 450mm: 1/2',laps(t,cfg,power,.5),'1/3',laps(t,cfg,power,1/3),'.22',laps(t,cfg,power,.22),'1/12',laps(t,cfg,power,1/12),'| 1500mm: 1/3',laps(t,cfg,power,1/3,1500),'.22',laps(t,cfg,power,.22,1500),'1/12',laps(t,cfg,power,1/12,1500),'| free',free(t,cfg,power));}
}
