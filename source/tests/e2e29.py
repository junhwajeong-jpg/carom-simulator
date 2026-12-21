# 4.8: a ball frozen on a cushion, hit dead on — the cue ball no longer springs back like a rubber ball.
# Reference from the table (cue speed about 3.8 m/s: 50 % on the classic bar, 66 % on the spin bar since 4.10): it goes back to the opposite long cushion and stops about halfway across.
# Ball elasticity is back at 0.93 (stop shots work again); missions keep their own physics.
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site29'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8991), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
H, R, D = 1224, 32.75, 65.5
SHOT = """([pos,ang,pw])=>{__carom.setBalls(pos);__carom.setAim(ang,pw);const y0=__carom.engine.balls[0].y;__carom.shoot();let vin=0,vback=0,hit=false;
  const en=__carom.engine,c=en.balls[0];for(let n=0;n<400000&&en.moving();n++){const pv=c.vy;en.step(1/480);if(!hit&&en.ballHits){hit=true;vin=pv;}if(hit&&c.vy<vback)vback=c.vy;}
  __carom.finishNow();return {y:c.y,back:Math.round(-100*vback/vin),cushions:en.events.filter(v=>v.type==='wall'&&v.i===0).length,ballHits:en.ballHits,e:en.config.ballRestitution}}"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://localhost:8991/index.html'); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350); (pg.check('#guideNever'), pg.click('#guideClose'))
    S = lambda expr, arg=None: pg.evaluate(expr, arg)
    frozen = lambda gap=0, back=400: [{'x': 1224, 'y': H - R - gap - D - back}, {'x': 1224, 'y': H - R - gap}, {'x': 300, 'y': 300}, {'x': 2100, 'y': 300}]
    share = lambda y: round((H - R - D - y) / (H - 2 * R - D), 2)     # 0: back where it struck the frozen ball, 1: the opposite long cushion
    def run(kind, pw, gap=0):
        S("(k)=>__carom.setKind(k)", kind); r = S(SHOT, [frozen(gap), 270, pw]); pg.wait_for_timeout(60); return {'back_pct': r['back'], 'cue_cushions': r['cushions'], 'stops_at': share(r['y']), 'e': r['e']}
    out = {}
    for kind in ('spin', 'classic'):
        mid = 66 if kind == 'spin' else 50
        out[kind] = {f'{pw}%': run(kind, pw) for pw in (30, mid, 85)}
        ref = out[kind][f'{mid}%']; assert ref['e'] == .93 and ref['cue_cushions'] == 1 and .3 <= ref['stops_at'] <= .7, (kind, ref)   # the reference shot
        assert all(v['back_pct'] <= 45 for v in out[kind].values()), (kind, out[kind])                                           # was 88 % (spin engine) before
        out[kind]['40 mm off the cushion, 50%'] = run(kind, 50, 40); assert out[kind]['40 mm off the cushion, 50%']['back_pct'] >= 60, out[kind]   # a ball clear of the cushion is not squeezed
    res['frozen_ball'] = out
    # follow beats the rebound, at any distance: the cue ball comes 4 diamonds to a red frozen on the short cushion, bounces back a
    # little, and its follow takes it forward into the cushion again (before 4.8 follow was dropped after 3.5 diamonds of travel)
    S("()=>__carom.setKind('spin')")
    SEQ = """([pos,ang,pw,ta,tb])=>{__carom.setBalls(pos);__carom.setTip(ta,tb);__carom.setAim(ang,pw);__carom.shoot();const en=__carom.engine,c=en.balls[0];let hx=null,minx=1e9,wall=false;
      for(let n=0;n<600000&&en.moving();n++){en.step(1/480);if(hx===null&&en.ballHits)hx=c.x;if(hx!==null&&!wall){if(en.events.some(v=>v.type==='wall'&&v.i===0))wall=true;else minx=Math.min(minx,c.x);}}
      const seq=en.events.filter(v=>v.i===0||v.j===0).map(v=>v.type==='ball'?'B'+(v.i===0?v.j:v.i):(v.axis==='x'?(v.side>0?'R':'L'):(v.side>0?'Bot':'Top'))).join(' ');__carom.finishNow();return {seq,back:Math.round(hx-minx)}}"""
    lay = lambda off: [{'x': 1100, 'y': 612 + off}, {'x': 2448 - R - .01, 'y': 612}, {'x': 1581, 'y': 141}, {'x': 300, 'y': 1100}]
    fol = {name: S(SEQ, [lay(6), 0, 45, 0, tb]) for name, tb in (('centre tip (the ball is rolling when it arrives)', 0), ('follow 2 tips', 2))}
    for v in fol.values(): assert v['seq'].startswith('B1 B1 R') and 0 < v['back'] < 400, fol
    # the shot in the user's diagram: almost full on the frozen red with follow and a little side — back a little, into the short
    # cushion, down to the bottom long cushion, up to the top long cushion, and on to the second red
    dia = S(SEQ, [lay(20), 0, 60, 1, 2]); pg.wait_for_timeout(100)
    res['follow_beats_rebound'] = {**fol, 'diagram_shot': dia}; assert dia['seq'].startswith('B1 B1 R Bot Top B2') and dia['back'] < 100, dia
    S("()=>__carom.setTip(0,0)")
    # a stop shot works again: the cue ball stays close (0.65 let it run on more than 80 cm)
    S("()=>__carom.setKind('spin')")
    stop = S("""()=>{__carom.setBalls([{x:300,y:900},{x:465.5,y:900},{x:2000,y:200},{x:2200,y:300}]);__carom.setAim(0,33);__carom.shoot();const en=__carom.engine,c=en.balls[0];let hx=null;
      for(let n=0;n<200000&&en.moving();n++){en.step(1/480);if(hx===null&&en.ballHits)hx=c.x;if(hx!==null&&(en.ballHits>1||Math.hypot(c.vx,c.vy)<1))break;}const d=c.x-hx;__carom.finishNow();return Math.round(d)}""")
    res['stop_shot_run_on_mm'] = stop; assert 0 <= stop <= 200, stop
    # missions: untouched (their own elasticity, no squeeze rule), so their answers still hold
    S("()=>__carom.setKind('classic')"); S("()=>__carom.startMission(__carom.missions[0].id)"); pg.wait_for_timeout(120)
    res['mission'] = {'e': S("()=>__carom.engine.config.ballRestitution"), 'wall_is_the_engines_own': S("()=>!Object.prototype.hasOwnProperty.call(__carom.engine,'resolveWall')")}
    S("()=>__carom.exitMission()"); pg.wait_for_timeout(100); res['mission']['practice_after'] = [S("()=>__carom.engine.config.ballRestitution"), S("()=>Object.prototype.hasOwnProperty.call(__carom.engine,'resolveWall')")]
    assert res['mission'] == {'e': .96, 'wall_is_the_engines_own': True, 'practice_after': [.93, True]}, res['mission']
    S("()=>__carom.startDuel(150,150,0,true,2,false,60)"); pg.wait_for_timeout(100); res['duel_e'] = S("()=>__carom.engine.config.ballRestitution"); S("()=>__carom.exitDuel()"); assert res['duel_e'] == .93
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('errors', errors)
assert not errors, errors
