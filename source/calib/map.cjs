const {P}=require('./lap2.cjs');const {fam}=require('./round.cjs');const cfg={...P.DEFAULTS,ballRestitution:.93};
const top=+(process.argv[2]||4700);P.MAX_SPEED=top;
console.log('top',top,'| speed at 20/30/50/70/100 %:',[20,30,50,70,100].map(p=>Math.round(P.speedOf(p))).join(' '),'(was',[20,30,50,70,100].map(p=>Math.round(150+72.5*p)).join(' ')+')');
for(const t of ['mid','big']) for(const power of [100,85,70,50,30]) console.log(' ',t,power+'%','| .15:',fam(t,cfg,power,.15),'| .22:',fam(t,cfg,power,.22),'| 1/3:',fam(t,cfg,power,1/3),'| .45:',fam(t,cfg,power,.45),'| .6:',fam(t,cfg,power,.6));
