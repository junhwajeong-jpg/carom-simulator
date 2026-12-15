import json, threading, http.server, functools
from playwright.sync_api import sync_playwright
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8791), functools.partial(Quiet, directory='/home/claude/dist')); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}; log = []
FIND = r'''()=>{window.__find=(wants)=>{const c=__carom,d=c.duel,me=d.p[d.turn].ball,opp=d.p[1-d.turn].ball,pos=c.engine.balls.map(b=>b.off?{x:b.x,y:b.y,off:true}:{x:b.x,y:b.y});
 for(const p of [45,70,30,90,100,60,20,80,55])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,150+(CaromSpinPhysics.MAX_SPEED-150)*p/100,{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);
  let foul=false,cush=0;const hit=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===me&&hit.length<2)cush++;continue}if(ev.i!==me&&ev.j!==me)continue;const o=ev.i===me?ev.j:ev.i;if(o===opp&&!d.three)foul=true;else if(!hit.includes(o))hit.push(o)}
  const k=foul?'foul':hit.length===0?'miss':hit.length===1?'one':cush>=3?'three':'score';if(wants.includes(k))return [a,p,k]}return null}}'''
ST = "()=>{const d=__carom.duel;return d?{turn:d.turn,over:d.over,winner:d.winner,s:d.p.map(p=>p.score),c:d.p.map(p=>p.cush),f:d.p.map(p=>p.fouls),fin:d.fin,three:d.three,last:d.last}:null}"
CARDS = "()=>[...document.querySelectorAll('#duelCards .dcard')].map(n=>n.innerText.replace(/\\s+/g,' ').trim())"
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = c.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = lambda expr: pg.evaluate(expr)
    def play(wants):
        f = S(f"()=>__find({json.dumps(wants)})"); assert f, ('no shot', wants, S(ST))
        S(f"()=>{{__carom.setAim({f[0]},{f[1]});__carom.shoot();__carom.finishNow()}}"); pg.wait_for_timeout(30); st = S(ST); log.append((f[2], st['s'], st['c'], st['turn'], st['last'])); return st
    def until(turn, wants, limit=40):
        # pass the table back and forth with harmless shots until the wanted shot exists for `turn`
        for _ in range(limit):
            st = S(ST)
            if st['over']: return st
            if st['turn'] == turn and S(f"()=>__find({json.dumps(wants)})"): return play(wants)
            play(['one'] if S("()=>__find(['one'])") else ['score', 'three', 'miss'])
        raise AssertionError(('never found', wants))
    pg.goto('http://localhost:8791/index.html'); pg.wait_for_timeout(400); pg.click('#guideClose')
    res['picks_visible'] = S("()=>[...document.querySelectorAll('#picks .pick')].map(n=>!n.hidden)")
    pg.click('#duelBtn'); pg.wait_for_timeout(80); pg.screenshot(path='/home/claude/tests/90_form.png')
    res['form_defaults'] = S("()=>[...document.querySelectorAll('#duelBody [aria-pressed=true]')].map(n=>n.innerText)")
    res['form_fits'] = S("()=>{const r=document.getElementById('duelBody');return [r.scrollHeight<=r.clientHeight+1, Math.round(r.getBoundingClientRect().bottom), innerHeight]}")
    for _ in range(5): pg.click('[data-act="h0-"]'); pg.click('[data-act="h1-"]')
    for _ in range(4): pg.click('[data-act="lim+"]')   # no limit: the last choice
    pg.click('[data-act="start"]'); pg.wait_for_timeout(120); S(FIND)
    res['start4'] = {'state': S(ST), 'cards': S(CARDS), 'goal_hidden': S("()=>document.getElementById('goal').hidden"), 'rail': S("()=>['picks','undo','selTitle'].map(i=>getComputedStyle(document.getElementById(i)).display)"), 'labels': S("()=>[...document.querySelectorAll('.ball-label')].map(t=>t.textContent)"), 'mini': pg.inner_text('#mini'),
        'cards_over_table': S("()=>{const a=document.getElementById('duelCards').getBoundingClientRect(),t=document.getElementById('stage').getBoundingClientRect();return !(a.right<=t.left||a.left>=t.right||a.bottom<=t.top||a.top>=t.bottom)}")}
    # tip goes back to centre after a shot; the trail is gone for the next turn
    S("()=>__carom.setTip(2,-1)"); st = play(['one']); res['tip_after_shot'] = S("()=>__carom.tip")
    res['trail_right_after'] = S("()=>[...document.querySelectorAll('#trails path')].some(n=>(n.getAttribute('d')||'').length>0)"); pg.wait_for_timeout(2900)
    res['trail_next_turn'] = S("()=>[...document.querySelectorAll('#trails path')].some(n=>(n.getAttribute('d')||'').length>0)"); pg.screenshot(path='/home/claude/tests/91_duel4.png')
    while S(ST)['s'][0] < 3: until(0, ['score', 'three'])
    st = S(ST); res['enter_cushion'] = {'s': st['s'], 'turn': st['turn'], 'cards': S(CARDS), 'last': st['last']}
    st = until(0, ['foul', 'miss']); assert st['s'][0] == 3 and st['c'][0] == 0 and st['turn'] == 1, st; res['no_penalty_in_cushion'] = [st['s'], st['f'], st['last']]
    st = until(0, ['score']); assert st['c'][0] == 0 and st['turn'] == 1, st; res['plain_carom_in_cushion'] = st['last']
    st = until(0, ['three']); assert st['c'][0] == 1 and st['turn'] == 0 and not st['over'], st; res['first_cushion'] = [st['c'], st['last'], S(CARDS)]
    st = until(0, ['three']); assert st['over'] and st['winner'] == 0 and st['c'][0] == 2, st; pg.wait_for_timeout(100); res['win4'] = [st['last'], S(CARDS), pg.inner_text('#mini')]; pg.screenshot(path='/home/claude/tests/92_win4.png')
    S("()=>__carom.exitDuel()")
    # three-ball game through the form: three-cushion points only, target of two
    pg.click('#duelBtn'); pg.wait_for_timeout(80); pg.click('[data-act="game3"]')
    for _ in range(8): pg.click('[data-act="t0-"]')
    pg.wait_for_timeout(60); pg.screenshot(path='/home/claude/tests/93_form3.png'); pg.click('[data-act="start"]'); pg.wait_for_timeout(150); S(FIND); pg.screenshot(path='/home/claude/tests/94_three_start.png')
    res['start3'] = {'state': S(ST), 'balls': S("()=>__carom.engine.balls.map(b=>b.off?'off':[+(b.x/306).toFixed(2),+(b.y/306).toFixed(2)])"), 'shown': S("()=>[...document.querySelectorAll('#balls .ball')].map(g=>g.style.display!=='none')"), 'labels': S("()=>[...document.querySelectorAll('.ball-label')].map(t=>t.textContent)")}
    st = until(0, ['three']); assert st['s'] == [1, 0] and st['turn'] == 0, st; res['three_point'] = [st['s'], st['turn'], st['last']]
    res['three_never_foul'] = S("()=>__find(['foul'])") is None
    pos = S("()=>JSON.stringify(__carom.engine.balls.map(b=>b.off?null:[+b.x.toFixed(3),+b.y.toFixed(3)]))"); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500); S(FIND)
    res['reload3'] = S(ST)['three'] is True and S("()=>JSON.stringify(__carom.engine.balls.map(b=>b.off?null:[+b.x.toFixed(3),+b.y.toFixed(3)]))") == pos
    st = until(0, ['three']); assert st['over'] and st['winner'] == 0 and st['s'][0] == 2, st; res['win3'] = [st['over'], st['winner'], st['s'], st['c'], st['last']]
    S("()=>__carom.exitDuel()"); res['after_exit'] = S("()=>({balls:__carom.engine.balls.filter(b=>b.off).length,kind:__carom.kind,cls:document.getElementById('app').classList.contains('duel'),labels:[...document.querySelectorAll('.ball-label')].map(t=>t.textContent)})")
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('shots', len(log)); print('errors', errors)
