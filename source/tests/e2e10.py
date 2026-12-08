# 2.7 online: three-ball match, three-cushion points only (host 3 points, guest 4), both phones stay equal to the end
import json, shutil, threading, http.server, functools, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site10'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8795), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
bk = subprocess.Popen([sys.executable, '/home/claude/tests/broker.py', '8796']); time.sleep(.8)
errors = []; res = {}; log = []
S = lambda pg, expr: pg.evaluate(expr)
FIND = r'''()=>{window.__find=(wants)=>{const c=__carom,d=c.duel,me=d.p[d.turn].ball,pos=c.engine.balls.map(b=>({x:b.x,y:b.y,off:b.off}));
 for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,150+(CaromSpinPhysics.MAX_SPEED-150)*p/100,{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);
  let cush=0;const hit=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===me&&hit.length<2)cush++;continue}if(ev.i!==me&&ev.j!==me)continue;const o=ev.i===me?ev.j:ev.i;if(!hit.includes(o))hit.push(o)}
  const k=hit.length===0?'miss':hit.length===1?'one':cush>=3?'three':'score';if(wants.includes(k))return [a,p,k]}return null}}'''
ST = "()=>{const d=__carom.duel,n=__carom.net;return {duel:d?{turn:d.turn,over:d.over,winner:d.winner,three:d.three,fin:d.fin,tg:d.p.map(p=>p.target),limit:d.limit,s:d.p.map(p=>p.score),c:d.p.map(p=>p.cush)}:null,seq:n&&n.seq,mine:n&&n.mine,pos:__carom.engine.balls.map(b=>b.off?'off':[+b.x.toFixed(6),+b.y.toFixed(6)]),state:__carom.state}}"
def wait(pg, expr, ms=8000):
    t = time.time()
    while time.time() - t < ms / 1000:
        if S(pg, expr): return True
        pg.wait_for_timeout(60)
    return False
with sync_playwright() as p:
    b = p.chromium.launch()
    def page():
        c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
        c.add_init_script("window.__caromRelays=['ws://127.0.0.1:8796/mqtt']")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8795/index.html'); pg.wait_for_timeout(400); pg.click('#guideClose'); S(pg, FIND); return pg
    A = page(); B = page()
    # host picks 3구 and one cushion through the form
    A.click('#duelBtn'); A.wait_for_timeout(80); A.click('[data-act="mode-host"]'); A.wait_for_timeout(60)
    for _ in range(5): A.click('[data-act="h0-"]')
    A.fill('#nameIn', '준부장'); A.click('[data-act="game3"]')
    for _ in range(7): A.click('[data-act="t0-"]')
    for _ in range(3): A.click('[data-act="lim-"]')
    A.wait_for_timeout(60); A.screenshot(path='/home/claude/tests/95_host_form3.png')
    A.click('[data-act="host"]'); assert wait(A, "()=>__carom.net&&__carom.net.up"); code = S(A, "()=>__carom.net.code")
    S(B, f"()=>__carom.netJoin('{code}',30,'김대리',4)")
    assert wait(A, "()=>__carom.net.stage==='rps'") and wait(B, "()=>__carom.net.stage==='rps'")
    S(A, "()=>__carom.rps(1)"); S(B, "()=>__carom.rps(0)")
    assert wait(A, "()=>!!__carom.duel") and wait(B, "()=>!!__carom.duel")
    a, g = S(A, ST), S(B, ST); res['start'] = {'same': a['duel'] == g['duel'] and a['pos'] == g['pos'], 'duel': a['duel'], 'pos': [q if q == 'off' else [round(q[0]/306, 2), round(q[1]/306, 2)] for q in a['pos']],
        'cardsB': B.inner_text('#duelCards'), 'labelsB': S(B, "()=>[...document.querySelectorAll('#balls text')].map(t=>t.textContent)") }
    A.wait_for_timeout(700); A.screenshot(path='/home/claude/tests/96_online3_A.png'); B.screenshot(path='/home/claude/tests/97_online3_B.png')
    def play(wants):
        st = S(A, ST); sh, wt = (A, B) if st['mine'] else (B, A)
        f = S(sh, f"()=>__find({json.dumps(wants)})"); assert f, ('no shot', wants)
        S(sh, f"()=>{{__carom.setAim({f[0]},{f[1]});__carom.shoot()}}"); assert wait(wt, "()=>__carom.state==='running'", 3000)
        S(sh, "()=>__carom.finishNow()"); S(wt, "()=>__carom.finishNow()")
        assert wait(sh, "()=>__carom.state==='finished'", 60000) and wait(wt, "()=>__carom.state==='finished'&&!__carom.net.wait", 60000)
        sh.wait_for_timeout(150); x, y = S(A, ST), S(B, ST); assert x['duel'] == y['duel'] and x['pos'] == y['pos'] and x['seq'] == y['seq'], (x, y)
        log.append((f[2], x['duel']['s'], x['duel']['c'], x['duel']['turn'])); return x
    guard = 0
    while not S(A, ST)['duel']['over'] and guard < 60:
        guard += 1; d = S(A, ST)['duel']
        if d['turn'] == 0 and S(A, "()=>__find(['three'])"): play(['three'])
        else: play(['one', 'miss', 'score'])
    x = S(A, ST); res['end'] = {'over': x['duel']['over'], 'winner': x['duel']['winner'], 's': x['duel']['s'], 'c': x['duel']['c'], 'barB': B.inner_text('#dresultText'), 'pos_off': x['pos'][2]}
    # guest reloads mid-room: still a three-ball table
    B.reload(); B.wait_for_timeout(700); res['reload'] = wait(B, "()=>__carom.net&&__carom.net.up&&__carom.duel&&__carom.duel.three", 8000) and S(B, ST)['pos'] == S(A, ST)['pos']
    b.close()
bk.terminate()
print(json.dumps(res, ensure_ascii=False)); print('shots', len(log), log); print('errors', errors)
