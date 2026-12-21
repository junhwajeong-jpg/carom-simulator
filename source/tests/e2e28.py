# 4.7: thickness readout (100 % full … 1 % graze), no cue-ball speed readout, ball elasticity default (0.93 since 4.8; missions keep 0.96),
# 60 s turn limit by default, light travelling round the neon rim.
import json, math, shutil, threading, http.server, functools, pathlib, time
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site28'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8981), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(w=844, h=390, init=None, **kw):
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True, **kw)
        if init: c.add_init_script(init)
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8981/index.html'); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350)
        if pg.is_visible('#guideClose'): (pg.check('#guideNever'), pg.click('#guideClose'))
        return pg
    pg = page(); S = lambda expr, arg=None: pg.evaluate(expr, arg)
    # ---- thickness: 1 - (how far the cue ball's line passes from the other ball's centre) / ball diameter
    S("()=>__carom.setBalls([{x:600,y:600},{x:1400,y:600},{x:2100,y:1100},{x:2200,y:200}])")
    rows = []
    for ang in [0, .5, 1.2, 2.0, 2.6, 3.5, 4.2, 4.6, 4.68, 5.2, 90]:
        S("(a)=>__carom.setAim(a,50)", ang); pg.wait_for_timeout(50)
        want = 1 - 800 * math.sin(math.radians(ang)) / 65.5; want = want if 0 <= want <= 1 and ang < 90 else None
        rows.append([ang, pg.inner_text('#thickOut'), S("()=>__carom.prediction.thick"), want])
    res['thickness'] = [[a, t, None if v is None else round(v, 4), None if w is None else round(w, 4)] for a, t, v, w in rows]
    for a, t, v, w in rows:
        if w is None: assert v is None and t == '두께 –', (a, t, v)
        else: assert abs(v - w) < .004 and t == f'두께 {max(1, round(v * 100))}%', (a, t, v, w)
    assert rows[0][1] == '두께 100%' and rows[8][1] == '두께 1%' and S("()=>document.getElementById('thickOut').classList.contains('none')"), rows   # 90 deg: no ball in the way
    # both engines, both cue balls; after a cushion first; and it follows the fine-aim buttons
    S("()=>__carom.setAim(2,50)"); pg.wait_for_timeout(50); t0 = pg.inner_text('#thickOut'); pg.click('#aimL'); pg.wait_for_timeout(120); t1 = pg.inner_text('#thickOut')
    S("()=>__carom.setKind('spin')"); S("()=>__carom.setAim(2,50)"); pg.wait_for_timeout(60); t2 = [pg.inner_text('#thickOut'), S("()=>__carom.prediction.thick")]
    S("()=>__carom.setKind('classic')")
    S("()=>__carom.setBalls([{x:600,y:900},{x:1400,y:900},{x:2100,y:300},{x:2200,y:200}])"); bank = None
    for k in range(200, 700):   # aim up at the long cushion so that the cue ball comes back down on red 1
        S("(a)=>__carom.setAim(a,60)", k / 10); pv = S("()=>({t:__carom.prediction.thick,k:__carom.prediction.map(q=>q.kind)})")
        if pv['k'][:3] == ['start', 'wall', 'ball'] and pv['t'] is not None: bank = [k / 10, pv['t'], pg.inner_text('#thickOut')]; break
    res['thickness_more'] = {'fine_aim_changes_it': [t0, t1], 'spin_engine': t2, 'cushion_first': bank}
    assert t0 == '두께 57%' and t1 != t0 and t2[0] == '두께 57%' and bank and bank[2].startswith('두께 ') and bank[2] != '두께 –', res['thickness_more']
    pg.click('#placeMode'); pg.wait_for_timeout(100); res['place_mode'] = pg.inner_text('#thickOut') if pg.is_visible('#thickOut') else 'hidden'; pg.click('#shotMode'); pg.wait_for_timeout(80)
    assert res['place_mode'] in ('두께 –', 'hidden'), res['place_mode']
    # while the shot runs there is nothing to read, and no speed anywhere
    S("()=>__carom.setBalls([{x:600,y:600},{x:1400,y:600},{x:2100,y:1100},{x:2200,y:200}])"); S("()=>{__carom.setAim(2,70);__carom.shoot()}"); pg.wait_for_timeout(250)
    res['running'] = {'thick': pg.inner_text('#thickOut'), 'mini': pg.inner_text('#mini'), 'speed_cell': S("()=>!!document.getElementById('liveSpeed')"), 'page_says_m_per_s': S("()=>document.getElementById('app').innerText.includes('m/s')||document.getElementById('sheetBody').innerText.includes('m/s')||document.getElementById('sheetBody').innerText.includes('수구 속도')")}
    S("()=>__carom.finishNow()"); pg.wait_for_timeout(150)
    assert res['running']['thick'] == '두께 –' and 'm/s' not in res['running']['mini'] and not res['running']['speed_cell'] and not res['running']['page_says_m_per_s'], res['running']
    # ---- ball elasticity: 0.65 in practice (both engines) and in duels; a mission plays at 0.96 and gives the practice value back
    e = "()=>__carom.engine.config.ballRestitution"
    d = {'classic': S(e)}; S("()=>__carom.setKind('spin')"); d['spin'] = S(e)
    S("()=>__carom.startDuel(150,150,0,true,2,false,60)"); pg.wait_for_timeout(100); d['duel'] = S(e); S("()=>__carom.exitDuel()"); S("()=>__carom.setKind('classic')")
    S("()=>__carom.startMission(__carom.missions[0].id)"); pg.wait_for_timeout(120); d['mission'] = S(e); S("()=>__carom.exitMission()"); pg.wait_for_timeout(100); d['after_mission'] = S(e)
    pg.click('#menu'); pg.wait_for_timeout(150)
    res['elasticity'] = d; assert d == {'classic': .93, 'spin': .93, 'duel': .93, 'mission': .96, 'after_mission': .93}, d
    pg.close()
    # settings saved by an earlier version: the old default moves to 0.65, a value the player chose stays, and it happens once
    KEY = [l for l in (ROOT / 'src/app.template.html').read_text(encoding='utf-8').splitlines() if "const KEY = '" in l][0].split("const KEY = '")[1].split("'")[0]
    def boot(saved):
        q = page(init=f"if(!sessionStorage.getItem('seeded')){{sessionStorage.setItem('seeded','1');localStorage.setItem({json.dumps(KEY)},{json.dumps(json.dumps(saved))});}}")
        out = q.evaluate("()=>{const c=__carom.engine.config.ballRestitution;__carom.setKind('spin');const s=__carom.engine.config.ballRestitution;__carom.setKind('classic');return [c,s]}")
        q.evaluate("()=>__carom.setAim(11,41)"); q.wait_for_timeout(700); q.reload(); q.wait_for_function("()=>window.__carom"); q.wait_for_timeout(300)
        out2 = q.evaluate("()=>{const c=__carom.engine.config.ballRestitution;__carom.setKind('spin');const s=__carom.engine.config.ballRestitution;return [c,s]}"); q.close(); return [out, out2]
    base = {'v': 1, 'sv': 2, 'positions': [{'x': 600, 'y': 600}, {'x': 1400, 'y': 600}, {'x': 2100, 'y': 1100}, {'x': 2200, 'y': 200}], 'cue': 0, 'angle': 10, 'power': 40, 'kind': 'classic', 'kv': 1, 'tip': [0, 0]}
    sp = {'ballRestitution': .95, 'cushionRestitution': .95, 'cushionGrip': .16, 'slideFriction': .2, 'rollFriction': .006, 'slideLimit': 0}
    cl = lambda e: {'ballRestitution': e, 'cushionRestitution': .84, 'friction': .012}
    res['saved_settings'] = {'before_4.7_old_defaults': boot({**base, 'cfg': cl(.96), 'spin': sp}),
                             'before_4.7_chosen_0.65_stays': boot({**base, 'cfg': cl(.65), 'spin': {**sp, 'ballRestitution': .65}}),
                             'chosen_values_stay': boot({**base, 'cfg': cl(.9), 'spin': {**sp, 'ballRestitution': .8}}),
                             'from_4.7_its_default_0.65': boot({**base, 'dv': 2, 'cfg': cl(.65), 'spin': {**sp, 'ballRestitution': .65}}),
                             'from_4.7_set_back_to_0.96': boot({**base, 'dv': 2, 'cfg': cl(.96), 'spin': sp}),
                             'from_4.8_chosen_0.65_stays': boot({**base, 'dv': 3, 'cfg': cl(.65), 'spin': {**sp, 'ballRestitution': .65}})}
    assert res['saved_settings'] == {'before_4.7_old_defaults': [[.93, .93], [.93, .93]], 'before_4.7_chosen_0.65_stays': [[.65, .65], [.65, .65]], 'chosen_values_stay': [[.9, .8], [.9, .8]],
                                     'from_4.7_its_default_0.65': [[.93, .93], [.93, .93]], 'from_4.7_set_back_to_0.96': [[.96, .95], [.96, .95]], 'from_4.8_chosen_0.65_stays': [[.65, .65], [.65, .65]]}, res['saved_settings']
    # ---- turn limit: 60 s when the form opens for the first time
    pg = page(); S = lambda expr, arg=None: pg.evaluate(expr, arg)
    pg.click('#duelBtn'); pg.wait_for_timeout(120); res['limit_default'] = [pg.inner_text('.duelrow:has([data-act="lim+"]) strong'), S("()=>__carom.duelSet.limit")]; pg.click('[data-act="mode-host"]'); pg.wait_for_timeout(80); res['limit_default'].append(pg.inner_text('.duelrow:has([data-act="lim+"]) strong')); pg.click('[data-act="close"]')
    assert res['limit_default'] == ['60초', 60, '60초'], res['limit_default']
    # ---- neon: the moving light sits on the rim tube, turns, and takes no touches
    geo = "()=>{const n=document.getElementById('neonSpin'),a=n.getBoundingClientRect(),r=document.querySelector('#neonRim rect:nth-child(3)').getBoundingClientRect(),i=n.firstElementChild,cs=getComputedStyle(i);return {off:[a.left-r.left,a.top-r.top,a.right-r.right,a.bottom-r.bottom].map(v=>+v.toFixed(1)),ring:parseFloat(getComputedStyle(n).paddingLeft),anim:cs.animationName,dur:cs.animationDuration,m:cs.transform,pe:getComputedStyle(n).pointerEvents,covers:i.getBoundingClientRect().width>=Math.hypot(a.width,a.height)-2}}"
    g1 = S(geo); pg.wait_for_timeout(700); g2 = S(geo)
    S("()=>document.getElementById('wideBtn').click()"); pg.wait_for_timeout(300); g3 = S(geo); S("()=>document.getElementById('wideBtn').click()"); pg.wait_for_timeout(200)
    res['neon'] = {'offset_px': g1['off'], 'ring_px': g1['ring'], 'anim': [g1['anim'], g1['dur']], 'turning': g1['m'] != g2['m'], 'touch': g1['pe'], 'covers_corners': g1['covers'], 'offset_in_wide_view': g3['off']}
    assert all(abs(v) <= 3 for v in g1['off']) and all(abs(v) <= 3 for v in g3['off']) and g1['anim'] == 'neonspin' and res['neon']['turning'] and g1['pe'] == 'none' and g1['covers'], res['neon']
    # a shot is not slowed down by it: frames keep coming while the balls roll
    S("()=>{__carom.setAim(33,100);__carom.shoot()}"); fps = S("()=>new Promise(r=>{let n=0,t0=performance.now();const f=()=>{n++;performance.now()-t0<1000?requestAnimationFrame(f):r(n)};requestAnimationFrame(f)})"); S("()=>__carom.finishNow()")
    res['frames_in_1s_during_a_shot'] = fps; assert fps >= 30, fps
    pg.close()
    q = page(reduced_motion='reduce'); res['reduced_motion'] = q.evaluate("()=>getComputedStyle(document.querySelector('#neonSpin i')).animationName"); q.close(); assert res['reduced_motion'] == 'none', res['reduced_motion']
    r = page(667, 375); res['neon_small_phone'] = r.evaluate(geo)['off']; r.close(); assert all(abs(v) <= 3 for v in res['neon_small_phone']), res['neon_small_phone']
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('errors', errors)
assert not errors, errors
