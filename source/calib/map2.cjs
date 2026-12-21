const {P,T,mk}=require('./lap2.cjs');const cfg={...P.DEFAULTS,ballRestitution:.93};const DT=1/240;
function mean(t,power,thick){const [W,H,D]=T[t],R=D/2,out=[];
  for(const hx of [.3,.34,.38,.42,.46]) for(const hy of [.28,.32,.36,.4,.44]) for(const ang of [182,184,185.63,187,189]){
    const a=ang*Math.PI/180,dx=Math.cos(a),dy=-Math.sin(a),hit={x:W*hx,y:H*hy},off=-(1-thick)*D,back=W*.37;
    const ob={x:hit.x+dx*Math.sqrt(D*D-off*off)-dy*off,y:hit.y+dy*Math.sqrt(D*D-off*off)+dx*off},cue={x:hit.x-dx*back,y:hit.y-dy*back};
    const e=mk(t,[cue,ob],cfg);e.launch(0,ang,P.speedOf(power),{a:0,b:0});let n=0;while(e.moving()&&n++<100000)e.step(DT);
    if(e.events.findIndex(v=>v.type==='ball')!==0||e.events.slice(1).some(v=>v.type==='ball'&&(v.i===0||v.j===0)))continue;out.push(e.events.filter(v=>v.type==='wall'&&v.i===0).length);}
  return (out.reduce((s,v)=>s+v,0)/out.length).toFixed(1);}
module.exports={mean};
if(require.main===module) for(const top of process.argv.slice(2).map(Number)){P.MAX_SPEED=top;console.log('top',top,['mid','big'].map(t=>t+' 100%: .15 '+mean(t,100,.15)+' | .22 '+mean(t,100,.22)+' | 1/3 '+mean(t,100,1/3)+' | .45 '+mean(t,100,.45)).join('  ||  '));}
