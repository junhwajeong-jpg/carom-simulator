// Theory checks for the spin engine: results that follow from the model itself.
const fs=require('fs'),vm=require('vm');const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync(require('path').join(__dirname,'..','src','spin-engine.js'),'utf8'),ctx);
const P=ctx.CaromSpinPhysics,DT=1/240,R=32.75;
const run=(pos,cue,ang,v,tip,cfg,until)=>{const e=new P(pos,cfg||{});e.launch(cue,ang,v,tip||{a:0,b:0});let n=0,maxUp=0,E=e.energy();while(e.moving()&&n++<60000){e.step(DT);const E2=e.energy();maxUp=Math.max(maxUp,E2-E);E=E2;if(until&&until(e))break;}return{e,maxUp};};
const far=[{x:300,y:612},{x:2300,y:100},{x:2300,y:1100},{x:2300,y:300}];
const out={};
// 1. centre-ball hit: sliding ends at 5/7 of the launch speed
{const e=new P(far,{rollFriction:0});e.launch(0,0,2000,{a:0,b:0});for(let i=0;i<240;i++)e.step(DT);out.stun_to_roll_ratio=+(Math.hypot(e.balls[0].vx,e.balls[0].vy)/2000).toFixed(4);} 
// 2. natural-roll tip (0.4R above centre) starts rolling at once: speed unchanged without rolling loss
{const e=new P(far,{rollFriction:0});e.launch(0,0,2000,{a:0,b:.4});for(let i=0;i<120;i++)e.step(DT);out.natural_roll_ratio=+(e.balls[0].vx/2000).toFixed(4);} 
// 3. straight-on shots at a ball 400 mm away: stun (hit while still sliding, no spin) stops; follow goes forward; draw comes back
const line=[{x:600,y:612},{x:1000+65.5,y:612},{x:2300,y:100},{x:2300,y:1100}];
for(const [name,b] of [['draw_2tip',-2*P.TIP],['draw_1tip',-P.TIP],['centre',0],['follow_1tip',P.TIP],['follow_2tip',2*P.TIP]]){const e=new P([line[0],line[1]],{});e.launch(0,0,3000,{a:0,b});let n=0,far=600,E=e.energy(),up=0;const hitX=1000;while(e.moving()&&n++<40000){e.step(DT);const E2=e.energy();up=Math.max(up,E2-E);E=E2;if(e.ballHits>1||(e.ballHits&&e.events.some(v=>v.type==='wall'&&v.i===0)))break;if(e.ballHits&&Math.hypot(e.balls[0].vx,e.balls[0].vy)<1&&Math.hypot(e.balls[0].sx,e.balls[0].sy)<2)break;}out[name+'_cue_travel_after_hit_mm']=+(e.balls[0].x-hitX).toFixed(0)+(e.events.some(v=>v.type==='wall'&&v.i===0)?' (reached a cushion)':'');out[name+'_energy_gain']=+up.toFixed(6);} 
// 4. half-ball hit with a rolling cue ball: final deflection angle of the cue ball (theory: about 34 degrees for e=1)
{const pos=[{x:400,y:612},{x:1400,y:612-32.75},{x:2300,y:100},{x:2300,y:1100}];const e=new P(pos,{ballRestitution:1,rollFriction:0});e.launch(0,0,1500,{a:0,b:.4});let hit=false,n=0;while(n++<2000){e.step(DT);if(e.ballHits&&!hit){hit=true;}if(hit&&Math.hypot(e.balls[0].vx+e.balls[0].sx,e.balls[0].vy+e.balls[0].sy)<1)break;}out.half_ball_rolling_deflection_deg=+(Math.abs(Math.atan2(e.balls[0].vy,e.balls[0].vx))*180/Math.PI).toFixed(1);} 
// 5. stun shot at a cut angle: cue leaves along the tangent line (90 degrees from the object ball)
{const pos=[{x:1000,y:612},{x:1000+65.5*Math.cos(Math.PI/6)+.001,y:612-65.5*Math.sin(Math.PI/6)},{x:2300,y:100},{x:2300,y:1100}];const e=new P(pos,{ballRestitution:1});e.launch(0,0,2000,{a:0,b:0});e.step(DT);const c=e.balls[0],o=e.balls[1];out.stun_separation_deg=+(Math.abs(Math.atan2(c.vy,c.vx)-Math.atan2(o.vy,o.vx))*180/Math.PI).toFixed(2);} 
// 6. cushion: energy never increases, ball always leaves; mirror symmetry of left/right english
{let worst=0,stuck=0;for(let k=0;k<4000;k++){const e=new P(far,{});const b=e.balls[0];b.x=2448-R-1e-6;b.y=300+Math.random()*600;const sp=200+Math.random()*4000,th=(Math.random()-.5)*2.8;b.vx=sp*Math.cos(th);b.vy=sp*Math.sin(th);b.sx=(Math.random()-.5)*3*sp;b.sy=(Math.random()-.5)*3*sp;b.wz=(Math.random()-.5)*2*150;const E=e.energy();e.resolveWall({type:'wall',i:0,axis:'x',side:1});worst=Math.max(worst,(e.energy()-E)/E);if(b.vx>=0)stuck++;}out.cushion_max_relative_energy_gain=+worst.toExponential(2);out.cushion_not_leaving=stuck;}
{const f=a=>{const e=new P(far,{});e.launch(0,0,2500,{a,b:0});let n=0;while(e.cushionHits<1&&n++<4000)e.step(DT);return [+e.balls[0].vx.toFixed(3),+e.balls[0].vy.toFixed(3)];};out.right_english=f(.3);out.left_english=f(-.3);} 
console.log(JSON.stringify(out,null,1));
