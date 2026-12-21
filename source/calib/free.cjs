// A cue ball alone at full power: how many cushions and how far, on both tables and both engines.
const fs=require('fs'),vm=require('vm');const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync('/home/claude/src/spin-engine.js','utf8'),ctx);const P=ctx.CaromSpinPhysics;
const DT=1/240;
function run(Wt,Ht,Dt,cfg,ang,power,start,tip={a:0,b:0}){const e=new P([start],cfg);e.width=Wt;e.height=Ht;e.radius=Dt/2;e.record=()=>{};e.launch(0,ang,150+(P.MAX_SPEED-150)*power/100,tip);let n=0;while(e.moving()&&n++<200000)e.step(DT);return {cushions:e.cushionHits,dist_m:+(e.distance[0]/1000).toFixed(1),time:+e.time.toFixed(1)};}
module.exports={P,run};
if(require.main===module){const cfg={...P.DEFAULTS,ballRestitution:.93};
 for(const [name,Wt,Ht,Dt] of [['mid',2448,1224,65.5],['big',2840,1420,61.5]]){
  for(const power of [100,70,50]){const rs=[];for(const ang of [185.63,30,45,60,20,75,10,5]) rs.push(run(Wt,Ht,Dt,cfg,ang,power,{x:Wt*.82,y:Ht*.3}));
   console.log(name,'power',power,'| cushions by angle [185.63,30,45,60,20,75,10,5]:',rs.map(r=>r.cushions).join(' '),'| dist m:',rs.map(r=>r.dist_m).join(' '),'| time s:',rs.map(r=>r.time).join(' '));}}
}
