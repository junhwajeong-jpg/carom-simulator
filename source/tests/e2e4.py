import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site4'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8771), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}; log = []
S = lambda pg, expr: pg.evaluate(expr)
FIND = r'''()=>{window.__find=(wants)=>{const c=__carom,d=c.duel,me=d.p[d.turn].ball,opp=d.p[1-d.turn].ball,pos=c.engine.balls.map(b=>({x:b.x,y:b.y}));
 for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,CaromSpinPhysics.speedOf(p),{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);
  let foul=false,cush=0;const reds=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===me&&reds.length<2)cush++;continue}if(ev.i!==me&&ev.j!==me)continue;const o=ev.i===me?ev.j:ev.i;if(o===opp)foul=true;else if(!reds.includes(o))reds.push(o)}
  const k=foul?'foul':reds.length===0?'miss':reds.length===1?'one':cush>=3?'three':'score';if(wants.includes(k))return [a,p,k]}return null}}'''
ST = "()=>{const d=__carom.duel;return d?{turn:d.turn,over:d.over,winner:d.winner,s:d.p.map(p=>p.score),inn:d.p.map(p=>p.innings),best:d.p.map(p=>p.best),fouls:d.p.map(p=>p.fouls),last:d.last,cue:__carom.lastShot?__carom.lastShot.cue:null}:null}"
def play(pg, wants):
    f = S(pg, f"()=>__find({json.dumps(wants)})")
    assert f, ('no shot found', wants)
    S(pg, f"()=>{{__carom.setAim({f[0]},{f[1]});__carom.shoot();__carom.finishNow()}}"); pg.wait_for_timeout(40)
    st = S(pg, ST); log.append((wants, f[2], st['s'], st['turn'], st['last'])); return st
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = c.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://localhost:8771/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose')); pg.screenshot(path='/home/claude/tests/60_home.png')
    res['version'] = pg.inner_text('#appVersion') if pg.locator('#appVersion').count() else ''
    free = S(pg, "()=>({kind:__carom.kind,pos:__carom.engine.balls.map(b=>[b.x,b.y])})")
    pg.click('#duelBtn'); pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/61_duel_setup.png')
    for _ in range(5): pg.click('[data-act="h0-"]')
    for _ in range(4): pg.click('[data-act="h1-"]')
    res['setup'] = pg.inner_text('#duelBody')[:120]
    fit = S(pg, "()=>{const r=document.getElementById('duelBody').getBoundingClientRect();return [Math.round(r.top),Math.round(r.bottom),innerHeight,document.getElementById('duelBody').scrollHeight-document.getElementById('duelBody').clientHeight]}")
    res['setup_fits'] = fit
    pg.click('[data-act="start"]'); pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/62_duel_start.png'); S(pg, FIND)
    res['start'] = S(pg, "()=>({kind:__carom.kind,cfg:__carom.cfg,targets:__carom.duel.p.map(p=>p.target),hud:document.getElementById('goal').innerText,pickOff:[...document.querySelectorAll('.pick')].every(n=>n.disabled),place:document.getElementById('placeMode').disabled,restore:document.getElementById('restore').disabled,mission:document.getElementById('missionBtn').disabled,tipBtn:!document.getElementById('tipBtn').hidden})")
    a = play(pg, ['score', 'three']); assert a['s'] == [1, 0] and a['turn'] == 0, a          # 1P scores, keeps the table
    res['after_score_restoreDisabled'] = S(pg, "()=>document.getElementById('restore').disabled")
    a = play(pg, ['one']); assert a['s'] == [1, 0] and a['turn'] == 1, a                     # one red only: turn passes
    a = play(pg, ['foul']); assert a['s'] == [1, -1] and a['turn'] == 0 and a['cue'] == 3, a  # 2P touches white: -1
    a = play(pg, ['miss']); assert a['s'] == [0, -1] and a['turn'] == 1, a                    # 1P hits nothing: -1
    pg.screenshot(path='/home/claude/tests/63_duel_mid.png')
    # replay does not score again, and the turn's cue ball comes back
    before = S(pg, ST); S(pg, "()=>{document.getElementById('replay').click();__carom.finishNow()}"); pg.wait_for_timeout(40); after = S(pg, ST)
    res['replay_no_rescore'] = before['s'] == after['s'] and before['turn'] == after['turn'] and S(pg, "()=>__carom.engine && document.querySelector('.pick[aria-pressed=true]') !== null")
    # reload in the middle: the match comes back
    pos = S(pg, "()=>__carom.engine.balls.map(b=>[+b.x.toFixed(3),+b.y.toFixed(3)])"); pg.wait_for_timeout(600); pg.reload(); pg.wait_for_timeout(500); S(pg, FIND)
    back = S(pg, ST); res['reload'] = back['s'] == [0, -1] and back['turn'] == 1 and S(pg, "()=>__carom.engine.balls.map(b=>[+b.x.toFixed(3),+b.y.toFixed(3)])") == pos and S(pg, "()=>__carom.kind") == 'spin'
    a = play(pg, ['one']); assert a['turn'] == 0, a
    # 1P to 3 points
    guard = 0
    while S(pg, ST)['s'][0] < 3 and guard < 40:
        guard += 1; st = S(pg, ST)
        if st['turn'] == 0: play(pg, ['score', 'three'])
        else: play(pg, ['one'])
    st = S(pg, ST); assert st['s'][0] == 3 and st['turn'] == 0, st
    res['finishing_hud'] = S(pg, "()=>document.getElementById('goal').innerText")
    # finishing: a plain carom does not count
    f = S(pg, "()=>__find(['score'])")
    if f:
        a = play(pg, ['score']); assert a['s'][0] == 3 and a['turn'] == 1 and not a['over'], a
        play(pg, ['one'])
    # foul while finishing drops back below the target
    a = play(pg, ['foul', 'miss']); assert a['s'][0] == 2 and a['turn'] == 1, a
    play(pg, ['one']); a = play(pg, ['score', 'three']); assert a['s'][0] == 3 and a['turn'] == 0, a
    guard = 0
    while not S(pg, ST)['over'] and guard < 60:
        guard += 1; st = S(pg, ST)
        if st['turn'] == 0:
            f = S(pg, "()=>__find(['three'])")
            play(pg, ['three'] if f else ['one'])
        else: play(pg, ['one'])
    st = S(pg, ST); assert st['over'] and st['winner'] == 0, st
    pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/64_duel_win.png')
    res['win'] = {'bar': pg.inner_text('#dresultText'), 'shootDisabled': S(pg, "()=>document.getElementById('shoot').disabled"), 'innings': st['inn'], 'best': st['best'], 'fouls': st['fouls']}
    n = S(pg, "()=>{const t=__carom.engine.time;__carom.shoot();return [__carom.state,__carom.engine.time===t]}"); res['no_shot_after_win'] = n
    pg.click('#dAgain'); pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/65_duel_again.png'); pg.click('[data-act="start"]'); pg.wait_for_timeout(100)
    res['rematch'] = S(pg, ST)['s']
    pg.click('#duelBtn'); pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/66_duel_board.png'); pg.click('[data-act="quit"]'); pg.wait_for_timeout(100)
    res['exit'] = S(pg, "()=>({duel:__carom.duel,kind:__carom.kind,pos:__carom.engine.balls.map(b=>[b.x,b.y]),stored:localStorage.getItem('jun-carom-duel-v1')})") 
    res['exit_ok'] = res['exit']['duel'] is None and res['exit']['kind'] == free['kind'] and res['exit']['pos'] == free['pos'] and res['exit']['stored'] is None
    del res['exit']
    # missions still work after a duel
    S(pg, "()=>__carom.startMission('150-direct-1')"); pg.wait_for_timeout(60)
    res['mission_after'] = S(pg, "()=>[__carom.kind, !!__carom.mission, document.getElementById('duelBtn').disabled]")
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('shots', len(log)); [print(' ', l) for l in log[:8]]; print('errors', errors)
