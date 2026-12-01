// Reference: the web version's own loop (engine.step(1/240) until rest), in Node.
const fs=require('fs'),vm=require('vm');
const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),ctx);
const meta=[{x:612,y:612},{x:1836,y:612},{x:1224,y:360},{x:1224,y:864}];
const shots=JSON.parse(process.argv[3]);
const out=shots.map(s=>{const e=new ctx.CaromPhysics(s.positions||meta,s.config||{});e.launch(s.cue,s.angle,150+35*s.power);
 let n=0;while(e.moving()){e.step(1/240);n++;} return {final:e.balls.map(b=>[b.x,b.y]),time:e.time,ballHits:e.ballHits,cushionHits:e.cushionHits,trail:e.trails[s.cue]};});
console.log(JSON.stringify(out));
