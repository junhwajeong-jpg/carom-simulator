import json, subprocess, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site3'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8770), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
S = lambda pg, expr: pg.evaluate(expr)
REF = r'''
const fs=require('fs'),vm=require('vm');const ctx={};vm.createContext(ctx);vm.runInContext(fs.readFileSync('/home/claude/src/spin-engine.js','utf8'),ctx);
const P=ctx.CaromSpinPhysics,s=JSON.parse(process.argv[1]);const e=new P(s.positions,s.config);e.launch(s.cue,s.angle,P.speedOf(s.power),{a:s.tipA*P.TIP,b:s.tipB*P.TIP});
while(e.moving())e.step(1/240);console.log(JSON.stringify({final:e.balls.map(b=>[b.x,b.y]),time:e.time,hits:[e.ballHits,e.cushionHits]}));
'''
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = c.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://localhost:8770/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose'))
    res['start'] = S(pg, "()=>[__carom.kind, document.getElementById('tipBtn').hidden, document.getElementById('appVersion').textContent]")
    assert res['start'][:2] == ['spin', False], res['start']; S(pg, "()=>__carom.setKind('classic')"); pg.wait_for_timeout(80)   # spin is the default since 4.11; the classic checks below choose classic first
    # widened classic range: ball restitution can go down to 0.5
    pg.click('#menu'); pg.click("#tabs button[data-tab=phys]"); pg.wait_for_timeout(80); pg.screenshot(path='/home/claude/tests/50_phys_classic.png')
    box = pg.locator('#physRows-classic .stepper').first.locator('button').first
    for _ in range(60): box.click()
    res['classic_ball_min'] = S(pg, "()=>__carom.cfg.ballRestitution")
    pg.click('#physicsReset'); res['classic_reset'] = S(pg, "()=>__carom.cfg.ballRestitution")
    # switch to the spin engine through the UI
    pg.click("#engineSeg button[data-kind=spin]"); pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/51_phys_spin.png'); pg.click('#sheetClose')
    res['spin'] = S(pg, "()=>[__carom.kind, document.getElementById('tipBtn').hidden, JSON.stringify(__carom.cfg), document.getElementById('powerValue').textContent]")
    # tip pad: tap at right 2 tips, down 1 tip
    pg.click('#tipBtn'); pg.wait_for_timeout(100)
    r = S(pg, "()=>{const r=document.getElementById('tipBall').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}"); unit = (6/32.75*100) * r[2] / 224
    pg.mouse.click(r[0] + r[2]/2 + 2*unit, r[1] + r[3]/2 + 1*unit); pg.wait_for_timeout(80); pg.screenshot(path='/home/claude/tests/52_tip_pad.png')
    res['tip_ui'] = S(pg, "()=>[__carom.tip, document.getElementById('tipText').textContent]"); pg.click('#tipOk'); pg.wait_for_timeout(80)
    res['tip_label'] = pg.inner_text('#tipLabel'); pg.screenshot(path='/home/claude/tests/53_spin_aim.png')
    # app result == engine run in Node, for several spin shots; preview lies on the played path
    shots = [(20, 60, 0, 0), (20, 60, 2, -1), (3, 80, -3, 0), (200, 45, 0, 2), (20, 55, 0, -2.5), (95, 100, 1.5, 1.5)]; cmp = []
    for ang, pw, ta, tb in shots:
        S(pg, f"()=>{{__carom.setTip({ta},{tb});__carom.setAim({ang},{pw})}}"); pg.wait_for_timeout(30)
        pred = S(pg, "()=>{const p=__carom.prediction;return {pts:p.map(q=>[q.x,q.y,q.kind]),n1:p.path1.length,n2:p.path2?p.path2.length:0,path:[...p.path1,...(p.path2||[])].map(q=>[q.x,q.y])}}")
        S(pg, "()=>{__carom.shoot();__carom.finishNow()}"); pg.wait_for_timeout(30)
        act = S(pg, "()=>({shot:__carom.lastShot,final:__carom.engine.balls.map(b=>[b.x,b.y]),time:__carom.engine.time,hits:[__carom.engine.ballHits,__carom.engine.cushionHits],trail:__carom.engine.trails[__carom.lastShot.cue].map(q=>[q.x,q.y])})")
        ref = json.loads(subprocess.check_output(['node', '-e', REF, json.dumps(act['shot'])]))
        diff = max(abs(a - b2) for x, y in zip(act['final'], ref['final']) for a, b2 in zip(x, y))
        # every preview vertex must be a vertex of the real trail (same engine, same steps)
        tr = act['trail']; miss = sum(1 for q in pred['path'] if min(((q[0]-t[0])**2 + (q[1]-t[1])**2) for t in tr) > 1e-6)
        cmp.append({'shot': [ang, pw, ta, tb], 'final_diff_mm': diff, 'hits': act['hits'], 'ref_hits': ref['hits'], 'preview_pts': len(pred['path']), 'preview_off_trail': miss, 'kinds': [q[2] for q in pred['pts']]})
        pg.click('#restore')
    res['spin_vs_engine'] = cmp
    # follow / draw seen in the app: straight shot at red ① from 400 mm
    S(pg, "()=>{}")
    pg.screenshot(path='/home/claude/tests/54_spin_after.png')
    # curved preview with draw on a cut shot
    S(pg, "()=>{__carom.setTip(0,-2.5);__carom.setAim(13.6,60)}"); pg.wait_for_timeout(60); pg.screenshot(path='/home/claude/tests/55_draw_preview.png')
    S(pg, "()=>{__carom.setTip(0,2);__carom.setAim(13.6,60)}"); pg.wait_for_timeout(60); pg.screenshot(path='/home/claude/tests/56_follow_preview.png')
    # missions force the classic engine and give the spin setup back afterwards
    S(pg, "()=>{__carom.setTip(2,1);__carom.startMission('150-c1-1')}"); pg.wait_for_timeout(80)
    res['mission_kind'] = S(pg, "()=>[__carom.kind, __carom.tip, document.getElementById('tipBtn').hidden]")
    res['mission_ok'] = S(pg, "()=>{const m=__carom.mission;__carom.setAim(m.sol.a,m.sol.p);__carom.shoot();__carom.finishNow();return __carom.verdict.ok}")
    S(pg, "()=>__carom.exitMission()"); pg.wait_for_timeout(60); res['after_mission'] = S(pg, "()=>[__carom.kind, __carom.tip]")
    pg.reload(); pg.wait_for_timeout(400); res['persist'] = S(pg, "()=>[__carom.kind, __carom.tip, document.getElementById('tipBtn').hidden]")
    # all missions still pass (classic engine untouched)
    res['missions'] = S(pg, "()=>{let bad=0;for(const m of __carom.missions){__carom.startMission(m.id);__carom.setAim(m.sol.a,m.sol.p);__carom.shoot();__carom.finishNow();if(!__carom.verdict||!__carom.verdict.ok)bad++;}__carom.exitMission();return {bad,total:__carom.missions.length,kind:__carom.kind}}")
    b.close()
    # portrait: tip pad mapping in the rotated layout
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = c.new_page(); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto('http://localhost:8770/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose')); S(pg, "()=>__carom.setKind('spin')"); pg.wait_for_timeout(80)
    pg.click('#tipBtn'); pg.wait_for_timeout(100)
    r = S(pg, "()=>{const r=document.getElementById('tipBall').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}"); unit = (6/32.75*100) * r[3] / 224
    # rotated 90deg clockwise: app-right is physical-down, app-up is physical-right
    pg.mouse.click(r[0] + r[2]/2 + 2*unit, r[1] + r[3]/2 + 1*unit); pg.wait_for_timeout(80)
    res['rot_tip'] = S(pg, "()=>[__carom.tip, document.getElementById('tipText').textContent]"); pg.screenshot(path='/home/claude/tests/57_portrait_tip.png')
    b.close()
srv.shutdown(); res['errors'] = errors
print(json.dumps(res, ensure_ascii=False, indent=1))
