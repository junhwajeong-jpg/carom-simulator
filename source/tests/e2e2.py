import json, subprocess, sys, time, shutil, threading, http.server, functools, pathlib, math, re
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8765), functools.partial(Quiet, directory=str(SITE)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = 'http://localhost:8765/index.html'
errors = []; res = {}
S = lambda pg, expr: pg.evaluate(expr)
def new(p, w, h):
    b = p.chromium.launch(); c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(500); return b, pg
def to_screen(pg, x, y):
    r = pg.evaluate("()=>{const r=document.getElementById('stage').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}"); vb = [-150, -150, 2748, 1524]
    s = min(r[2] / vb[2], r[3] / vb[3]); return (r[0] + (x - vb[0]) * s + (r[2] - vb[2] * s) / 2, r[1] + (y - vb[1]) * s + (r[3] - vb[3] * s) / 2)
with sync_playwright() as p:
    b, pg = new(p, 844, 390)
    # ---- first-run guide
    res['guide_first'] = S(pg, "()=>!document.getElementById('guide').hidden"); pg.screenshot(path='/home/claude/tests/30_guide.png')
    (pg.check('#guideNever'), pg.click('#guideClose')); pg.reload(); pg.wait_for_timeout(400); res['guide_second'] = S(pg, "()=>!document.getElementById('guide').hidden")
    pg.click('#menu'); pg.click("#tabs button[data-tab=help]"); res['guide_from_menu'] = S(pg, "()=>!document.getElementById('guide').hidden"); (pg.check('#guideNever'), pg.click('#guideClose'))
    # ---- only the cue ball's trail is drawn
    S(pg, "()=>{__carom.setAim(20,60);__carom.shoot();__carom.finishNow()}"); pg.wait_for_timeout(100)
    res['trails'] = S(pg, "()=>[...document.querySelectorAll('#trails path')].map(p=>p.getAttribute('d').length>0)")
    res['moved_balls'] = S(pg, "()=>__carom.engine.distance.map(d=>d>1)"); pg.screenshot(path='/home/claude/tests/31_cue_trail_only.png')
    # ---- large magnifier while placing
    pg.click('#restore'); pg.click('#placeMode'); a = to_screen(pg, 1836, 612); t = to_screen(pg, 1500, 500)
    pg.mouse.move(*a); pg.mouse.down()
    for i in range(1, 16): pg.mouse.move(a[0] + (t[0] - a[0]) * i / 15, a[1] + (t[1] - a[1]) * i / 15)
    pg.wait_for_timeout(120); res['loupe_place'] = S(pg, "()=>{const l=document.getElementById('loupe'),r=l.getBoundingClientRect();return [l.hidden,Math.round(r.width),l.className,document.getElementById('loupeLabel').textContent]}")
    pg.screenshot(path='/home/claude/tests/32_big_loupe.png'); pg.mouse.up()
    pg.click("#placeBar button[data-dx='1']"); pg.wait_for_timeout(80); res['loupe_nudge'] = S(pg, "()=>!document.getElementById('loupe').hidden")
    pg.click('#shotMode'); free_before = S(pg, "()=>__carom.engine.balls.map(b=>[b.x,b.y])")
    # ---- missions: list, fail flow, answer, success, level
    pg.click('#missionBtn'); pg.wait_for_timeout(120); pg.screenshot(path='/home/claude/tests/33_mission_list.png')
    res['mission_count'] = S(pg, "()=>__carom.missions.length"); res['level0'] = S(pg, "()=>__carom.level")
    res['locked_200'] = S(pg, "()=>{document.querySelector('[data-course=\"200\"]').click();return document.getElementById('missionBody').innerText.slice(0,120)}")
    pg.click('[data-course="150"]'); pg.click('[data-mission="150-back-1"]'); pg.wait_for_timeout(150)
    res['in_mission'] = S(pg, "()=>[__carom.mission.id, document.getElementById('goal').innerText, document.getElementById('placeMode').disabled]")
    pg.screenshot(path='/home/claude/tests/34_mission_start.png')
    fails = []
    for k in range(3):
        S(pg, "()=>{__carom.setAim(__carom.mission.sol.a+90,50);__carom.shoot();__carom.finishNow()}"); pg.wait_for_timeout(60)
        fails.append(S(pg, "()=>[__carom.verdict.ok, document.getElementById('mresultText').textContent, document.getElementById('mAnswer').disabled, document.getElementById('mAnswer').textContent]"))
        if k == 0: pg.screenshot(path='/home/claude/tests/35_mission_fail.png')
        if k < 2: pg.click('#mRetry')
    res['fails'] = fails
    pg.click('#mAnswer'); pg.wait_for_timeout(60); res['answer_applied'] = S(pg, "()=>[__carom.angle===__carom.mission.sol.a, __carom.power===__carom.mission.sol.p, __carom.state]")
    # real UI shot for the success path: tap shot (arm), tap again (fire), wait for the real-time run
    pg.click('#shoot'); pg.wait_for_timeout(60); pg.click('#shoot'); pg.wait_for_timeout(200); res['running'] = S(pg, "()=>__carom.state")
    S(pg, "()=>__carom.finishNow()"); pg.wait_for_timeout(80)
    res['success'] = S(pg, "()=>[__carom.verdict.ok, document.getElementById('mresultText').textContent, __carom.progress.done['150-back-1']]"); pg.screenshot(path='/home/claude/tests/36_mission_success.png')
    pg.click('#mNext'); pg.wait_for_timeout(80); res['next'] = S(pg, "()=>__carom.mission.id")
    # ---- every mission: stored answer must pass in the app itself; a first-try clear gives 3 stars
    out = S(pg, """()=>{const bad=[];let ups=[];for(const m of __carom.missions){if(m.id==='150-back-1')continue;__carom.startMission(m.id);__carom.setAim(m.sol.a,m.sol.p);__carom.shoot();__carom.finishNow();const v=__carom.verdict;if(!v||!v.ok||v.stars!==3)bad.push([m.id,v&&v.why]);if(v&&v.levelUp)ups.push([m.id,v.levelUp]);}return {bad,ups,level:__carom.level,done:Object.keys(__carom.progress.done).length}}""")
    res['all_missions'] = out
    # wrong shots must fail: answer + 5 degrees on every mission (should pass only by luck)
    res['off_by_5deg_pass'] = S(pg, """()=>{let n=0;for(const m of __carom.missions){__carom.startMission(m.id);__carom.setAim(m.sol.a+5,m.sol.p);__carom.shoot();__carom.finishNow();if(__carom.verdict.ok)n++;}return n}""")
    # preview aid per course
    aids = {}
    for mid in ['150-c1-1', '200-c1-1', '300-c1-1']:
        S(pg, f"()=>__carom.startMission('{mid}')"); pg.wait_for_timeout(80)
        aids[mid] = S(pg, "()=>[document.getElementById('pv1').getAttribute('visibility'), document.getElementById('pv2').getAttribute('d').length>0, document.getElementById('ghost1').getAttribute('visibility'), document.getElementById('ghost2').getAttribute('visibility')]")
    res['aids'] = aids; pg.screenshot(path='/home/claude/tests/37_mission_300_no_preview.png')
    pg.click('#missionBtn'); pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/38_mission_list_done.png'); pg.click('#freePlay'); pg.wait_for_timeout(80)
    free_after = S(pg, "()=>__carom.engine.balls.map(b=>[b.x,b.y])"); res['free_layout_restored'] = free_before == free_after; res['mission_null'] = S(pg, "()=>__carom.mission===null")
    pg.reload(); pg.wait_for_timeout(400); res['progress_persist'] = S(pg, "()=>[Object.keys(__carom.progress.done).length, __carom.level.name]")
    # ---- update flow: a newer file appears on the server
    res['sw'] = S(pg, "async()=>{const r=await navigator.serviceWorker.getRegistration();return !!r}")
    old = S(pg, "()=>document.querySelector('meta[name=app-build]').content")
    f = SITE / 'index.html'; f.write_text(f.read_text(encoding='utf-8').replace(f'name="app-build" content="{old}"', 'name="app-build" content="newbuild1"'), encoding='utf-8')
    pg.click('#menu'); pg.click("#tabs button[data-tab=info]"); pg.wait_for_timeout(80); pg.screenshot(path='/home/claude/tests/39_info_update.png')
    pg.click('#checkUpdate'); pg.wait_for_timeout(2500)
    res['update_manual'] = [old, S(pg, "()=>document.querySelector('meta[name=app-build]').content")]
    # automatic: next change is picked up by simply opening the app again (network-first page)
    f.write_text(f.read_text(encoding='utf-8').replace('content="newbuild1"', 'content="newbuild2"'), encoding='utf-8')
    pg.reload(); pg.wait_for_timeout(800); res['update_on_launch'] = S(pg, "()=>document.querySelector('meta[name=app-build]').content")
    # banner for a session left open
    f.write_text(f.read_text(encoding='utf-8').replace('content="newbuild2"', 'content="newbuild3"'), encoding='utf-8')
    pg.wait_for_timeout(4500); res['update_banner'] = S(pg, "()=>!document.getElementById('updbar').hidden"); pg.screenshot(path='/home/claude/tests/40_update_banner.png')
    pg.click('#applyUpdate'); pg.wait_for_timeout(1500); res['update_banner_apply'] = S(pg, "()=>document.querySelector('meta[name=app-build]').content")
    # offline: server stopped, app must still open from the cache
    srv.shutdown(); srv.server_close(); pg.reload(); pg.wait_for_timeout(4500)
    res['offline_open'] = S(pg, "()=>!!window.__carom && __carom.missions.length")
    b.close()
with sync_playwright() as p:
    # portrait (rotation lock): mission list scroll by dragging over tiles
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8766), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    URL = 'http://localhost:8766/index.html'
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = c.new_page()
    pg.on('pageerror', lambda e: errors.append(str(e))); pg.goto(URL); pg.wait_for_timeout(500); pg.screenshot(path='/home/claude/tests/41_portrait_guide.png'); (pg.check('#guideNever'), pg.click('#guideClose'))
    pg.click('#missionBtn'); pg.wait_for_timeout(100)
    r = pg.evaluate("()=>{const r=document.getElementById('missionBody').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}")
    # app 'up' is the physical right in the rotated layout: drag toward physical right-to-left = scroll down
    x0, y0 = r[0] + r[2] * .25, r[1] + r[3] * .5; pg.mouse.move(x0, y0); pg.mouse.down()
    for i in range(1, 13): pg.mouse.move(x0 + i * 10, y0)
    pg.mouse.up(); pg.wait_for_timeout(80)
    res['rot_scroll'] = S(pg, "()=>[document.getElementById('missionBody').scrollTop, __carom.mission===null]"); pg.screenshot(path='/home/claude/tests/42_portrait_missions.png')
    b.close(); srv.shutdown()
res['errors'] = errors
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
