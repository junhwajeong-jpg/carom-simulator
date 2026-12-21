import json, shutil, threading, http.server, functools, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site5'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8775), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
def broker(): return subprocess.Popen([sys.executable, '/home/claude/tests/broker.py', '8776'])
bk = broker(); time.sleep(.8)
errors = []; res = {}; log = []
S = lambda pg, expr: pg.evaluate(expr)
FIND = r'''()=>{window.__find=(wants)=>{const c=__carom,d=c.duel,me=d.p[d.turn].ball,opp=d.p[1-d.turn].ball,pos=c.engine.balls.map(b=>({x:b.x,y:b.y}));
 for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,CaromSpinPhysics.speedOf(p),{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);
  let foul=false,cush=0;const reds=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===me&&reds.length<2)cush++;continue}if(ev.i!==me&&ev.j!==me)continue;const o=ev.i===me?ev.j:ev.i;if(o===opp)foul=true;else if(!reds.includes(o))reds.push(o)}
  const k=foul?'foul':reds.length===0?'miss':reds.length===1?'one':cush>=3?'three':'score';if(wants.includes(k))return [a,p,k]}return null}}'''
ST = "()=>{const d=__carom.duel,n=__carom.net;return {duel:d?{turn:d.turn,over:d.over,winner:d.winner,s:d.p.map(p=>p.score),h:d.p.map(p=>p.handi),inn:d.p.map(p=>p.innings)}:null,net:n,pos:__carom.engine.balls.map(b=>[+b.x.toFixed(6),+b.y.toFixed(6)]),state:__carom.state,angle:__carom.angle,power:__carom.power,wait:document.getElementById('app').classList.contains('wait')}}"
def wait(pg, expr, ms=8000):
    t = time.time()
    while time.time() - t < ms / 1000:
        if S(pg, expr): return True
        pg.wait_for_timeout(60)
    return False
