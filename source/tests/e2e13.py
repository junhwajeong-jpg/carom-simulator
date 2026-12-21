# 2.8: the last shot's path disappears when the cue is turned; duel shows no ball labels, cards carry ball colours
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site13'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8821), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
TRAIL = "()=>[...document.querySelectorAll('#trails path')].some(p=>(p.getAttribute('d')||'').length>10)"
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = pg.evaluate
    pg.goto('http://localhost:8821/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose'))
    def shoot(a=33, pw=60): S(f"()=>{{__carom.setAim({a},{pw});__carom.shoot();__carom.finishNow()}}"); pg.wait_for_timeout(120)
    # free practice: path stays after the shot, goes with the +1 button
    shoot(); r = [S(TRAIL)]; pg.wait_for_timeout(3200); r.append(S(TRAIL)); pg.click('#aimL'); pg.wait_for_timeout(120); r.append(S(TRAIL)); res['free_button'] = r
    # replay brings it back; dragging the cue removes it at once; power change alone keeps it
    pg.click('#replay'); S("()=>__carom.finishNow()"); pg.wait_for_timeout(120); r = [S(TRAIL)]
    pg.click('#powerPlus'); pg.wait_for_timeout(100); r.append(S(TRAIL))
    box = pg.locator('#stage').bounding_box() if pg.locator('#stage').count() else pg.locator('.stage').bounding_box()
    cdp = c.new_cdp_session(pg); x0, y0 = box['x'] + box['width'] * .5, box['y'] + box['height'] * .5
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x0, 'y': y0}]}); pg.wait_for_timeout(60); r.append(S(TRAIL))
    for k in range(1, 6): cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x0 + 12 * k, 'y': y0 + 9 * k}]}); pg.wait_for_timeout(30)
    r.append(S(TRAIL)); cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); pg.wait_for_timeout(100); res['free_replay_power_touch_drag'] = r
    # next shot draws its own path again
    S("()=>{__carom.shoot()}"); pg.wait_for_timeout(500); r = [S("()=>__carom.state"), S(TRAIL)]; S("()=>__carom.finishNow()"); pg.wait_for_timeout(100); r.append(S(TRAIL)); res['next_shot'] = r
    # mission: same rule
    S("()=>__carom.startMission(__carom.missions[0].id)"); pg.wait_for_timeout(100); shoot(13, 20); r = [S(TRAIL)]; pg.click('#aimR'); pg.wait_for_timeout(100); r.append(S(TRAIL)); res['mission'] = r; S("()=>__carom.exitMission()")
    # duel: no labels on balls, colour dots on the cards and the strip
    S("()=>__carom.startDuel(30,30,0,true,2,false,0)"); pg.wait_for_timeout(200)
    res['duel_labels_visible'] = S("()=>[...document.querySelectorAll('.ball-label')].filter(t=>getComputedStyle(t).visibility!=='hidden').length")
    res['dots'] = S("()=>[...document.querySelectorAll('#duelCards .dcard')].map(n=>{const d=n.querySelector('.rb');const r=d.getBoundingClientRect();return [n.innerText.replace(/\\n/g,' '),getComputedStyle(d).backgroundColor,Math.round(r.width),d.classList.contains('on'),d.textContent]})")
    assert [x[1] for x in res['dots']] == ['rgb(241, 237, 224)', 'rgb(245, 189, 10)'] and [x[3] for x in res['dots']].count(True) == 1 and [x[4] for x in res['dots'] if x[3]] == ['0'] and [x[4] for x in res['dots'] if not x[3]] == [''], res['dots']   # each side's ball colour; the shooter's circle carries this inning's points
    res['strip'] = pg.inner_text('#mini'); pg.screenshot(path='/home/claude/tests/b0_duel.png')
    shoot(200, 50); r = [S(TRAIL)]; pg.click('#aimL'); pg.wait_for_timeout(100); r.append(S(TRAIL)); res['duel_trail'] = r
    S("()=>__carom.exitDuel()"); pg.wait_for_timeout(100); res['free_labels_back'] = S("()=>[...document.querySelectorAll('.ball-label')].filter(t=>getComputedStyle(t).visibility!=='hidden').map(t=>t.textContent)")
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
