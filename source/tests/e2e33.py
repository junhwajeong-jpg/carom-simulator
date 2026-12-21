# 4.12: free practice on the match table is judged as three-cushion (it was judged as four-ball: both balls = a point).
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site33'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 9031), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
OPEN = "[{x:710,y:892.5},{x:2130,y:710},{x:-999,y:-999,off:true},{x:710,y:710}]"
# look for a shot of a wanted kind with the engine itself, then play it through the app
FIND = """([pos,want])=>{const P=CaromSpinPhysics;for(let ang=0;ang<360;ang+=1.5)for(const pw of [30,45,60,80,100]){
  const e=new P(pos.map(q=>({...q})),{...__carom.cfg});e.width=__carom.engine.width;e.height=__carom.engine.height;e.radius=__carom.engine.radius;e.record=()=>{};e.launch(0,ang,P.speedOf(pw),{a:0,b:0});
  let n=0;while(e.moving()&&n++<200000)e.step(1/240);let w=0;const hit=[];let w2=-1;for(const v of e.events){if(v.type==='wall'){if(v.i===0&&hit.length<2)w++;continue;}if(v.i!==0&&v.j!==0)continue;const o=v.i===0?v.j:v.i;if(!hit.includes(o)){hit.push(o);if(hit.length===2)w2=w;}}
  const kind=hit.length===2?(w2>=3?'point':'both_short'):hit.length===1?'one':'none';if(kind===want)return {ang,pw,w:hit.length===2?w2:w};}return null}"""
PLAY = """([ang,pw])=>{__carom.setAim(ang,pw);__carom.setTip(0,0);__carom.shoot();__carom.finishNow();return {face:__carom.faceKey,toast:document.getElementById('toast').textContent,title:document.getElementById('shotReportTitle').textContent,mini:document.getElementById('mini').textContent,r:__carom.freeResult}}"""
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://localhost:9031/index.html'); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350); pg.check('#guideNever'); pg.click('#guideClose')
    S = lambda expr, arg=None: pg.evaluate(expr, arg)
    assert S("()=>__carom.setTable('big')"); pg.wait_for_timeout(120)
    pos = S(f"()=>{OPEN}")
    for want in ('both_short', 'point', 'one', 'none'):
        S(f"()=>__carom.setBalls({OPEN})"); f = S(FIND, [pos, want]); assert f, want
        r = S(PLAY, [f['ang'], f['pw']]); res['big_' + want] = {'found': f, **r}
    assert res['big_both_short']['face'] == 'fail' and res['big_both_short']['r']['ok'] is False and res['big_both_short']['toast'].startswith('무득점 · 쿠션') and '3회 필요' in res['big_both_short']['toast'], res['big_both_short']     # both balls, too few cushions: no point (4.11 called it a point or a foul)
    assert res['big_point']['face'] == 'score' and res['big_point']['r']['ok'] is True and res['big_point']['toast'].startswith('3쿠션 득점') and res['big_point']['r']['cushions'] >= 3, res['big_point']       # the other cue ball is a target, not a foul
    assert res['big_one']['face'] == 'fail' and '공 하나만' in res['big_one']['toast'] and res['big_none']['face'] == 'fail' and '헛침' in res['big_none']['toast'], (res['big_one'], res['big_none'])
    assert all('수구 쿠션' in res['big_' + k]['mini'] for k in ('both_short', 'point', 'one', 'none')), res
    # the medium table keeps the four-ball point: both reds, and the other cue ball is a foul
    assert S("()=>__carom.setTable('mid')"); pg.wait_for_timeout(120)
    MID = "[{x:600,y:612},{x:1000,y:640},{x:1500,y:500},{x:300,y:200}]"
    FIND4 = """([pos,want])=>{const P=CaromSpinPhysics;for(let ang=0;ang<360;ang+=1)for(const pw of [40,60,80]){
      const e=new P(pos.map(q=>({...q})),{...__carom.cfg});e.record=()=>{};e.launch(0,ang,P.speedOf(pw),{a:0,b:0});let n=0;while(e.moving()&&n++<200000)e.step(1/240);
      const hit=new Set();for(const v of e.events){if(v.type!=='ball'||(v.i!==0&&v.j!==0))continue;hit.add(v.i===0?v.j:v.i);}
      const kind=hit.has(3)?'other_cue':hit.has(1)&&hit.has(2)?'both_reds':'x';if(kind===want)return {ang,pw};}return null}"""
    mid = S(f"()=>{MID}")
    f = S(FIND4, [mid, 'both_reds']); assert f; S(f"()=>__carom.setBalls({MID})"); r = S(PLAY, [f['ang'], f['pw']]); res['mid_both_reds'] = r
    assert r['face'] == 'score' and r['r']['ok'] is True and r['r']['three'] is False and r['toast'].startswith('샷 완료') and '수구 쿠션' not in r['mini'], r
    f = S(FIND4, [mid, 'other_cue']); assert f; S(f"()=>__carom.setBalls({MID})"); r = S(PLAY, [f['ang'], f['pw']]); res['mid_other_cue_ball'] = r; assert r['face'] == 'fail' and r['r']['ok'] is False, r
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1)[:2600]); print('errors', errors); assert not errors, errors; print('e2e33 ok')
