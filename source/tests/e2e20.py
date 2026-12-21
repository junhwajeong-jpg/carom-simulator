# 3.7 on one phone: three players (cue ball alternates, play on to the last) and two against two (team total)
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site20'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8901), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
FIND = r'''()=>{window.__find=(wants)=>{const c=__carom,d=c.duel,three=d.three,me=c.cueNow,opp=3-me,pos=c.engine.balls.map(b=>({x:b.x,y:b.y,off:b.off}));
 for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,CaromSpinPhysics.speedOf(p),{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);
  let foul=false,cush=0;const hit=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===me&&hit.length<2)cush++;continue}if(ev.i!==me&&ev.j!==me)continue;const o=ev.i===me?ev.j:ev.i;if(o===opp&&!three)foul=true;else if(!hit.includes(o))hit.push(o)}
  const k=foul?'foul':hit.length===0?'miss':hit.length===1?'one':cush>=3?'three':'two';if(wants.includes(k))return [a,p,k]}return null}}'''
D = "()=>{const d=__carom.duel;return d&&{mode:d.mode,turn:d.turn,cue:__carom.cueNow,over:d.over,winner:d.winner,s:d.p.map(p=>p.score),c:d.p.map(p=>p.cush),f:d.p.map(p=>p.fouls),tg:d.p.map(p=>p.target),rank:d.p.map(p=>p.rank),inn:d.p.map(p=>p.innings),last:d.last}}"
with sync_playwright() as p:
    b = p.chromium.launch()
    c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = pg.evaluate
    pg.goto('http://localhost:8901/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose')); S(FIND)
    def shot(wants):
        f = S(f"()=>__find({json.dumps(wants)})"); assert f, ('no shot', wants, S(D))
        S(f"()=>{{__carom.setAim({f[0]},{f[1]});__carom.shoot();__carom.finishNow()}}"); pg.wait_for_timeout(50); return f[2]
    form = "()=>{const b=document.querySelector('#duelBox>div').getBoundingClientRect();return [[...document.querySelectorAll('#duelBody [aria-pressed=true]')].map(n=>n.textContent),[...document.querySelectorAll('#duelBody .duelrow b')].map(n=>n.textContent),Math.round(b.height),b.top>=0&&b.bottom<=innerHeight]}"
    # ---- forms
    pg.click('#duelBtn'); pg.wait_for_timeout(100); res['form_two'] = S(form)
    pg.click('[data-act="ppl-three"]'); pg.wait_for_timeout(60); res['form_three'] = S(form); pg.screenshot(path='/home/claude/tests/m0_form3.png')
    pg.click('[data-act="ppl-team"]'); pg.wait_for_timeout(60); res['form_team'] = S(form); pg.screenshot(path='/home/claude/tests/m1_form4.png')
    pg.click('[data-act="game3"]'); pg.wait_for_timeout(60); res['form_team_3ball'] = S(form)
    pg.click('[data-act="mode-host"]'); pg.wait_for_timeout(60); res['form_host'] = S(form); pg.screenshot(path='/home/claude/tests/m2_host.png'); pg.click('[data-act="close"]')
    # ---- three players, four-ball, targets 1/1/1 would need handi 10: not offered; use 30 (3 points), one closing cushion
    S("()=>__carom.startDuelN('three',[30,30,30],{fin:1})"); pg.wait_for_timeout(150); S(FIND)
    d = S(D); res['three_start'] = [d['mode'], d['turn'], d['cue'], d['tg'], pg.inner_text('#duelCards').split('\n')]
    assert d['turn'] == 0 and d['cue'] == 0
    shot(['one']); d = S(D); assert d['turn'] == 1 and d['cue'] == 3, d            # 2P takes the yellow ball
    shot(['one']); d = S(D); assert d['turn'] == 2 and d['cue'] == 0, d            # 3P takes the white ball
    shot(['one']); d = S(D); assert d['turn'] == 0 and d['cue'] == 3, d            # 1P now on yellow: the ball alternates, not the player
    res['cue_alternates'] = True
    k = shot(['two', 'three']); d = S(D); assert d['turn'] == 0 and d['cue'] == 3 and d['s'][0] == 1, d; res['scorer_keeps_ball'] = True
    if S("()=>__find(['foul'])"): shot(['foul']); d = S(D); res['foul_is_other_cue_ball'] = [d['s'], d['f'], d['turn'], d['cue']]
    pg.screenshot(path='/home/claude/tests/m3_three.png')
    # play until everybody but one has finished
    guard = 0; order = []
    while not S(D)['over'] and guard < 400:
        guard += 1; d = S(D); t = d['turn']
        want = ['three'] if d['s'][t] >= d['tg'][t] else ['two', 'three']
        if S(f"()=>__find({json.dumps(want)})"): shot(want)
        else: shot(['one', 'miss'])
        nd = S(D)
        if sum(1 for r in nd['rank'] if r) > len(order): order.append([nd['rank'], nd['turn'], nd['over'], nd['last']])
    pg.wait_for_timeout(600); d = S(D); pg.screenshot(path='/home/claude/tests/m4_three_end.png')
    res['three_end'] = {'shots': guard, 'rank': d['rank'], 'winner': d['winner'], 'steps': order, 'cheer': [S("()=>document.getElementById('cheerName').textContent"), S("()=>document.getElementById('cheerSub').textContent")], 'cards': pg.inner_text('#duelCards').split('\n')}
    assert d['over'] and sorted(d['rank']) == [1, 2, 3] and d['rank'][d['winner']] == 1
    # reload keeps a three-player match
    S("()=>__carom.exitDuel()"); S("()=>__carom.startDuelN('three',[5,5,5],{three:true})"); pg.wait_for_timeout(100); S(FIND); shot(['one']); a = S(D); a.pop('last'); pg.reload(); pg.wait_for_timeout(700); bb = S(D); bb.pop('last'); res['three_reload'] = [a == bb, bb['mode'], bb['turn'], bb['cue']]; S(FIND)
    assert a == bb
    # three-ball, three players: both object balls are the red and the cue ball not in use
    k = shot(['three']) if S("()=>__find(['three'])") else None; d = S(D); res['three_ball_point'] = [k, d['s'], d['turn'], d['cue']]
    S("()=>__carom.exitDuel()")
    # ---- two against two: A1 B1 A2 B2, one score per team (B: 50+30 -> 8 points), closing cushion shared; team A (6) is lower and breaks
    S("()=>__carom.startDuelN('team',[30,50,30,30],{fin:1})"); pg.wait_for_timeout(150); S(FIND)
    d = S(D); res['team_start'] = [d['tg'], d['turn'], d['cue'], pg.inner_text('#duelCards').split('\n')]
    assert d['tg'] == [6, 8, 6, 8] and d['turn'] == 0 and d['cue'] == 0
    seq = []
    for _ in range(4): seq.append([S(D)['turn'], S(D)['cue']]); shot(['one'])
    res['team_order'] = seq; assert seq == [[0, 0], [1, 3], [2, 0], [3, 3]], seq
    shot(['two', 'three']); d = S(D); res['team_shared_score'] = [d['s'], d['turn']]; assert d['s'][0] == 1 and d['s'][2] == 1 and d['turn'] == 0
    shot(['one']); shot(['one']); shot(['two', 'three']); d = S(D); assert d['s'][0] == 2 and d['s'][2] == 2 and d['turn'] == 2, d   # A2 adds to the same total
    pg.screenshot(path='/home/claude/tests/m5_team.png')
    guard = 0
    while not S(D)['over'] and guard < 400:
        guard += 1; d = S(D); t = d['turn']
        if t % 2 == 0:
            want = ['three'] if d['s'][t] >= d['tg'][t] else ['two', 'three']
            shot(want) if S(f"()=>__find({json.dumps(want)})") else shot(['one', 'miss'])
        else: shot(['one', 'miss'])
    pg.wait_for_timeout(600); d = S(D); pg.screenshot(path='/home/claude/tests/m6_team_end.png')
    res['team_end'] = {'shots': guard, 'over': d['over'], 'winner_team': d['winner'] % 2, 's': d['s'], 'c': d['c'], 'cheer': [S("()=>document.getElementById('cheerName').textContent"), S("()=>document.getElementById('cheerSub').textContent")], 'cards': pg.inner_text('#duelCards').split('\n')}
    assert d['over'] and d['winner'] % 2 == 0 and d['s'][0] == d['s'][2] == 6 and d['c'][0] == d['c'][2] == 1
    S("()=>__carom.exitDuel()"); res['exit_ok'] = S("()=>__carom.duel===null&&__carom.engine.balls.filter(b=>!b.off).length===4")
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