with sync_playwright() as p:
    b = p.chromium.launch()
    def page():
        c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
        c.add_init_script("window.__caromRelays=['ws://127.0.0.1:8776/mqtt']")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8775/index.html'); pg.wait_for_timeout(400); (pg.check('#guideNever'), pg.click('#guideClose')); S(pg, FIND); return pg
    A = page(); B = page()
    # host through the UI
    A.click('#duelBtn'); A.wait_for_timeout(80); A.click('[data-act="mode-host"]'); A.wait_for_timeout(60); A.screenshot(path='/home/claude/tests/70_host_form.png')
    for _ in range(5): A.click('[data-act="h0-"]')
    for _ in range(4): A.click('[data-act="lim+"]')   # 20 -> 30 -> 40 -> 60 -> no limit (the last choice)
    res['limit_none_is_last'] = [A.inner_text('.duelrow:has([data-act="lim+"]) strong'), S(A, "()=>__carom.duelSet.limit")]; assert res['limit_none_is_last'] == ['무제한', 0], res['limit_none_is_last']
    A.click('[data-act="host"]'); A.wait_for_timeout(80); res['name_required'] = A.evaluate("()=>__carom.net===null")
    A.fill('#nameIn', '준부장<b>!'); A.wait_for_timeout(50); res['name_clean'] = A.evaluate("()=>__carom.myName")
    A.click('[data-act="host"]'); res['host_up'] = wait(A, "()=>__carom.net&&__carom.net.up"); A.wait_for_timeout(100); A.screenshot(path='/home/claude/tests/71_lobby.png')
    code = S(A, "()=>__carom.net.code"); res['code'] = code
    # host can still practise while waiting
    A.click('[data-act="close"]'); S(A, "()=>{__carom.setAim(20,40);__carom.shoot();__carom.finishNow()}"); res['lobby_free_shot'] = S(A, "()=>__carom.state") == 'finished'
    # guest joins through the UI with the digit pad
    B.click('#duelBtn'); B.wait_for_timeout(80); B.click('[data-act="mode-join"]'); B.wait_for_timeout(60)
    B.click('[data-act="h1-"]'); B.fill('#nameIn', '김대리')
    for ch in code: B.click(f'[data-act="k{ch}"]')
    B.wait_for_timeout(60); B.screenshot(path='/home/claude/tests/72_join_form.png'); B.click('[data-act="join"]')
    # host 30 against guest 120: the lower handicap breaks, with no rock-paper-scissors (that is only for level players: see e2e26)
    res['no_rps'] = wait(A, "()=>!!__carom.duel", 8000) and S(A, "()=>__carom.net.stage") == 'play' and S(A, "()=>__carom.rpsState") is None; assert res['no_rps']
    res['paired'] = wait(A, "()=>!!__carom.duel") and wait(B, "()=>!!__carom.duel")
    res['names'] = [S(A, "()=>__carom.names"), S(B, "()=>__carom.names")]
    res['opening'] = S(A, "()=>__carom.engine.balls.map(b=>[+(b.x/306).toFixed(2),+(b.y/306).toFixed(2)])")
    pv = S(A, "()=>{__carom.setAim(200,60);const p=__carom.prediction;return {share:p.share,end:[p[p.length-1].x,p[p.length-1].y],n:p.path1.length}}"); pvB = None
    res['preview_host30'] = {'share': pv['share']}
    a, g = S(A, ST), S(B, ST); res['start'] = {'h': a['duel']['h'], 'same_pos': a['pos'] == g['pos'], 'A_mine': a['net']['mine'], 'B_mine': g['net']['mine'], 'B_wait_locked': g['wait'], 'A_wait': a['wait'], 'hudA': A.inner_text('#duelCards'), 'hudB': B.inner_text('#duelCards')}
    A.wait_for_timeout(200); A.screenshot(path='/home/claude/tests/73_online_A.png'); B.screenshot(path='/home/claude/tests/74_online_B.png')
    # guest cannot shoot out of turn
    S(B, "()=>{__carom.setAim(10,50);__carom.shoot()}"); res['guest_blocked'] = S(B, "()=>__carom.state") != 'running'
    # the watcher does not see the shooter's aim: no cue, no path, and the angle, power and tip stay this phone's own
    b0 = S(B, "()=>[__carom.angle,__carom.power,__carom.tip[0],__carom.tip[1]]")
    S(A, "()=>{__carom.setTip(1,-1);__carom.setAim(123.45,67)}"); B.wait_for_timeout(900)
    res['aim_hidden'] = {'unchanged': S(B, "()=>[__carom.angle,__carom.power,__carom.tip[0],__carom.tip[1]]") == b0, 'cue_hidden': S(B, "()=>document.getElementById('aim').getAttribute('visibility')") == 'hidden', 'shooter_sees_own': S(A, "()=>document.getElementById('aim').getAttribute('visibility')") == 'visible', 'label': B.inner_text('#engineState')}
    assert res['aim_hidden']['unchanged'] and res['aim_hidden']['cue_hidden'] and res['aim_hidden']['shooter_sees_own'] and res['aim_hidden']['label'] == '상대 차례', res['aim_hidden']
    S(A, "()=>__carom.setTip(0,0)")
    def play(wants, real=False):
        st = S(A, ST); sh, wt = (A, B) if st['net']['mine'] else (B, A)
        f = S(sh, f"()=>__find({json.dumps(wants)})"); assert f, ('no shot', wants)
        S(sh, f"()=>{{__carom.setAim({f[0]},{f[1]});__carom.shoot()}}")
        assert wait(wt, "()=>__carom.state==='running'", 3000), 'watcher did not start the shot'
        if not real: S(sh, "()=>__carom.finishNow()"); S(wt, "()=>__carom.finishNow()")
        assert wait(sh, "()=>__carom.state==='finished'", 60000) and wait(wt, "()=>__carom.state==='finished'&&!__carom.net.wait", 60000)
        sh.wait_for_timeout(150); x, y = S(A, ST), S(B, ST)
        assert x['duel'] == y['duel'] and x['pos'] == y['pos'] and x['net']['seq'] == y['net']['seq'], (x, y)
        log.append((f[2], x['duel']['s'], x['duel']['turn'])); return x
    S(A, "()=>{__carom.shoot();__carom.finishNow()}"); wait(B, "()=>__carom.state==='running'", 3000); S(B, "()=>__carom.finishNow()"); wait(B, "()=>__carom.state==='finished'&&!__carom.net.wait", 5000)
    cue = S(A, "()=>{const b=__carom.engine.balls[0];return [b.x,b.y]}"); res['preview_full_matches_stop_mm'] = round(((cue[0]-pv['end'][0])**2+(cue[1]-pv['end'][1])**2)**.5, 3)
    while S(A, ST)['duel']['turn'] != 0 or S(A, ST)['duel']['s'][0] != 0: 
        if S(A, ST)['duel']['turn'] == 1: res['preview_guest120'] = S(A, "()=>{const p=__carom.prediction;return [p.share, +(p.path1.reduce((a,q,i,arr)=>i?a+Math.hypot(q.x-arr[i-1].x,q.y-arr[i-1].y):0,0)/p.total).toFixed(3)]}"); play(['one'])
        else: break
    base = S(A, ST)['duel']['s'][:]
    x = play(['score', 'three'], real=True); assert x['duel']['s'][0] == base[0] + 1 and x['duel']['turn'] == 0
    x = play(['one']); assert x['duel']['turn'] == 1
    gb = x['duel']['s'][1]; x = play(['foul']); assert x['duel']['s'][1] == gb - 1 and x['duel']['turn'] == 0
    res['basic_sync'] = True
    # watcher finishes first and waits for the result; then a shot the watcher never saw (socket dropped)
    st = S(A, ST); f = S(A, "()=>__find(['one'])"); S(B, "()=>__carom.netDropSocket()"); B.wait_for_timeout(100)
    S(A, f"()=>{{__carom.setAim({f[0]},{f[1]});__carom.shoot();__carom.finishNow()}}")
    res['resync_after_drop'] = wait(B, "()=>__carom.net.up&&__carom.duel.turn===1&&__carom.net.seq===%d" % (st['net']['seq'] + 1), 15000)
    x, y = S(A, ST), S(B, ST); res['resync_equal'] = x['duel'] == y['duel'] and x['pos'] == y['pos']
    # guest reloads the app: comes back into the same room and state
    B.wait_for_timeout(500); B.reload(); B.wait_for_timeout(600); S(B, FIND)
    res['guest_reload'] = wait(B, "()=>__carom.net&&__carom.net.up&&__carom.net.stage==='play'", 8000) and S(B, ST)['duel'] == S(A, ST)['duel'] and S(B, ST)['pos'] == S(A, ST)['pos']
    x = play(['one'])
    # broker restart: both reconnect and continue
    bk.terminate(); bk.wait(); time.sleep(.5); res['both_down'] = wait(A, "()=>!__carom.net.up", 5000) and wait(B, "()=>!__carom.net.up", 5000)
    bk = broker(); res['both_back'] = wait(A, "()=>__carom.net.up", 20000) and wait(B, "()=>__carom.net.up", 20000)
    x = play(['score', 'three']); res['after_broker_restart'] = x['duel']['s']
    # play to the end: host target 3
    guard = 0
    while not S(A, ST)['duel']['over'] and guard < 80:
        guard += 1; st = S(A, ST); d = st['duel']
        if d['turn'] == 0:
            if d['s'][0] >= 3: play(['three'] if S(A, "()=>__find(['three'])") else ['one'])
            else: play(['score', 'three'])
        else: play(['one'])
    x, y = S(A, ST), S(B, ST); res['finish'] = {'over': x['duel']['over'] and y['duel']['over'], 'winner': [x['duel']['winner'], y['duel']['winner']], 'barA': A.inner_text('#dresultText'), 'barB': B.inner_text('#dresultText'), 'B_again_hidden': S(B, "()=>document.getElementById('dAgain').hidden")}
    A.wait_for_timeout(150); B.screenshot(path='/home/claude/tests/75_online_end_B.png')
    res['records'] = [S(A, "()=>__carom.records.map(g=>[g.opp,g.win,g.s,g.tg])"), S(B, "()=>__carom.records.map(g=>[g.opp,g.win,g.s,g.tg])")]
    # host starts a new match in the same room
    A.click('#dAgain'); A.wait_for_timeout(100); A.screenshot(path='/home/claude/tests/76_rematch_form.png'); A.click('[data-act="start"]')
    res['rematch_first'] = wait(A, "()=>__carom.duel&&!__carom.duel.over&&__carom.duel.turn===0", 8000) and S(A, "()=>__carom.rpsState") is None and S(A, "()=>__carom.engine.balls.map(b=>[+(b.x/306).toFixed(2),+(b.y/306).toFixed(2)])")
    res['rematch'] = wait(B, "()=>__carom.duel&&!__carom.duel.over&&__carom.duel.p[0].score===0", 6000) and S(A, ST)['duel'] == S(B, ST)['duel']
    x = play(['one']); res['rematch_play'] = x['duel']['turn']
    res['records_once'] = [len(S(A, "()=>__carom.records")), len(S(B, "()=>__carom.records"))]
    B.click('#duelBtn'); B.wait_for_timeout(80); B.click('[data-act="quit"]'); B.wait_for_timeout(200); B.click('#duelBtn'); B.wait_for_timeout(80); B.click('[data-act="mode-rec"]'); B.wait_for_timeout(80); B.screenshot(path='/home/claude/tests/79_records_B.png'); res['rec_text'] = B.inner_text('#duelBody')[:160]; B.click('[data-act="close"]')
    res['guest_left'] = {'B_free': S(B, "()=>__carom.duel===null&&__carom.net===null&&__carom.kind==='classic'&&localStorage.getItem('jun-carom-duel-v1')===null"), 'A_told': wait(A, "()=>document.getElementById('duelCards').innerText.includes('상대가 나감')", 6000)}
    A.click('#duelBtn'); A.wait_for_timeout(100); A.click('[data-act="quit"]'); A.wait_for_timeout(200); res['host_left'] = S(A, "()=>__carom.duel===null&&__carom.net===null")
    b.close()
bk.terminate()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('shots', len(log), log[:6]); print('errors', errors)
