// "Round the table" shots like the one in the user's screenshot: the cue ball comes along the table, clips a ball at a given
// thickness and goes round. Cushions the cue ball makes after the hit, by thickness (median and range over a family of positions).
const {P,T,mk}=require('./lap2.cjs');const DT=1/240;
function fam(t,cfg,power,thick,tipB=0){const [W,H,D]=T[t],R=D/2,out=[];
  for(const hx of [.34,.4,.46]) for(const hy of [.3,.35,.42]) for(const side of [-1]) for(const ang of [183,185.63,188]){
    const a=ang*Math.PI/180,dx=Math.cos(a),dy=-Math.sin(a),hit={x:W*hx,y:H*hy},off=(1-thick)*D*side,back=W*.37;
    const ob={x:hit.x+dx*Math.sqrt(D*D-off*off)-dy*off,y:hit.y+dy*Math.sqrt(D*D-off*off)+dx*off},cue={x:hit.x-dx*back,y:hit.y-dy*back};
    const e=mk(t,[cue,ob],cfg);e.launch(0,ang,P.speedOf(power),{a:0,b:tipB*6/R});let n=0;while(e.moving()&&n++<100000)e.step(DT);
    const f=e.events.findIndex(v=>v.type==='ball');if(f!==0||e.events.slice(1).some(v=>v.type==='ball'&&(v.i===0||v.j===0)))continue;
    out.push(e.events.filter(v=>v.type==='wall'&&v.i===0).length);}
  out.sort((a,b)=>a-b);return out.length?`${out[out.length>>1]} (${out[0]}-${out[out.length-1]}, n${out.length})`:'-';}
module.exports={fam};
if(require.main===module){const cfg={...P.DEFAULTS,ballRestitution:.93};const a=process.argv.slice(2);
  if(a[0])P.SKID_AT_LIMIT=a[0]==='1';if(a[1]){P.FADE=+a[1];P.FADE_FROM=+(a[2]||3000);}if(a[3])cfg.cushionRestitution=+a[3];if(a[4])P.MAX_SPEED=+a[4];if(a[5])cfg.rollFriction=+a[5];
  console.log('SKID',P.SKID_AT_LIMIT,'FADE',P.FADE,P.FADE_FROM,'ec',cfg.cushionRestitution,'vmax',P.MAX_SPEED,'roll',cfg.rollFriction);
  for(const t of ['mid','big']) for(const power of [100,70,50]) console.log(' ',t,power+'%','| thick .15:',fam(t,cfg,power,.15),'| .22:',fam(t,cfg,power,.22),'| 1/3:',fam(t,cfg,power,1/3),'| .45:',fam(t,cfg,power,.45),'| .6:',fam(t,cfg,power,.6));}
