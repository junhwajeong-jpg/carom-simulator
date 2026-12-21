# 3.0: lines for every face, "hurry" at 20 s, siren with a see-through 5..1 count that lets touches through
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site15'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8841), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
F = "()=>[__carom.face,__carom.say,__carom.siren]"
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = pg.evaluate
    pg.goto('http://localhost:8841/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose'))
    res['version'] = [S("()=>document.getElementById('verTag').textContent"), S("()=>document.getElementById('appVersion').textContent")]
    EXP = "()=>{const ev=__carom.engine.events,c=__carom.lastShot.cue;let foul=false;const h=[];for(const e of ev){if(e.type!=='ball'||(e.i!==c&&e.j!==c))continue;const o=e.i===c?e.j:e.i;if(o===3-c)foul=true;else if(!h.includes(o))h.push(o)}return !foul&&h.length===2?'score':'fail'}"
    seen = {}
    for a in range(0, 360, 3):
        S("()=>{document.getElementById('restore').disabled||document.getElementById('restore').click();__carom.setAim(ANG,60);__carom.shoot();__carom.finishNow()}".replace('ANG', str(a))); pg.wait_for_timeout(20)
        k = S(EXP); f = S(F); assert f[0] == k, (a, k, f); seen[k] = f[1]
        if len(seen) == 2: break
    res['free_lines'] = seen
    S("()=>__carom.setClock(299)"); pg.wait_for_timeout(3600); S("()=>__carom.setClock(299.5)"); pg.wait_for_timeout(1200); res['smoke'] = S(F)[:2]
    # 40-second limit
    S("()=>__carom.startDuel(10,10,0,true,2,true,40)"); pg.wait_for_timeout(400); res['start'] = S(F)
    pg.wait_for_timeout(1500); res['quiet_before_20'] = [S("()=>__carom.turnLeft"), S(F)[0], S(F)[2]]
    S("()=>__carom.rush(20400)"); pg.wait_for_timeout(900); res['at_20'] = [S("()=>__carom.turnLeft")] + S(F); pg.screenshot(path='/home/claude/tests/d0_hurry20.png')
    S("()=>__carom.rush(5300)"); pg.wait_for_timeout(700); res['at_5'] = [S("()=>__carom.turnLeft")] + S(F)
    res['siren_css'] = S("()=>{const s=document.getElementById('siren'),n=document.getElementById('sirenNum'),r=n.getBoundingClientRect(),cs=getComputedStyle(s),cn=getComputedStyle(n);return {pe:cs.pointerEvents,anim:cs.animationName,cover:[Math.round(s.getBoundingClientRect().width),Math.round(s.getBoundingClientRect().height),innerWidth,innerHeight],centre:[Math.round(r.left+r.width/2),Math.round(r.top+r.height/2)],alpha:cn.color,font:cn.fontSize}}")
    pg.screenshot(path='/home/claude/tests/d1_siren.png')
    # controls still work under the siren: +1 button and the power button
    a0 = S("()=>[__carom.angle,__carom.power]"); pg.click('#aimL'); pg.click('#powerPlus'); pg.wait_for_timeout(80); res['touch_through'] = [a0, S("()=>[__carom.angle,__carom.power]")]
    nums = []
    for _ in range(9):
        pg.wait_for_timeout(500); n = S("()=>__carom.siren")
        if not nums or nums[-1] != n[0]: nums.append(n[0])
    res['count'] = nums
    pg.wait_for_timeout(700); res['after_timeout'] = [S("()=>__carom.duel.turn"), S("()=>__carom.duel.last")] + S(F) + [S("()=>__carom.turnLeft")]
    # shooting inside the last five seconds turns it off at once
    S("()=>__carom.rush(4300)"); pg.wait_for_timeout(600); on = S("()=>__carom.siren"); S("()=>{__carom.setAim(200,50);__carom.shoot()}"); pg.wait_for_timeout(100); res['shot_ends_siren'] = [on, S("()=>__carom.siren"), S("()=>__carom.state")]; S("()=>__carom.finishNow()"); pg.wait_for_timeout(100)
    S("()=>__carom.exitDuel()")
    # 20-second limit: hurry at 10; 10-second limit: siren only
    S("()=>__carom.startDuel(30,30,0,true,2,false,20)"); pg.wait_for_timeout(1500); r = [S(F)[0]]; S("()=>__carom.rush(10300)"); pg.wait_for_timeout(800); r += S(F)[:2]; res['limit20_hurry_at_10'] = r; S("()=>__carom.exitDuel()")
    S("()=>__carom.startDuel(30,30,0,true,2,false,10)"); pg.wait_for_timeout(3200); r = [S("()=>__carom.turnLeft"), S(F)[0]]; S("()=>__carom.rush(4400)"); pg.wait_for_timeout(700); r += S(F); res['limit10'] = r
    S("()=>__carom.exitDuel()"); pg.wait_for_timeout(300); res['exit_clears'] = S(F)
    # images
    res['images'] = S("()=>Promise.all(['idle','score','fail','smoke','win','hurry','stop','sleep','winner'].map(k=>new Promise(r=>{const i=new Image();i.onload=()=>r([k,i.naturalWidth,i.naturalHeight]);i.onerror=()=>r([k,0,0]);i.src=__carom.faces?__carom.faces[k]:''}))).catch(e=>String(e))") if S("()=>!!__carom.faces") else 'no hook'
    # ceremony with the new picture fits the table area
    S("()=>__carom.startDuel(1,1,0,true,2,true,0)"); pg.wait_for_timeout(200)
    S(r'''()=>{const c=__carom,pos=c.engine.balls.map(b=>({x:b.x,y:b.y,off:b.off}));for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(0,a,CaromSpinPhysics.speedOf(p),{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);let cush=0;const hit=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===0&&hit.length<2)cush++;continue}if(ev.i!==0&&ev.j!==0)continue;const o=ev.i===0?ev.j:ev.i;if(!hit.includes(o))hit.push(o)}if(hit.length===2&&cush>=3){c.setAim(a,p);c.shoot();c.finishNow();return}}}''')
    pg.wait_for_timeout(900); pg.screenshot(path='/home/claude/tests/d2_cheer.png')
    res['cheer'] = S("()=>{const s=document.getElementById('stage').getBoundingClientRect(),b=document.querySelector('.cheerbox').getBoundingClientRect(),i=document.getElementById('cheerImg');return [__carom.duel.over,!document.getElementById('cheer').hidden,i.naturalWidth,Math.round(i.getBoundingClientRect().width),Math.round(i.getBoundingClientRect().height),b.top>=s.top&&b.bottom<=s.bottom,__carom.face]}")
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
