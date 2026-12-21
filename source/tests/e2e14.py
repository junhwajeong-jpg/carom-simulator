# 2.9: in a duel the angle box shows the turn player and the time left; version tag on the table
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site14'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8831), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
BOX = "()=>{const b=document.getElementById('angleBtn');return [b.innerText.replace(/\\n/g,'|'),b.className,b.querySelector('.bdot')?b.querySelector('.bdot').className:'',Math.round(b.getBoundingClientRect().height)]}"
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = pg.evaluate
    pg.goto('http://localhost:8831/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose'))
    res['free'] = S(BOX); h0 = res['free'][3]
    res['version'] = S("()=>{const t=document.getElementById('verTag'),r=t.getBoundingClientRect(),s=document.getElementById('stage').getBoundingClientRect(),o=document.getElementById('toast').getBoundingClientRect();return [t.textContent,Math.round(s.right-r.right),Math.round(s.bottom-r.bottom),r.left>o.right||o.width===0]}")
    S("()=>__carom.startDuel(10,10,0,true,2,true,40)"); pg.wait_for_timeout(700)
    res['duel_limit'] = S(BOX); res['same_height'] = res['duel_limit'][3] == h0
    res['cards'] = pg.inner_text('#duelCards').split('\n'); res['strip'] = pg.inner_text('#mini'); pg.screenshot(path='/home/claude/tests/c0_turnbox.png')
    S("()=>__carom.rush(4300)"); pg.wait_for_timeout(700); res['hot'] = S(BOX)
    pg.wait_for_timeout(4600); res['after_timeout'] = S(BOX)
    S("()=>{__carom.setAim(200,50);__carom.shoot()}"); pg.wait_for_timeout(300); res['rolling'] = S(BOX); S("()=>__carom.finishNow()"); pg.wait_for_timeout(150); res['next_turn'] = S(BOX)
    # the angle pad still opens from the box
    pg.click('#angleBtn'); pg.wait_for_timeout(150); res['pad_opens'] = S("()=>!document.getElementById('pad').hidden") if S("()=>!!document.getElementById('pad')") else 'no #pad'
    pg.keyboard.press('Escape'); S("()=>{const p=document.getElementById('pad');if(p)p.hidden=true}")
    S("()=>__carom.exitDuel()"); S("()=>__carom.startDuel(30,30,1,true,2,false,0)"); pg.wait_for_timeout(300); res['duel_no_limit'] = S(BOX)
    S("()=>__carom.exitDuel()"); pg.wait_for_timeout(100); res['free_again'] = S(BOX)
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
