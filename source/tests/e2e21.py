# 3.7 online: rooms with three and four phones
import json, shutil, threading, http.server, functools, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site21'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8911), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
bk = subprocess.Popen([sys.executable, '/home/claude/tests/broker.py', '8912']); time.sleep(.8)
errors = []; res = {}
S = lambda pg, expr: pg.evaluate(expr)
FIND = r'''()=>{window.__find=(wants)=>{const c=__carom,d=c.duel,three=d.three,me=c.cueNow,opp=3-me,pos=c.engine.balls.map(b=>({x:b.x,y:b.y,off:b.off}));
 for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,CaromSpinPhysics.speedOf(p),{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);
  let foul=false,cush=0;const hit=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===me&&hit.length<2)cush++;continue}if(ev.i!==me&&ev.j!==me)continue;const o=ev.i===me?ev.j:ev.i;if(o===opp&&!three)foul=true;else if(!hit.includes(o))hit.push(o)}
  const k=foul?'foul':hit.length===0?'miss':hit.length===1?'one':cush>=3?'three':'two';if(wants.includes(k))return [a,p,k]}return null}}'''
ST = "()=>{const d=__carom.duel,n=__carom.net;return {d:d&&{mode:d.mode,turn:d.turn,cue:__carom.cueNow,over:d.over,winner:d.winner,s:d.p.map(p=>p.score),c:d.p.map(p=>p.cush),tg:d.p.map(p=>p.target),rank:d.p.map(p=>p.rank),out:d.p.map(p=>!!p.out),inn:d.p.map(p=>p.innings)},seq:n&&n.seq,g:n&&n.g,me:n&&n.me,mine:n&&n.mine,stage:n&&n.stage,names:n&&n.names,pos:__carom.engine.balls.map(b=>b.off?'off':[+b.x.toFixed(5),+b.y.toFixed(5)]),state:__carom.state}}"
def wait(pg, expr, ms=9000):
    t = time.time()
    while time.time() - t < ms / 1000:
        if S(pg, expr): return True
        pg.wait_for_timeout(60)
    return False
