// 500 random layouts/shots: the preview points must lie on the cue ball's real path, in order,
// and must be exactly its 1st and 2nd collisions (or its resting point).
const fs=require('fs'),vm=require('vm');const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync('/home/claude/build/engine.js','utf8'),ctx);
const P=ctx.CaromPhysics,DT=1/240,R=32.75;let seed=20261125;const rnd=()=>(seed=(seed*1664525+1013904223)>>>0)/4294967296;
function layout(){const b=[];while(b.length<4){const p={x:R+rnd()*(2448-2*R),y:R+rnd()*(1224-2*R)};if(b.every(o=>Math.hypot(o.x-p.x,o.y-p.y)>=65.5))b.push(p);}return b;}
function predict(pos,c,angle,power,cfg){const sim=new P(pos,{...cfg}),hits=[];const pair=sim.resolvePair,wall=sim.resolveWall;
 sim.resolvePair=function(i,j){const ok=pair.call(this,i,j);if(ok&&(i===c||j===c)&&hits.length<2)hits.push({kind:'ball',x:this.balls[c].x,y:this.balls[c].y,t:this.time});return ok;};
 sim.resolveWall=function(e){const ok=wall.call(this,e);if(ok&&e.i===c&&hits.length<2)hits.push({kind:'wall',x:this.balls[c].x,y:this.balls[c].y,t:this.time});return ok;};
 sim.launch(c,angle,150+35*power);let g=0;while(sim.moving()&&hits.length<2&&g++<9600)sim.step(DT);
 const pts=[...hits];if(hits.length<2)pts.push({kind:'stop',x:sim.balls[c].x,y:sim.balls[c].y});return pts;}
let bad=0,kinds={ball:0,wall:0,stop:0},maxErr=0;
for(let n=0;n<500;n++){const pos=layout(),c=rnd()<.5?0:3,angle=Math.round(rnd()*36000)/100,power=1+Math.floor(rnd()*100),cfg={ballRestitution:.85+rnd()*.15,cushionRestitution:.5+rnd()*.5,friction:.003+rnd()*.037};
 const pts=predict(pos,c,angle,power,cfg);
 const e=new P(pos,{...cfg});e.launch(c,angle,150+35*power);while(e.moving())e.step(DT);
 const cueEvents=e.events.filter(v=>v.type==='ball'?(v.i===c||v.j===c):v.i===c);
 const tr=e.trails[c];let idx=0,ok=true;
 pts.forEach((p,k)=>{kinds[p.kind]++;
   if(p.kind==='stop'){const last=e.balls[c];const d=Math.hypot(last.x-p.x,last.y-p.y);if(cueEvents.length>k){ok=false;}else{maxErr=Math.max(maxErr,d);if(d>1e-6)ok=false;}return;}
   // collision k must be the k-th cue event of the real run (same kind, same time) and a vertex of the real trail
   const ev=cueEvents[k];if(!ev||(ev.type==='ball')!==(p.kind==='ball')||Math.abs(ev.time-p.t)>1e-9){ok=false;return;}
   let found=-1;for(let i=idx;i<tr.length;i++){const d=Math.hypot(tr[i].x-p.x,tr[i].y-p.y);if(d<1e-6){found=i;maxErr=Math.max(maxErr,d);break;}}
   if(found<0)ok=false;else idx=found;});
 if(!ok)bad++;}
console.log(JSON.stringify({shots:500,mismatch:bad,maxErr_mm:maxErr,pointKinds:kinds}));
