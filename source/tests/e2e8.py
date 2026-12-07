import json, threading, http.server, functools
from playwright.sync_api import sync_playwright
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8785), functools.partial(Quiet, directory='/home/claude/dist')); threading.Thread(target=srv.serve_forever, daemon=True).start()
res = {}; errors = []
INFO = "()=>{const a=document.getElementById('app'),s=document.getElementById('stage').getBoundingClientRect(),t=document.querySelector('#scene, svg').getBoundingClientRect();return {app:[a.style.width,a.style.height],rot:a.classList.contains('rot'),wide:a.classList.contains('wide'),scale:+__carom.scale.toFixed(4),tableLongPx:Math.round(2448*__carom.scale),stage:[Math.round(s.width),Math.round(s.height)],vb:document.querySelector('#stage svg').getAttribute('viewBox')}}"
with sync_playwright() as p:
    b = p.chromium.launch()
    def open_(vp, screen=None, standalone=False, notch=False):
        c = b.new_context(viewport=vp, screen=screen or vp, device_scale_factor=2, has_touch=True, is_mobile=True)
        if standalone: c.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true})")
        pg = c.new_page(); pg.on('pageerror', lambda e: errors.append(str(e))); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
        pg.goto('http://localhost:8785/index.html'); pg.wait_for_timeout(400); pg.click('#guideClose')
        if notch: pg.add_style_tag(content='#app.rot{--sl:59px!important;--sr:34px!important}'); pg.evaluate("()=>window.dispatchEvent(new Event('resize'))"); pg.wait_for_timeout(250)
        return pg
    # iPhone 16 home-screen app: the height comes back 59pt short; the page should still use all 852pt
    pg = open_({'width': 393, 'height': 793}, {'width': 393, 'height': 852}, True, True); res['standalone_short_height'] = pg.evaluate(INFO)
    pg = open_({'width': 393, 'height': 793}, {'width': 393, 'height': 852}, False, True); res['before_fix_equivalent'] = pg.evaluate(INFO)
    # true full-screen portrait iPhone 16 and the wide toggle
    pg = open_({'width': 393, 'height': 852}, None, False, True); a = pg.evaluate(INFO); pg.screenshot(path='/home/claude/tests/82_i16_normal.png')
    pg.click('#wideBtn'); pg.wait_for_timeout(300); w = pg.evaluate(INFO); pg.screenshot(path='/home/claude/tests/83_i16_wide.png')
    res['iphone16_full'] = a; res['iphone16_wide'] = w; res['wide_gain_pct'] = round(100 * (w['scale'] / a['scale'] - 1), 1)
    pg.evaluate("()=>{__carom.setAim(30,50);__carom.shoot();__carom.finishNow()}"); res['wide_shot_ok'] = pg.evaluate("()=>__carom.state") == 'finished'
    pg.reload(); pg.wait_for_timeout(400); res['wide_persisted'] = pg.evaluate(INFO)['wide']
    pg.click('#wideBtn'); pg.wait_for_timeout(200); res['wide_off_scale_back'] = pg.evaluate(INFO)['scale'] == a['scale']
    for name, vp in [('iPhone SE 375x667', {'width': 375, 'height': 667}), ('Galaxy 360x800', {'width': 360, 'height': 800}), ('landscape 844x390', {'width': 844, 'height': 390}), ('tablet 820x1180', {'width': 820, 'height': 1180})]:
        pg = open_(vp); x = pg.evaluate(INFO); pg.click('#wideBtn'); pg.wait_for_timeout(250); y = pg.evaluate(INFO); res[name] = [x['tableLongPx'], y['tableLongPx'], f"+{round(100 * (y['scale'] / x['scale'] - 1), 1)}%"]
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
