# 4.11: spin physics is the default; the guide opens at every start until 'do not show again' is ticked.
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site32'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 9021), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}; URL = 'http://localhost:9021/index.html'
KIND = "()=>({kind:__carom.kind,spin:__carom.engine instanceof CaromSpinPhysics,tip:!document.getElementById('tipBtn').hidden,e:__carom.engine.config.ballRestitution})"
GUIDE = "()=>!document.getElementById('guide').hidden"
with sync_playwright() as p:
    b = p.chromium.launch()
    def ctx(w=844, h=390):
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = c.new_page()
        pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e))); return c, pg
    def go(pg): pg.goto(URL); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350)
    # a first-time user: guide open, box not ticked, spin physics with the tip button
    c, pg = ctx(); go(pg)
    res['first'] = {'guide': pg.evaluate(GUIDE), 'ticked': pg.is_checked('#guideNever'), **pg.evaluate(KIND)}
    assert res['first'] == {'guide': True, 'ticked': False, 'kind': 'spin', 'spin': True, 'tip': True, 'e': .93}, res
    assert pg.evaluate("()=>document.getElementById('news').hidden") is True
    for w, h in ((844, 390), (667, 375), (932, 430), (740, 360)):       # the guide fits the screen, nothing cut off
        pg.set_viewport_size({'width': w, 'height': h}); pg.wait_for_timeout(120)
        box = pg.evaluate("()=>{const r=document.querySelector('#guide .guidebox').getBoundingClientRect(),k=document.getElementById('guideClose').getBoundingClientRect(),n=document.querySelector('.never').getBoundingClientRect(),g=document.querySelector('#guide .guidebox');return {top:r.top,bottom:r.bottom,h:innerHeight,w:innerWidth,right:r.right,left:r.left,btnBottom:k.bottom,never:[n.width,n.height],scroll:g.scrollHeight-g.clientHeight}}")
        assert box['top'] >= 0 and box['bottom'] <= box['h'] + .5 and box['left'] >= 0 and box['right'] <= box['w'] + .5 and box['btnBottom'] <= box['bottom'] and box['scroll'] <= 1 and box['never'][1] >= 40, ((w, h), box)
        pg.screenshot(path=f'/tmp/guide_{w}x{h}.png')
    pg.set_viewport_size({'width': 844, 'height': 390})
    # closed without the tick: it comes back at the next start
    pg.click('#guideClose'); assert not pg.evaluate(GUIDE); pg.reload(); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350)
    res['after_plain_close'] = pg.evaluate(GUIDE); assert res['after_plain_close'] is True
    assert pg.evaluate("()=>document.getElementById('news').hidden") is True
    # ticked: never again at start, still there from the menu (ticked), and the tick can be taken back
    pg.check('#guideNever'); pg.click('#guideClose'); pg.reload(); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350)
    res['after_tick'] = pg.evaluate(GUIDE); assert res['after_tick'] is False
    pg.evaluate("()=>{document.getElementById('sheet').hidden=false;document.querySelector('#tabs button[data-tab=help]').click()}"); pg.wait_for_timeout(100)
    res['from_menu'] = {'guide': pg.evaluate(GUIDE), 'ticked': pg.is_checked('#guideNever')}; assert res['from_menu'] == {'guide': True, 'ticked': True}
    pg.uncheck('#guideNever'); pg.click('#guideClose'); pg.reload(); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350)
    res['after_untick'] = pg.evaluate(GUIDE); assert res['after_untick'] is True; pg.check('#guideNever'); pg.click('#guideClose')
    # the player's own choice of classic is kept over a restart
    pg.evaluate("()=>__carom.setKind('classic')"); pg.wait_for_timeout(100); pg.evaluate("()=>{Object.defineProperty(document,'hidden',{get:()=>true,configurable:true});document.dispatchEvent(new Event('visibilitychange'));delete document.hidden}"); pg.wait_for_timeout(200)   # the app saves when it goes to the background
    saved = pg.evaluate("()=>{const k=Object.keys(localStorage).find(k=>{try{return JSON.parse(localStorage[k]).sv===2}catch(e){return false}});return [k,JSON.parse(localStorage[k]).kind,JSON.parse(localStorage[k]).kv]}"); res['saved'] = saved; assert saved[1:] == ['classic', 1], saved
    pg.reload(); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350); res['chosen_classic_after_restart'] = pg.evaluate(KIND)['kind']; assert res['chosen_classic_after_restart'] == 'classic'
    # someone coming from 4.10 or earlier: 'classic' was only the old default -> spin once; the guide closed in the old version shows again (it has changed)
    pg.evaluate("([k])=>{const s=JSON.parse(localStorage[k]);delete s.kv;s.kind='classic';localStorage[k]=JSON.stringify(s);const pk=Object.keys(localStorage).find(q=>{try{return 'guide' in JSON.parse(localStorage[q])}catch(e){return false}});const g=JSON.parse(localStorage[pk]);g.guide=1;localStorage[pk]=JSON.stringify(g);localStorage.removeItem('jun-carom-news-v1')}", [saved[0]])
    pg.evaluate("()=>{window.__noSave=1}"); c2 = pg.context
    st = pg.evaluate("()=>JSON.stringify(Object.fromEntries(Object.entries(localStorage)))"); c.close()
    c, pg = ctx(); pg.add_init_script(f"if(!sessionStorage.seeded){{sessionStorage.seeded=1;const s={st};for(const k in s)localStorage.setItem(k,s[k]);}}"); go(pg)
    NEWS = "()=>!document.getElementById('news').hidden"
    res['from_older_version'] = {'news': pg.evaluate(NEWS), 'items': pg.locator('#newsList li').count(), 'ver': pg.inner_text('#newsVer'), 'guide': pg.evaluate(GUIDE), **pg.evaluate(KIND)}
    assert res['from_older_version']['news'] is True and res['from_older_version']['guide'] is False and res['from_older_version']['kind'] == 'spin' and res['from_older_version']['items'] == 4 and res['from_older_version']['ver'] == 'v4.13', res
    for w, h in ((844, 390), (667, 375), (932, 430), (740, 360)):
        pg.set_viewport_size({'width': w, 'height': h}); pg.wait_for_timeout(120)
        box = pg.evaluate("()=>{const g=document.querySelector('#news .guidebox'),r=g.getBoundingClientRect(),k=document.getElementById('newsClose').getBoundingClientRect();return {top:r.top,bottom:r.bottom,left:r.left,right:r.right,h:innerHeight,w:innerWidth,btn:k.bottom,scroll:g.scrollHeight-g.clientHeight}}")
        assert box['top'] >= 0 and box['bottom'] <= box['h'] + .5 and box['left'] >= 0 and box['right'] <= box['w'] + .5 and box['btn'] <= box['bottom'] and box['scroll'] <= 1, ((w, h), box)
        pg.screenshot(path=f'/tmp/news_{w}x{h}.png')
    pg.set_viewport_size({'width': 844, 'height': 390})
    pg.click('#newsGuide'); res['news_to_guide'] = [pg.evaluate(NEWS), pg.evaluate(GUIDE), pg.is_checked('#guideNever')]; assert res['news_to_guide'] == [False, True, True], res   # the old version's guide was closed for good
    pg.click('#guideClose'); pg.reload(); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350)
    res['older_version_next_start'] = [pg.evaluate(NEWS), pg.evaluate(GUIDE)]; assert res['older_version_next_start'] == [False, False], res
    # missions stay classic and give spin back afterwards; a duel is spin
    pg.evaluate("()=>__carom.startMission(__carom.missions[0].id)"); pg.wait_for_timeout(200); res['mission'] = pg.evaluate(KIND); assert res['mission']['kind'] == 'classic' and res['mission']['e'] == .96 and res['mission']['tip'] is False, res
    pg.evaluate("()=>__carom.exitMission()"); pg.wait_for_timeout(150); res['after_mission'] = pg.evaluate(KIND)['kind']; assert res['after_mission'] == 'spin'
    b.close()
print(json.dumps(res, ensure_ascii=False)); print('errors', errors); assert not errors, errors; print('e2e32 ok')
