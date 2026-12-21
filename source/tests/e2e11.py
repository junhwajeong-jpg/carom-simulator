# 2.7: attendant faces, game clock and fee, turn limit, three-cushion-only scoring, winner ceremony
import json, shutil, threading, http.server, functools, pathlib, time
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site11'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8801), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
S = lambda pg, expr: pg.evaluate(expr)
FIND = r'''()=>{window.__find=(wants,free)=>{const c=__carom,d=c.duel,three=d&&d.three,me=d?d.p[d.turn].ball:0,opp=d?d.p[1-d.turn].ball:3,pos=c.engine.balls.map(b=>({x:b.x,y:b.y,off:b.off}));
 for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new (c.kind==='spin'?CaromSpinPhysics:CaromPhysics)(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,c.kind==='spin'?CaromSpinPhysics.speedOf(p):150+(7400-150)*p/100,{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);
  let foul=false,cush=0;const hit=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===me&&hit.length<2)cush++;continue}if(ev.i!==me&&ev.j!==me)continue;const o=ev.i===me?ev.j:ev.i;if(o===opp&&!three)foul=true;else if(!hit.includes(o))hit.push(o)}
  const k=foul?'foul':hit.length===0?'miss':hit.length===1?'one':cush>=3?'three':'two';if(wants.includes(k))return [a,p,k]}return null}}'''
