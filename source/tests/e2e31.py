# 4.10: the power bar of the spin engine (soft shots as before, full power 4.7 m/s: about one and a half times round the table),
# and the slip a hard-hit ball still has after the slide limit (it turns off an object ball as a really sliding ball would).
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site31'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 9011), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
# cue ball alone / after one hit: launch speed, cue-ball cushions, time
PLAY = """([pos,ang,pw])=>{__carom.setBalls(pos);__carom.setAim(ang,pw);__carom.setTip(0,0);__carom.shoot();const en=__carom.engine,c=en.balls[0],v0=Math.hypot(c.vx,c.vy);
  let n=0;while(en.moving()&&n++<400000)en.step(1/240);const r={v0:Math.round(v0),cue:en.events.filter(v=>v.type==='wall'&&v.i===0).length,all:en.cushionHits,t:+en.time.toFixed(2),hits:en.ballHits};__carom.finishNow();return r}"""
# direction of the cue ball 1200 mm after a hit (degrees off its line), engine driven directly, far from the cushions
TURN = """([speed,thick,back,limit])=>{const P=CaromSpinPhysics,D=61.5,off=(1-thick)*D,ob={x:5000,y:3000},cue={x:ob.x-back,y:ob.y+off};
  const e=new P([cue,ob],{...P.DEFAULTS,ballRestitution:.93,...(limit?{slideLimit:limit}:{})});e.width=10000;e.height=6000;e.radius=D/2;e.record=()=>{};e.launch(0,0,speed,{a:0,b:0});
  let n=0,hx=null,hy=null;while(e.moving()&&n++<400000){e.step(1/960);const c=e.balls[0];if(hx===null){if(e.ballHits){hx=c.x;hy=c.y;}continue;}if(Math.hypot(c.x-hx,c.y-hy)>=1200)return +(Math.atan2(c.y-hy,c.x-hx)*180/Math.PI).toFixed(1);}return null}"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://localhost:9011/index.html'); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350); (pg.check('#guideNever'), pg.click('#guideClose'))
    S = lambda expr, arg=None: pg.evaluate(expr, arg)
    assert S("()=>document.getElementById('verTag').textContent").startswith('v4.13'), S("()=>document.getElementById('verTag').textContent")
    # the curve itself
    cur = S("()=>[0,10,20,30,50,70,85,100].map(p=>Math.round(CaromSpinPhysics.speedOf(p)))"); res['speed_by_power_mm_s'] = dict(zip([0, 10, 20, 30, 50, 70, 85, 100], cur))
    assert cur[0] == 150 and cur[-1] == 4700 and all(x < y for x, y in zip(cur, cur[1:])), cur
    old = [150 + 72.5 * q for q in (10, 20, 30)]; assert all(abs(a - o) / o < .12 for a, o in zip(cur[1:4], old)), (cur, old)      # soft shots: within 12 % of the 4.9 speed
    # the app launches with it (spin engine), the classic engine keeps its own scale, missions too
    S("()=>__carom.setKind('spin')"); alone = [{'x': 1224, 'y': 612}, {'x': 300, 'y': 300}, {'x': 2100, 'y': 300}, {'x': 2100, 'y': 900}]
    res['launch_spin_100'] = S(PLAY, [alone, 37, 100])['v0']; assert res['launch_spin_100'] == 4700, res
    res['launch_spin_50'] = S(PLAY, [alone, 37, 50])['v0']; assert res['launch_spin_50'] == cur[4], res
    S("()=>__carom.setKind('classic')"); res['launch_classic_100'] = S(PLAY, [alone, 37, 100])['v0']; assert res['launch_classic_100'] == 3650, res
    S("()=>__carom.setKind('spin')")
    # the shot in the user's screenshot (match table, 185.63 deg, full power, a thin hit): the cue ball went twice round (8 cushions) in 4.9
    assert S("()=>__carom.setTable('big')"); pg.wait_for_timeout(100)
    W, H, D = 2840, 1420, 61.5
    import math
    def thin(th, ang=185.63, hit=(1125, 495), start=(2182, 392)):
        a = math.radians(ang); dx, dy = math.cos(a), -math.sin(a); off = -(1 - th) * D
        ob = {'x': hit[0] + dx * math.sqrt(D * D - off * off) - dy * off, 'y': hit[1] + dy * math.sqrt(D * D - off * off) + dx * off}
        return [{'x': start[0], 'y': start[1]}, ob, {'x': 0, 'y': 0, 'off': True}, {'x': 2600, 'y': 1300}]
    shots = {th: S(PLAY, [thin(th), 185.63, 100]) for th in (.2, .22, .24)}; res['screenshot_shot_100'] = shots
    assert all(v['hits'] >= 1 and 5 <= v['cue'] <= 7 for v in shots.values()), shots
    res['screenshot_shot_50'] = S(PLAY, [thin(.22), 185.63, 50]); assert 2 <= res['screenshot_shot_50']['cue'] <= 5, res
    assert S("()=>__carom.setTable('mid')"); pg.wait_for_timeout(100)
    # a hard-hit ball past the slide limit keeps the slip it really has: after a half-ball hit it turns as a really sliding ball does
    turn = {}
    for speed, back in ((4700, 1300), (4700, 2000), (3900, 1300), (2000, 1300)):
        turn[f'{speed} mm/s, {back} mm'] = {'now': S(TURN, [speed, .5, back, 0]), 'really_sliding': S(TURN, [speed, .5, back, 1e9])}
    res['turn_after_half_ball_deg_at_1200mm'] = turn
    for k, v in turn.items(): assert abs(v['now'] - v['really_sliding']) <= 2.5, (k, v)
    assert turn['4700 mm/s, 1300 mm']['now'] >= 46 and turn['2000 mm/s, 1300 mm']['now'] <= 36, turn        # hard: near the tangent line (60); soft: natural roll
    # missions: classic engine, classic speeds
    S("()=>__carom.startMission(__carom.missions[0].id)"); pg.wait_for_timeout(200)
    res['mission'] = S("()=>({classic:!(__carom.engine instanceof CaromSpinPhysics),e:__carom.engine.config.ballRestitution})"); assert res['mission'] == {'classic': True, 'e': .96}, res
    S("()=>__carom.exitMission()"); pg.wait_for_timeout(150)
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('errors', errors)
assert not errors, errors
print('e2e31 ok')
