# 3.5 (gathering for the next shot added) / 3.4: practice answers in two kinds — four-ball (strictly fewest cushions first, direct shots scanned by thickness) and closing three-cushion; all must really score
import json, shutil, threading, http.server, functools, pathlib, random, time
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site18'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8871), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
SPREAD = "()=>{const b=__carom.engine.balls,c=__carom.lastShot.cue,g=(i,j)=>Math.hypot(b[i].x-b[j].x,b[i].y-b[j].y);return Math.max(g(c,1),g(c,2),g(1,2))}"
JUDGE = "()=>{const ev=__carom.engine.events,c=__carom.lastShot.cue;let foul=false,cu=0;const h=[];for(const e of ev){if(e.type==='wall'){if(e.i===c&&h.length<2)cu++;continue}if(e.i!==c&&e.j!==c)continue;const o=e.i===c?e.j:e.i;if(o===3-c)foul=true;else if(!h.includes(o))h.push(o)}return [!foul&&h.length===2,cu]}"
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = pg.evaluate
    pg.goto('http://localhost:8871/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose')); pg.evaluate("()=>__carom.setGather(true)")   # 4.3: gathering belongs to a helper; this test is about the gathering answers
    res['buttons'] = [pg.inner_text('#answerBtn'), pg.inner_text('#answerBtn3'), pg.is_visible('#answerBtn'), pg.is_visible('#answerBtn3'), S("()=>{const a=document.getElementById('answerBtn3').getBoundingClientRect(),m=document.getElementById('missionBtn').getBoundingClientRect();return a.bottom<=m.top}")]
    def solve(btn):
        pg.click(btn); t = time.time(); pg.wait_for_timeout(60)
        while S("()=>__carom.solving") and time.time() - t < 60: pg.wait_for_timeout(80)
        return round(time.time() - t, 2)
    def check(btn, n_expected_type):
        sec = solve(btn); a = S("()=>__carom.answers"); rows = []
        if not a: return {'s': sec, 'none': pg.inner_text('#toast')[:30]}
        for i in range(len(a['list'])):
            if i: pg.click(btn); pg.wait_for_timeout(100)
            cur = S("()=>__carom.answers"); f = cur['list'][cur['at']]
            S("()=>{__carom.shoot();__carom.finishNow()}"); pg.wait_for_timeout(80); ok, cu = S(JUDGE); sp = S(SPREAD)
            rows.append([f['w1'] + f['w2'], round(f['width'], 2), f['pw'], [f['ta'], f['tb']], ok, cu == f['w1'] + f['w2'] and abs(sp - f['spread']) < 1, round(f['spread'] / 10), f['width'] < 0.1, f['spread']]); pg.click('#restore'); pg.wait_for_timeout(100)
        return {'s': sec, 'ms': a['ms'], 'type': a['type'], 'rows': rows}
    r4 = check('#answerBtn', 'four'); res['default_four'] = r4; res['toast_four'] = pg.inner_text('#toast')[:70]; pg.screenshot(path='/home/claude/tests/h0_four.png')
    r3 = check('#answerBtn3', 'cush'); res['default_cush'] = r3; res['labels'] = [pg.inner_text('#answerBtn'), pg.inner_text('#answerBtn3')]
    pg.click('#answerBtn3'); pg.wait_for_timeout(150); pg.screenshot(path='/home/claude/tests/h1_cush.png'); res['toast_cush'] = pg.inner_text('#toast')[:80]
    # switching back to four-ball reuses the cache (fast)
    t = time.time(); pg.click('#answerBtn'); pg.wait_for_timeout(50)
    while S("()=>__carom.solving") and time.time() - t < 30: pg.wait_for_timeout(40)
    res['switch_back'] = [round(time.time() - t, 2), S("()=>__carom.answers.type"), pg.inner_text('#answerBtn')]
    S("(p)=>__carom.setBalls(p)", [{'x': 2006, 'y': 418}, {'x': 955, 'y': 405}, {'x': 442, 'y': 135}, {'x': 1005, 'y': 852}]); pg.wait_for_timeout(80)
    far = check('#answerBtn', 'four'); res['far_layout'] = far; res['far_first_is_direct'] = far['rows'][0][0] == 0 and far['rows'][0][4] and far['rows'][0][5]
    pg.click('#answerBtn'); pg.wait_for_timeout(120); res['far_toast'] = pg.inner_text('#toast')[:90]; pg.screenshot(path='/home/claude/tests/i0_far.png')
    random.seed(11); stats = []; bad = 0
    for k in range(12):
        pos = []
        while len(pos) < 4:
            x, y = random.uniform(120, 2328), random.uniform(120, 1104)
            if all((x - q[0]) ** 2 + (y - q[1]) ** 2 > 90 ** 2 for q in pos): pos.append((x, y))
        S("(p)=>__carom.setBalls(p)", [{'x': q[0], 'y': q[1]} for q in pos]); pg.wait_for_timeout(60)
        a = check('#answerBtn', 'four'); c3 = check('#answerBtn3', 'cush')
        rows = a.get('rows', []); cs = [(r[0], r[8]) for r in rows if not r[7]]; hairs = [r[7] for r in rows]
        srt = cs == sorted(cs) and hairs == sorted(hairs); allok = all(r[4] and r[5] for r in rows) and all(r[4] and r[5] and r[0] >= 3 for r in c3.get('rows', []))
        bad += 0 if (srt and allok) else 1
        if not (srt and allok): res.setdefault('bad_detail', []).append([k, rows, c3.get('rows')])
        stats.append([a['s'], [[r[0], r[1], r[2], r[6]] for r in rows], c3['s'], [[r[0], r[1]] for r in c3.get('rows', [])] or c3.get('none'), srt, allok])
    res['random'] = stats; res['random_bad'] = bad
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