with sync_playwright() as p:
    b = p.chromium.launch(); ctxs = []
    def page():
        c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=1, has_touch=True, is_mobile=True); ctxs.append(c)
        c.add_init_script("window.__caromRelays=['ws://127.0.0.1:8912/mqtt']")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8911/index.html'); pg.wait_for_timeout(400); (pg.check('#guideNever'), pg.click('#guideClose')); S(pg, FIND); return pg
    def same(pages):
        sts = [S(q, ST) for q in pages]
        return all(x['d'] == sts[0]['d'] and x['pos'] == sts[0]['pos'] and x['seq'] == sts[0]['seq'] and x['g'] == sts[0]['g'] for x in sts), sts
    def play(pages, wants):
        sts = [S(q, ST) for q in pages]; sh = [q for q, x in zip(pages, sts) if x['mine']]; assert len(sh) == 1, [x['mine'] for x in sts]
        sh = sh[0]; others = [q for q in pages if q is not sh]
        f = S(sh, f"()=>__find({json.dumps(wants)})"); assert f, ('no shot', wants)
        S(sh, f"()=>{{__carom.setAim({f[0]},{f[1]});__carom.shoot()}}")
        for q in others: assert wait(q, "()=>__carom.state==='running'", 4000), 'watcher did not start'
        for q in pages: S(q, "()=>__carom.finishNow()")
        for q in pages: assert wait(q, "()=>__carom.state==='finished'&&!__carom.net.wait", 60000), 'not settled'
        sh.wait_for_timeout(200); ok, sts = same(pages); assert ok, sts
        return f[2], sts[0]
    def room(mode, names, hs, three=False, fin=1, limit=0):
        pages = [page() for _ in names]
        S(pages[0], f"()=>__carom.netHost({hs[0]},true,'{names[0]}',{fin},{str(three).lower()},{limit},'{mode}')"); assert wait(pages[0], "()=>__carom.net&&__carom.net.up"); code = S(pages[0], "()=>__carom.net.code")
        for q, nm, h in list(zip(pages, names, hs))[1:]:
            S(q, f"()=>__carom.netJoin('{code}',{30 if three else h},'{nm}',{h if three else 10})"); assert wait(q, "()=>__carom.net&&(__carom.net.stage==='lobby'||__carom.net.stage==='play')"), 'join'
        return pages, code
    # ---------- A. three phones, three players, four-ball
    pages, code = room('three', ['준부장', '김대리', '박과장'], [30, 30, 30])
    lobby = pages[2].inner_text('#duelBody')[:200].replace('\n', ' | ')
    for q in pages: assert wait(q, "()=>!!__carom.duel&&__carom.net.stage==='play'", 9000), 'start'
    pages[0].wait_for_timeout(500); ok, sts = same(pages); assert ok, sts
    res['A_start'] = {'lobby_guest3': lobby, 'me': [x['me'] for x in sts], 'names_seen_by_guest3': sts[2]['names'], 'turn': sts[0]['d']['turn'], 'cue': sts[0]['d']['cue'], 'one_shooter': [x['mine'] for x in sts].count(True) == 1, 'chips_guest2': pages[1].inner_text('#duelCards').split('\n')}
    pages[1].screenshot(path='/home/claude/tests/n0_three_online.png')
    trail = []
    for _ in range(4): k, st = play(pages, ['one']); trail.append([st['d']['turn'], st['d']['cue']])
    res['A_alternates'] = trail; assert all(trail[i][1] != trail[i + 1][1] for i in range(3)) and len({t[0] for t in trail}) == 3
    # a guest reloads and comes back in the same seat
    me1 = S(pages[1], ST)['me']; pages[1].reload(); pages[1].wait_for_timeout(900); S(pages[1], FIND); assert wait(pages[1], "()=>__carom.net&&__carom.net.up&&__carom.duel", 8000); pages[1].wait_for_timeout(600)
    ok, sts = same(pages); res['A_reload'] = [ok, sts[1]['me'] == me1]; assert ok and sts[1]['me'] == me1
    guard = 0
    while not S(pages[0], ST)['d']['over'] and guard < 200:
        guard += 1; d = S(pages[0], ST)['d']; t = d['turn']; sh = [q for q in pages if S(q, ST)['mine']][0]
        want = ['three'] if d['s'][t] >= d['tg'][t] else ['two', 'three']
        play(pages, want if S(sh, f"()=>__find({json.dumps(want)})") else ['one', 'miss'])
    pages[0].wait_for_timeout(700); ok, sts = same(pages); d = sts[0]['d']
    res['A_end'] = {'same': ok, 'shots': guard, 'rank': d['rank'], 'winner': d['winner'], 'cheer': [S(q, "()=>[!document.getElementById('cheer').hidden,document.getElementById('cheerName').textContent,document.getElementById('cheerSub').textContent]") for q in pages][2], 'records': [S(q, "()=>__carom.records.map(r=>[r.opp,r.win])") for q in pages]}
    assert ok and d['over'] and sorted(d['rank']) == [1, 2, 3]
    pages[2].screenshot(path='/home/claude/tests/n1_three_end.png')
    # host starts another match in the same room: everybody follows
    g0 = sts[0]['g']; S(pages[0], "()=>{document.getElementById('dAgain').click()}"); pages[0].wait_for_timeout(200); pages[0].click('[data-act="start"]')
    for q in pages: assert wait(q, f"()=>__carom.net.g!=={g0}&&__carom.duel&&!__carom.duel.over", 9000), 'rematch'
    pages[0].wait_for_timeout(400); ok, sts = same(pages); res['A_rematch'] = [ok, sts[0]['d']['s'], sts[0]['d']['rank']]; assert ok
    # ---------- B. one of the three leaves: the other two play on, and the one left when the other finishes is last
    watcher = [q for q in pages[1:] if not S(q, ST)['mine']][0]; k = S(watcher, ST)['me']
    watcher.click('#duelQuit'); watcher.wait_for_timeout(100); watcher.click('#duelQuit'); watcher.wait_for_timeout(500)
    rest = [q for q in pages if q is not watcher]
    for q in rest: assert wait(q, f"()=>__carom.duel.p[{k}].out===true", 6000), 'out not seen'
    ok, sts = same(rest); res['B_left'] = {'same': ok, 'out': sts[0]['d']['out'], 'chips': rest[0].inner_text('#duelCards').split('\n'), 'leaver_free': S(watcher, "()=>__carom.duel===null&&__carom.net===null")}; assert ok
    turns = []
    for _ in range(4): kk, st = play(rest, ['one']); turns.append(st['d']['turn'])
    res['B_turns_skip_leaver'] = [k, turns]; assert k not in turns
    guard = 0
    while not S(rest[0], ST)['d']['over'] and guard < 120:
        guard += 1; d = S(rest[0], ST)['d']; t = d['turn']; sh = [q for q in rest if S(q, ST)['mine']][0]
        want = ['three'] if d['s'][t] >= d['tg'][t] else ['two', 'three']
        play(rest, want if S(sh, f"()=>__find({json.dumps(want)})") else ['one', 'miss'])
    ok, sts = same(rest); d = sts[0]['d']; res['B_end'] = [ok, d['over'], d['rank'], d['winner']]; assert ok and d['over'] and d['rank'][d['winner']] == 1
    for c in ctxs: c.close()
    ctxs.clear()
    # ---------- C. four phones, two against two, three-ball (1+1 -> 2 points a team)
    pages, code = room('team', ['A하나', 'B하나', 'A둘', 'B둘'], [1, 1, 1, 1], three=True)
    # a fifth phone finds the room full
    extra = page(); S(extra, f"()=>__carom.netJoin('{code}',30,'늦은이',5)")
    for q in pages: assert wait(q, "()=>!!__carom.duel&&__carom.net.stage==='play'", 9000), 'start4'
    pages[0].wait_for_timeout(500); ok, sts = same(pages); assert ok, sts
    res['C_start'] = {'tg': sts[0]['d']['tg'], 'turn': sts[0]['d']['turn'], 'me': [x['me'] for x in sts], 'fifth_phone': S(extra, "()=>[__carom.net&&__carom.net.stage,__carom.duel===null]"), 'chips_B2': pages[3].inner_text('#duelCards').split('\n')}
    assert sts[0]['d']['tg'] == [2, 2, 2, 2]
    order = []
    for _ in range(5): order.append(S(pages[0], ST)['d']['turn']); play(pages, ['one'])
    res['C_order'] = order; assert all((order[i] + 1) % 4 == order[i + 1] for i in range(4))
    pages[2].screenshot(path='/home/claude/tests/n2_team_online.png')
    guard = 0
    while not S(pages[0], ST)['d']['over'] and guard < 300:
        guard += 1; d = S(pages[0], ST)['d']; sh = [q for q in pages if S(q, ST)['mine']][0]
        play(pages, ['three'] if d['turn'] % 2 == 0 and S(sh, "()=>__find(['three'])") else ['one', 'miss', 'two'])
    pages[0].wait_for_timeout(600); ok, sts = same(pages); d = sts[0]['d']
    res['C_end'] = {'same': ok, 'shots': guard, 's': d['s'], 'winner_team': d['winner'] % 2, 'cheer_on_B2': S(pages[3], "()=>[document.getElementById('cheerName').textContent,document.getElementById('cheerSub').textContent]"), 'records': [S(q, "()=>__carom.records.map(r=>[r.opp,r.win])") for q in pages]}
    assert ok and d['over'] and d['winner'] % 2 == 0 and d['s'][0] == d['s'][2] == 2
    for c in ctxs: c.close()
    ctxs.clear()
    # ---------- D. a shooter's phone dies (no goodbye): past the time limit the host passes the turn for it
    pages, code = room('three', ['준부장', '김대리', '박과장'], [30, 30, 30], limit=10)
    for q in pages: assert wait(q, "()=>!!__carom.duel&&__carom.net.stage==='play'", 9000), 'startD'
    pages[0].wait_for_timeout(400)
    while S(pages[0], ST)['d']['turn'] == 0: play(pages, ['one'])      # get the turn to a guest
    ok, sts = same(pages); dead = [q for q in pages if S(q, ST)['mine']][0]; k = S(dead, ST)['me']; seq0 = sts[0]['seq']
    dead.context.close(); rest = [q for q in pages if q is not dead]; t0 = time.time()
    assert wait(rest[0], f"()=>__carom.duel.turn!=={k}", 45000), 'host never passed the turn'
    rest[0].wait_for_timeout(600); ok, sts = same(rest)
    res['D_proxy'] = {'same': ok, 'seconds': round(time.time() - t0), 'turn': sts[0]['d']['turn'], 'dead_seat': k, 'seq': [seq0, sts[0]['seq']], 'last': S(rest[0], "()=>__carom.duel.last")}; assert ok and sts[0]['seq'] == seq0 + 1
    b.close()
bk.terminate()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
