# 2.7 online: the shooter's phone runs the turn clock; a timeout passes the turn on both phones
import json, shutil, threading, http.server, functools, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site12'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8811), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
bk = subprocess.Popen([sys.executable, '/home/claude/tests/broker.py', '8812']); time.sleep(.8)
errors = []; res = {}
S = lambda pg, expr: pg.evaluate(expr)
ST = "()=>{const d=__carom.duel,n=__carom.net;return {turn:d.turn,over:d.over,limit:d.limit,s:d.p.map(p=>p.score),f:d.p.map(p=>p.fouls),inn:d.p.map(p=>p.innings),last:d.last,seq:n.seq,mine:n.mine,left:__carom.turnLeft,pos:__carom.engine.balls.map(b=>[+b.x.toFixed(6),+b.y.toFixed(6)])}}"
def wait(pg, expr, ms=8000):
    t = time.time()
    while time.time() - t < ms / 1000:
        if S(pg, expr): return True
        pg.wait_for_timeout(60)
    return False
same = lambda x, y: all(x[k] == y[k] for k in ['turn', 'over', 'limit', 's', 'f', 'inn', 'seq', 'pos'])
with sync_playwright() as p:
    b = p.chromium.launch()
    def page():
        c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
        c.add_init_script("window.__caromRelays=['ws://127.0.0.1:8812/mqtt']")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8811/index.html'); pg.wait_for_timeout(400); (pg.check('#guideNever'), pg.click('#guideClose')); return pg
    A = page(); B = page()
    S(A, "()=>__carom.netHost(30,true,'준부장',2,false,20)"); assert wait(A, "()=>__carom.net&&__carom.net.up"); code = S(A, "()=>__carom.net.code")
    S(B, f"()=>__carom.netJoin('{code}',30,'김대리')"); assert wait(B, "()=>__carom.net.stage==='rps'") and wait(A, "()=>__carom.net.stage==='rps'")
    res['rps_shows_limit'] = '턴 20초' in B.inner_text('#duelBody')
    S(A, "()=>__carom.rps(1)"); S(B, "()=>__carom.rps(0)"); assert wait(A, "()=>!!__carom.duel") and wait(B, "()=>!!__carom.duel"); A.wait_for_timeout(700)
    a, g = S(A, ST), S(B, ST); res['start'] = [a['limit'], g['limit'], a['mine'], a['left'] > 15, g['left'] > 15, A.inner_text('#duelCards').split('\n')]
    # the watcher's own clock running out does nothing
    S(B, "()=>__carom.rush(300)"); B.wait_for_timeout(1500); res['watcher_cannot_time_out'] = S(B, ST)['turn'] == 0 and S(A, ST)['turn'] == 0 and S(B, "()=>__carom.say") == ''
    # the shooter's clock: hurry face only on the shooter's phone, then the turn passes on both
    S(A, "()=>__carom.rush(3000)"); A.wait_for_timeout(900); res['hurry'] = [S(A, "()=>__carom.face"), S(A, "()=>__carom.say"), S(A, "()=>__carom.siren")[0] > 0, S(B, "()=>__carom.face"), S(B, "()=>__carom.siren")[0]]
    assert wait(A, "()=>__carom.duel.turn===1", 6000) and wait(B, "()=>__carom.duel.turn===1&&__carom.net.seq===1", 6000)
    A.wait_for_timeout(300); a, g = S(A, ST), S(B, ST); res['timeout'] = [same(a, g), a['s'], a['f'], a['inn'], a['last'], g['last'], g['mine'], g['left'] > 15]
    # play goes on: the guest shoots, both phones agree
    S(B, "()=>{__carom.setAim(200,50);__carom.shoot()}"); assert wait(A, "()=>__carom.state==='running'", 3000); res['clock_off_while_rolling'] = [S(A, "()=>__carom.turnLeft"), S(B, "()=>__carom.turnLeft")]
    S(B, "()=>__carom.finishNow()"); S(A, "()=>__carom.finishNow()"); assert wait(A, "()=>__carom.state==='finished'&&!__carom.net.wait", 8000); A.wait_for_timeout(300)
    a, g = S(A, ST), S(B, ST); res['after_shot'] = [same(a, g), a['seq'], a['turn'], a['left'], g['left']]
    # guest reloads: the limit comes back with the match
    B.reload(); B.wait_for_timeout(800); res['reload'] = wait(B, "()=>__carom.net&&__carom.net.up&&__carom.duel", 8000) and S(B, ST)['limit'] == 20 and same(S(A, ST), S(B, ST))
    b.close()
bk.terminate()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