D = "()=>{const d=__carom.duel;return d&&{turn:d.turn,over:d.over,winner:d.winner,s:d.p.map(p=>p.score),c:d.p.map(p=>p.cush),f:d.p.map(p=>p.fouls),tg:d.p.map(p=>p.target),run:d.p.map(p=>p.run),three:d.three,limit:d.limit,last:d.last}}"
def shot(pg, wants):
    f = S(pg, f"()=>__find({json.dumps(wants)})"); assert f, ('no shot', wants)
    S(pg, f"()=>{{__carom.setAim({f[0]},{f[1]});__carom.shoot();__carom.finishNow()}}"); pg.wait_for_timeout(60); return f[2]
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://localhost:8801/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose')); S(pg, FIND)
    # --- right rail: face, clock, power inside the bar
    res['rail'] = S(pg, "()=>{const r=id=>{const q=document.getElementById(id).getBoundingClientRect();return [Math.round(q.left),Math.round(q.top),Math.round(q.width),Math.round(q.height)]};const pv=document.getElementById('powerValue'),tr=document.getElementById('powerTrack').getBoundingClientRect(),q=pv.getBoundingClientRect();return {face:r('face'),loaded:document.getElementById('face').naturalWidth,clock:[document.getElementById('gameTime').textContent,document.getElementById('gameFee').textContent],power:pv.textContent,powerInBar:q.top>=tr.top&&q.bottom<=tr.bottom&&q.left>=tr.left&&q.right<=tr.right,track:r('powerTrack'),shoot:r('shoot'),speedGone:!document.getElementById('launchSpeed'),label:!document.querySelector('.pinfo')}}")
    res['face0'] = S(pg, "()=>__carom.face"); pg.screenshot(path='/home/claude/tests/a0_free.png')
    # --- free practice faces
    EXP = "()=>{const ev=__carom.engine.events,c=__carom.lastShot.cue;let foul=false;const h=[];for(const e of ev){if(e.type!=='ball'||(e.i!==c&&e.j!==c))continue;const o=e.i===c?e.j:e.i;if(o===3-c)foul=true;else if(!h.includes(o))h.push(o)}return !foul&&h.length===2?'score':'fail'}"
    seen = set()
    for a in range(0, 360, 3):
        S(pg, "()=>{document.getElementById('restore').disabled||document.getElementById('restore').click();__carom.setAim(ANG,60);__carom.shoot();__carom.finishNow()}".replace('ANG', str(a))); pg.wait_for_timeout(20)
        want = S(pg, EXP); assert S(pg, "()=>__carom.face") == want, (a, want); seen.add(want)
        if len(seen) == 2 and a > 30: break
    res['free_faces_match_rule'] = sorted(seen)
    k = shot(pg, ['two', 'three']); res['free_score'] = [k, S(pg, "()=>__carom.face")]
    S(pg, "()=>document.getElementById('restore').click()"); pg.wait_for_timeout(60)
    k = shot(pg, ['miss', 'one', 'foul']); res['free_fail'] = [k, S(pg, "()=>__carom.face")]; pg.screenshot(path='/home/claude/tests/a1_free_fail.png')
    pg.wait_for_timeout(3400); res['face_back'] = S(pg, "()=>__carom.face")
    # --- clock and fee, smoking break at five minutes
    S(pg, "()=>__carom.setClock(59)"); pg.wait_for_timeout(1300); a = S(pg, "()=>__carom.clock")
    S(pg, "()=>__carom.setClock(299)"); pg.wait_for_timeout(1600); b5 = S(pg, "()=>__carom.clock"); res['clock'] = [a[1:], b5[1:], S(pg, "()=>__carom.face")]; pg.screenshot(path='/home/claude/tests/a2_smoke.png')
    S(pg, "()=>__carom.setClock(3*3600+25*60)"); pg.wait_for_timeout(700); res['clock_long'] = S(pg, "()=>__carom.clock")[1:]
    # --- mission keeps faces too
    S(pg, "()=>__carom.startMission(__carom.missions[0].id)"); pg.wait_for_timeout(100); S(pg, "()=>{__carom.setAim(13,5);__carom.shoot();__carom.finishNow()}"); pg.wait_for_timeout(80); res['mission_fail_face'] = S(pg, "()=>__carom.face"); S(pg, "()=>__carom.exitMission()")
    # --- forms
    pg.click('#duelBtn'); pg.wait_for_timeout(100)
    form = "()=>{const b=document.querySelector('#duelBox>div').getBoundingClientRect();return [[...document.querySelectorAll('#duelBody [aria-pressed=true]')].map(n=>n.textContent),[...document.querySelectorAll('#duelBody .duelrow')].map(n=>n.innerText.replace(/\\n/g,' ')),Math.round(b.height),innerHeight,b.top>=0&&b.bottom<=innerHeight]}"
    res['form4'] = S(pg, form); pg.screenshot(path='/home/claude/tests/a3_form4.png')
    pg.click('[data-act="game3"]'); pg.wait_for_timeout(60); pg.click('[data-act="t0+"]'); pg.click('[data-act="t1-"]'); pg.click('[data-act="t1-"]'); res['form3'] = S(pg, form); pg.screenshot(path='/home/claude/tests/a4_form3.png')
    pg.click('[data-act="lim-"]'); res['lim_step'] = pg.inner_text('#duelBody .duelrow:nth-of-type(n) strong >> nth=2') if False else S(pg, "()=>[...document.querySelectorAll('#duelBody .duelrow strong')].map(n=>n.textContent)")
    pg.click('[data-act="mode-join"]'); pg.wait_for_timeout(60); res['join_form'] = S(pg, form); pg.screenshot(path='/home/claude/tests/a5_join.png')
    pg.click('[data-act="mode-host"]'); pg.wait_for_timeout(60); res['host_form3'] = S(pg, form); pg.screenshot(path='/home/claude/tests/a6_host3.png')
    pg.click('[data-act="game4"]'); pg.wait_for_timeout(60); res['host_form4'] = S(pg, form); pg.click('[data-act="close"]')
    # --- three-ball: only three cushions score, no penalties, target in single points, straight win
    S(pg, "()=>__carom.startDuel(2,7,0,true,2,true,0)"); pg.wait_for_timeout(100); S(pg, FIND)
    res['three_start'] = [S(pg, D), pg.inner_text('#duelCards').split('\n'), S(pg, "()=>__carom.clock")[1:]]
    k = shot(pg, ['two']); res['three_two_balls_no_point'] = [k, S(pg, D)['s'], S(pg, D)['turn'], S(pg, D)['last'], S(pg, "()=>__carom.face")]
    k = shot(pg, ['miss']) if S(pg, "()=>__find(['miss'])") else None; res['three_miss_no_penalty'] = [k, S(pg, D)['s'], S(pg, D)['f'], S(pg, D)['turn']]
    k = shot(pg, ['three']); d = S(pg, D); res['three_point'] = [k, d['s'], d['turn'], d['last'], S(pg, "()=>__carom.face")]
    tries = 0
    while not S(pg, D)['over'] and tries < 30:
        tries += 1; d = S(pg, D)
        if d['turn'] == 0 and S(pg, "()=>__find(['three'])"):
            shot(pg, ['three'])
            if not S(pg, D)['over'] and 'stop' not in res: res['stop'] = [S(pg, D)['run'], S(pg, "()=>__carom.face"), S(pg, "()=>__carom.say")]; pg.screenshot(path='/home/claude/tests/a7_stop.png')
        else: shot(pg, ['one', 'miss', 'two'])
    d = S(pg, D); pg.wait_for_timeout(700); pg.screenshot(path='/home/claude/tests/a8_cheer.png')
    res['three_win'] = [d['over'], d['winner'], d['s'], d['c'], d['last'], S(pg, "()=>__carom.face"), S(pg, "()=>[!document.getElementById('cheer').hidden,document.getElementById('cheerName').textContent,document.getElementById('cheerSub').textContent,document.getElementById('cheerImg').naturalWidth,document.querySelectorAll('#cheer i').length]")]
    box = pg.locator('#cheer').bounding_box(); pg.touchscreen.tap(box['x'] + 30, box['y'] + box['height'] - 20); pg.wait_for_timeout(80)
    res['cheer_closed'] = [S(pg, "()=>document.getElementById('cheer').hidden"), S(pg, "()=>!document.getElementById('dresult').hidden"), S(pg, "()=>__carom.state")]
    c0 = S(pg, "()=>__carom.clock")[0]; pg.wait_for_timeout(1200); res['clock_stops_when_over'] = S(pg, "()=>__carom.clock")[0] == c0
    S(pg, "()=>__carom.exitDuel()")
    # --- turn limit: countdown, hurry at five seconds, timeout passes the turn without penalty
    S(pg, "()=>__carom.startDuel(30,30,0,true,2,false,20)"); pg.wait_for_timeout(700); S(pg, FIND)
    res['limit_start'] = [S(pg, "()=>__carom.turnLeft"), pg.inner_text('#duelCards').split('\n'), pg.inner_text('#mini') if S(pg, "()=>!!document.getElementById('mini')") else None]
    S(pg, "()=>__carom.rush(5400)"); pg.wait_for_timeout(1300); res['hurry'] = [S(pg, "()=>__carom.turnLeft"), S(pg, "()=>__carom.face"), S(pg, "()=>__carom.say")]; pg.screenshot(path='/home/claude/tests/a9_hurry.png')
    pg.wait_for_timeout(5200); d = S(pg, D); res['timeout'] = [d['turn'], d['s'], d['f'], d['last'], S(pg, "()=>__carom.turnLeft"), S(pg, "()=>__carom.face")]
    # shooting stops the clock; the next turn gets a full one
    S(pg, "()=>__carom.rush(9000)"); k = shot(pg, ['one']); res['after_shot'] = [S(pg, D)['turn'], S(pg, "()=>__carom.turnLeft")]
    # four-ball score face and two in a row
    k1 = shot(pg, ['two', 'three']); f1 = S(pg, "()=>__carom.face"); k2 = shot(pg, ['two', 'three']); res['four_two_in_row'] = [f1, S(pg, "()=>__carom.face"), S(pg, "()=>__carom.say"), S(pg, D)['run']]
    # reload keeps the match, the limit and the clock
    S(pg, "()=>__carom.setClock(125)"); shot(pg, ['one']); pg.reload(); pg.wait_for_timeout(700)
    res['reload'] = [S(pg, D)['limit'], S(pg, "()=>__carom.clock")[1:], S(pg, "()=>__carom.turnLeft") > 15]
    S(pg, "()=>__carom.exitDuel()"); res['after_exit'] = [S(pg, "()=>__carom.clock")[1:], S(pg, "()=>__carom.turnLeft"), S(pg, "()=>__carom.duel===null")]
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
