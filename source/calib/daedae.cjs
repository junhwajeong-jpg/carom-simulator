// Same cloth, cushions and ball physics in real millimetres, on the large table (2840 x 1420, ball 61.5 mm)
const fs=require('fs'),vm=require('vm');const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync('/home/claude/src/spin-engine.js','utf8'),ctx);const P=ctx.CaromSpinPhysics;const DT=1/480;
function sized(Wt,Ht,Dt){const C=class extends P{constructor(pos,cfg){super(pos,cfg);this.width=Wt;this.height=Ht;this.radius=Dt/2;}};C.TIP=6/(Dt/2);C.MAX_SPEED=P.MAX_SPEED;C.PINCH=P.PINCH;C.PINCH_GAP=P.PINCH_GAP;C.DEFAULTS=P.DEFAULTS;return C;}
function laps(Pc,Wt,Ht,Dt,cfg,V,thick){const R=Dt/2,counts=[];
  for(let k=0;k<36;k++){const th=(k*10+5)*Math.PI/180,sgn=k%2?1:-1,dx=Math.cos(th),dy=Math.sin(th);const ob={x:Wt/2+(((k*37)%11)-5)*60,y:Ht/2+(((k*53)%7)-3)*50},off=(1-thick)*Dt*sgn,back=450;
    const cue={x:ob.x-dx*back-dy*off,y:ob.y-dy*back+dx*off};if(cue.x<R+5||cue.x>Wt-R-5||cue.y<R+5||cue.y>Ht-R-5)continue;
    const e=new Pc([cue,ob],cfg);e.record=()=>{};e.launch(0,Math.atan2(-dy,dx)*180/Math.PI,V,{a:0,b:0});let n=0;while(e.moving()&&n++<80000)e.step(DT);
    if(!e.events.some(v=>v.type==='ball'))continue;const f=e.events.findIndex(v=>v.type==='ball');if(e.events.slice(f+1).some(v=>v.type==='ball'))continue;counts.push(e.events.slice(f).filter(v=>v.type==='wall'&&v.i===0).length);}
  const a=counts.reduce((s,v)=>s+v,0)/counts.length;return {n:counts.length,cushions:+a.toFixed(2),laps:+(a/4).toFixed(2)};}
const cfg={...P.DEFAULTS,ballRestitution:.93};
for(const [name,Wt,Ht,Dt] of [['middle table 2448x1224, ball 65.5',2448,1224,65.5],['large table 2840x1420, ball 61.5',2840,1420,61.5]]){const Pc=sized(Wt,Ht,Dt);
  console.log(name,'| 1/3 full power:',JSON.stringify(laps(Pc,Wt,Ht,Dt,cfg,7400,1/3)),'| 1/2:',JSON.stringify(laps(Pc,Wt,Ht,Dt,cfg,7400,1/2)),'| very thin:',JSON.stringify(laps(Pc,Wt,Ht,Dt,cfg,7400,1/12)));}
