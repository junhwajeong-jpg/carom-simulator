# 3.1: leave button on screen for both players of an online duel (and a local one), two taps to confirm
import json, shutil, threading, http.server, functools, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site16'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8851), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
bk = subprocess.Popen([sys.executable, '/home/claude/tests/broker.py', '8852']); time.sleep(.8)
errors = []; res = {}
S = lambda pg, expr: pg.evaluate(expr)
Q = "()=>{const q=document.getElementById('duelQuit'),t=document.getElementById('duelQuitTop'),v=n=>!n.hidden&&getComputedStyle(n).visibility!=='hidden'&&n.getBoundingClientRect().width>0;return [v(q),q.textContent,q.disabled,v(t),t.textContent]}"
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
        c.add_init_script("window.__caromRelays=['ws://127.0.0.1:8852/mqtt']")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8851/index.html'); pg.wait_for_timeout(400); (pg.check('#guideNever'), pg.click('#guideClose')); return pg
    A = page(); B = page()
    res['free_hidden'] = S(A, Q)[0] is False and S(A, Q)[3] is False
    def room(first_a=True):
        S(A, "()=>__carom.netHost(30,true,'준부장',2,false,0)"); assert wait(A, "()=>__carom.net&&__carom.net.up"); code = S(A, "()=>__carom.net.code")
        S(B, f"()=>__carom.netJoin('{code}',30,'김대리')"); assert wait(B, "()=>__carom.net&&__carom.net.stage==='rps'") and wait(A, "()=>__carom.net.stage==='rps'")
        S(A, f"()=>__carom.rps({1 if first_a else 0})"); S(B, f"()=>__carom.rps({0 if first_a else 1})"); assert wait(A, "()=>!!__carom.duel") and wait(B, "()=>!!__carom.duel"); A.wait_for_timeout(500)
    # 1) guest leaves while it is the host's turn
    room(); res['guest_sees_button_on_hosts_turn'] = S(B, Q) + [S(B, "()=>__carom.net.mine")]; B.screenshot(path='/home/claude/tests/f0_guest_quit.png')
    B.click('#duelQuit'); B.wait_for_timeout(150); res['first_tap'] = S(B, Q)[1:3] + [S(B, "()=>!!__carom.duel")]
    B.wait_for_timeout(3300); res['tap_expires'] = S(B, Q)[1:2] + [S(B, "()=>!!__carom.duel")]
    B.click('#duelQuit'); B.wait_for_timeout(120); B.click('#duelQuit'); B.wait_for_timeout(300)
    res['guest_left'] = [S(B, "()=>__carom.duel===null&&__carom.net===null"), S(B, Q)[0], S(B, "()=>__carom.engine.balls.filter(b=>!b.off).length"), wait(A, "()=>document.getElementById('duelCards').innerText.includes('상대가 나감')", 6000)]
    B.reload(); B.wait_for_timeout(600); res['guest_stays_out_after_reload'] = S(B, "()=>__carom.duel===null&&__carom.net===null"); (B.check('#guideNever'), B.click('#guideClose')) if B.locator('#guideClose').is_visible() else None
    # host leaves the dead room with the same button
    A.click('#duelQuit'); A.wait_for_timeout(120); A.click('#duelQuit'); A.wait_for_timeout(300); res['host_left'] = S(A, "()=>__carom.duel===null&&__carom.net===null")
    # 2) guest leaves while the host's ball is rolling on the guest's screen
    room(); S(A, "()=>{__carom.setAim(200,60);__carom.shoot()}"); assert wait(B, "()=>__carom.state==='running'", 3000)
    r = S(B, Q); B.click('#duelQuit'); B.wait_for_timeout(100); B.click('#duelQuit'); B.wait_for_timeout(300)
    res['guest_leaves_mid_roll'] = [r[2], S(B, "()=>__carom.duel===null&&__carom.net===null"), S(B, "()=>__carom.state"), wait(A, "()=>document.getElementById('duelCards').innerText.includes('상대가 나감')", 8000)]
    S(A, "()=>__carom.finishNow()"); A.wait_for_timeout(200); S(A, "()=>__carom.exitDuel()")
    # 3) wide view: the rail is folded, the top-bar button does the job
    room(); B.click('#wideBtn'); B.wait_for_timeout(250); res['wide'] = S(B, Q); B.screenshot(path='/home/claude/tests/f1_wide_quit.png')
    B.click('#duelQuitTop'); B.wait_for_timeout(120); r = S(B, Q)[4]; B.click('#duelQuitTop'); B.wait_for_timeout(300); res['wide_left'] = [r, S(B, "()=>__carom.duel===null&&__carom.net===null"), S(B, Q)[3]]
    B.click('#wideBtn'); S(A, "()=>__carom.exitDuel()")
    # 4) one-phone duel: same button, blocked only while the ball rolls
    S(A, "()=>__carom.startDuel(30,30,0,true,2,false,0)"); A.wait_for_timeout(200); r = S(A, Q)
    S(A, "()=>{__carom.setAim(200,60);__carom.shoot()}"); A.wait_for_timeout(200); r2 = S(A, Q)[2]; S(A, "()=>__carom.finishNow()"); A.wait_for_timeout(150)
    A.click('#duelQuit'); A.wait_for_timeout(100); A.click('#duelQuit'); A.wait_for_timeout(200); res['local'] = [r[:3], r2, S(A, "()=>__carom.duel===null"), S(A, "()=>__carom.engine.balls.filter(b=>!b.off).length")]
    b.close()
bk.terminate()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
