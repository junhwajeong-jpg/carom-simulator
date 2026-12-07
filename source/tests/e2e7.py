import json, threading, http.server, functools
from playwright.sync_api import sync_playwright
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8781), functools.partial(Quiet, directory='/home/claude/dist')); threading.Thread(target=srv.serve_forever, daemon=True).start()
res = {}; errors = []
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = c.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://localhost:8781/index.html'); pg.wait_for_timeout(400); pg.click('#guideClose')
    pg.click('#duelBtn'); pg.wait_for_timeout(80); pg.screenshot(path='/home/claude/tests/80_local_form.png'); pg.click('[data-act="first2"]'); pg.click('[data-act="close"]')
    for h, want in [(30, 1), (50, 1), (80, .8), (100, .8), (120, .5), (150, None), (300, None)]:
        pg.evaluate(f"()=>__carom.startDuel({h},{h},0)")
        out = []
        for a, pw in [(200, 60), (15, 35), (95, 90)]:
            r = pg.evaluate(f"""()=>{{__carom.setAim({a},{pw});const p=__carom.prediction,len=p.path1.reduce((s,q,i,arr)=>i?s+Math.hypot(q.x-arr[i-1].x,q.y-arr[i-1].y):0,0),end=p[p.length-1];
              __carom.shoot();__carom.finishNow();const d=__carom.duel,cb=__carom.engine.balls[__carom.lastShot.cue],dist=__carom.engine.distance[__carom.lastShot.cue];
              return {{share:p.share??null,ratio:p.total?+(len/p.total).toFixed(4):null,total:p.total?+p.total.toFixed(1):null,dist:+dist.toFixed(1),endToStop:+Math.hypot(cb.x-end.x,cb.y-end.y).toFixed(3),pts:p.length,path2:!!p.path2}}}}""")
            out.append(r)
            if pg.evaluate("()=>__carom.duel.over"): break
        res[h] = out; pg.evaluate("()=>__carom.exitDuel()")
    # random break option: both layouts appear
    firsts = set()
    for _ in range(12):
        pg.evaluate("()=>__carom.startDuel(150,150,2)"); firsts.add(pg.evaluate("()=>[__carom.duel.turn, +( __carom.engine.balls[0].x/306).toFixed(2), +(__carom.engine.balls[3].x/306).toFixed(2)].join('/')")); pg.evaluate("()=>__carom.exitDuel()")
    res['random_break'] = sorted(firsts)
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
