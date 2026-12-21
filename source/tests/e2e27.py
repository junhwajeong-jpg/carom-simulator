# layout of the duel scoreboard bar at several widths: nothing overlaps, nothing is cut off inside a chip, nothing runs past the bar
import json, shutil, threading, http.server, functools, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site27'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8931), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
bk = subprocess.Popen([sys.executable, str(ROOT / 'tests/broker.py'), '8932']); time.sleep(.8)
CHECK = """()=>{const bar=document.getElementById('duelCards').parentElement,br=bar.getBoundingClientRect(),vis=n=>{const r=n.getBoundingClientRect();return r.width>0&&r.height>0&&getComputedStyle(n).visibility!=='hidden'};
 const kids=[...bar.children].flatMap(n=>n.id==='duelCards'?[...n.children]:[n]).filter(vis),R=n=>n.getBoundingClientRect(),bad=[];
 kids.forEach((a,i)=>{const ra=R(a);if(ra.right>br.right+1)bad.push('past bar: '+(a.id||a.className));kids.forEach((b,j)=>{if(j<=i)return;const rb=R(b);if(ra.left<rb.right-1&&rb.left<ra.right-1&&ra.top<rb.bottom-1&&rb.top<ra.bottom-1)bad.push('overlap: '+(a.id||a.className)+' / '+(b.id||b.className));});});
 for(const c of document.querySelectorAll('#duelCards .dcard'))for(const k of c.querySelectorAll('strong,em,.pp,.nm'))if(vis(k)){const rc=R(c),rk=R(k);if(rk.left<rc.left-1||rk.right>rc.right+1)bad.push('cut in chip: '+k.tagName+' '+k.textContent);}
 return {bad,w:innerWidth,chips:[...document.querySelectorAll('#duelCards>*')].filter(vis).map(n=>Math.round(R(n).width)+':'+n.innerText.replace(/\\n/g,'|')),free:Math.round(br.right-Math.max(...kids.map(n=>R(n).right)))}}"""
out = {}; ok = True
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(w, h):
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True); c.add_init_script("window.__caromRelays=['ws://127.0.0.1:8932/mqtt']")
        pg = c.new_page(); pg.goto('http://localhost:8931/index.html'); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(300); (pg.check('#guideNever'), pg.click('#guideClose')); return pg
    pic = None
    for (w, h) in [(667, 375), (740, 360), (844, 390), (932, 430)]:
        A = page(w, h); B = page(w, h)
        if pic is None: pic = A.evaluate("()=>{const c=document.createElement('canvas');c.width=c.height=96;const g=c.getContext('2d');g.fillStyle='#e8963c';g.fillRect(0,0,96,96);g.fillStyle='#2a5ac8';g.beginPath();g.arc(48,40,22,0,7);g.fill();return c.toDataURL('image/jpeg',.8).split(',')[1]}")
        sc = {}
        A.evaluate("()=>__carom.startDuel(500,500,0,true,2,false,20)"); A.wait_for_timeout(200); sc['local 2P 50:50 clock'] = A.evaluate(CHECK); A.evaluate("()=>{for(let i=0;i<9;i++)__carom.duelOutcome('score',0);__carom.setAim(5,40)}"); A.wait_for_timeout(150); sc['local after a run'] = A.evaluate(CHECK); A.evaluate("()=>__carom.exitDuel()")
        A.evaluate("()=>__carom.startDuelN('three',[500,500,500],{limit:20})"); A.wait_for_timeout(200); sc['local 3 players'] = A.evaluate(CHECK); A.evaluate("()=>__carom.exitDuel()")
        A.evaluate("()=>__carom.startDuelN('team',[500,500,500,500],{limit:20})"); A.wait_for_timeout(200); sc['local teams'] = A.evaluate(CHECK); A.evaluate("()=>__carom.exitDuel()")
        for pics in (True, False):
            for pg in (A, B): pg.evaluate("(d)=>__carom.setMyPic(d)", pic if pics else '')
            A.evaluate("()=>__carom.netHost(500,true,'준부장준부장준부장준',2,false,20)"); A.wait_for_function("()=>__carom.net&&__carom.net.up"); code = A.evaluate("()=>__carom.net.code")
            B.evaluate(f"()=>__carom.netJoin('{code}',400,'김대리김대리김대리김')"); A.wait_for_function("()=>!!__carom.duel", timeout=9000); B.wait_for_function("()=>!!__carom.duel", timeout=9000)
            if pics: A.wait_for_function("()=>__carom.pics.every(n=>n>0)", timeout=9000); B.wait_for_function("()=>__carom.pics.every(n=>n>0)", timeout=9000)
            A.wait_for_timeout(2300); k = 'online long names ' + ('with photos' if pics else 'no photos'); sc[k + ' (waiting)'] = A.evaluate(CHECK); sc[k + ' (shooting)'] = B.evaluate(CHECK)
            if pics: B.screenshot(path=str(ROOT / f'tests/bar_{w}.png'), clip={'x': 0, 'y': 0, 'width': w, 'height': 46})
            else: B.screenshot(path=str(ROOT / f'tests/bar_{w}_nopic.png'), clip={'x': 0, 'y': 0, 'width': w, 'height': 46})
            A.evaluate("()=>__carom.exitDuel()"); B.wait_for_timeout(300); B.evaluate("()=>__carom.exitDuel()"); A.wait_for_timeout(200)
        out[w] = sc
        for k, v in sc.items():
            if v['bad']: ok = False
            print(w, k, '| free', v['free'], '|', ' '.join(v['chips']), '| BAD ' + str(v['bad']) if v['bad'] else '')
        A.context.close(); B.context.close()
    b.close()
bk.terminate(); print('bar layout', 'ok' if ok else 'FAILED'); assert ok
