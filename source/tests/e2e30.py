# 4.9: three-cushion on the match table — 2840 x 1420 mm, balls 61.5 mm, in true proportion; practice, answers, missions,
# local and online duels, saving, and photo -> layout.
import json, math, shutil, threading, http.server, functools, pathlib, subprocess, sys, time
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site30'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 9001), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
bk = subprocess.Popen([sys.executable, str(ROOT / 'tests/broker.py'), '9002']); time.sleep(.8)
errors = []; res = {}
W, H, D = 2840, 1420, 61.5
def wait(pg, expr, ms=8000):
    t = time.time()
    while time.time() - t < ms / 1000:
        if pg.evaluate(expr): return True
        pg.wait_for_timeout(60)
    return False
POS = "()=>__carom.engine.balls.map(b=>b.off?null:[+b.x.toFixed(2),+b.y.toFixed(2)])"
try:
  with sync_playwright() as p:
    b = p.chromium.launch()
    def page(w=844, h=390):
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True); c.add_init_script("window.__caromRelays=['ws://127.0.0.1:9002/mqtt']")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:9001/index.html'); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350)
        if pg.is_visible('#guideClose'): (pg.check('#guideNever'), pg.click('#guideClose'))
        return pg
    A = page(); S = lambda expr, arg=None: A.evaluate(expr, arg)
    # ---- practice: the helper's menu switches to the match table
    A.click('#face'); A.wait_for_timeout(120); res['menu_before'] = A.inner_text('#erTable'); A.click('#erTable'); A.wait_for_timeout(250)
    t = S("()=>__carom.table")
    res['big'] = {'table': t, 'engine': S("()=>[__carom.engine.width,__carom.engine.height,__carom.engine.radius]"), 'balls': S(POS), 'tag': A.inner_text('#verTag'), 'toast': A.inner_text('#toast')[:40],
                  'spots': S("()=>[...document.querySelectorAll('#spots circle')].map(c=>[+c.getAttribute('cx'),+c.getAttribute('cy')])"),
                  'screen': S("()=>{const f=document.querySelector('#board rect[fill=\"url(#felt)\"]').getBoundingClientRect(),r=document.querySelectorAll('#balls g')[1].querySelectorAll('circle')[1].getBoundingClientRect(),p=document.querySelectorAll('#balls g')[1].getBoundingClientRect();return {ball_over_table:+(r.width/f.width).toFixed(5),table_aspect:+(f.width/f.height).toFixed(3),red_centre:[+(((r.left+r.width/2)-f.left)/f.width).toFixed(4),+(((r.top+r.height/2)-f.top)/f.height).toFixed(4)]}}")}
    assert res['menu_before'] == '🎱 대대 3구로' and t['tbl'] == 'big' and res['big']['engine'] == [W, H, D / 2] and abs(t['TIP'] - 6 / 30.75) < 1e-12 and res['big']['tag'].endswith('대대'), res['big']
    assert res['big']['balls'] == [[710, 892.5], [2130, 710], None, [710, 710]], res['big']['balls']   # white breaks from the head string, yellow on the head spot, red on the foot spot
    assert abs(res['big']['screen']['ball_over_table'] - D / W) < .0004 and abs(res['big']['screen']['table_aspect'] - 2) < .01 and abs(res['big']['screen']['red_centre'][0] - .75) < .003 and abs(res['big']['screen']['red_centre'][1] - .5) < .004, res['big']['screen']
    assert sorted(res['big']['spots']) == sorted([[710, 710], [1420, 710], [2130, 710], [710, 892.5], [710, 527.5]]), res['big']['spots']
    # placing: a tap on the red picks it; dragging keeps it inside the large table; the coordinates read in its millimetres
    A.click('#placeMode'); A.wait_for_timeout(80)
    rc = S("()=>{const r=document.querySelectorAll('#balls g')[1].querySelectorAll('circle')[1].getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}")
    A.mouse.click(rc[0], rc[1]); A.wait_for_timeout(120); res['pick'] = A.inner_text('#coordBtn')
    fe = S("()=>{const f=document.querySelector('#board rect[fill=\"url(#felt)\"]').getBoundingClientRect();return [f.left,f.top,f.width,f.height]}")
    A.mouse.move(rc[0], rc[1]); A.mouse.down(); A.mouse.move(fe[0] + fe[2] * .9, fe[1] + fe[3] * .2, steps=8); A.mouse.move(fe[0] + fe[2] + 80, fe[1] - 60, steps=6); A.mouse.up(); A.wait_for_timeout(150)
    res['drag_to_corner'] = S(POS)[1]; A.click('#shotMode'); A.wait_for_timeout(80)
    assert res['pick'].startswith('X 2130.0 · Y 710.0') and abs(res['drag_to_corner'][0] - (W - D / 2)) < .01 and abs(res['drag_to_corner'][1] - D / 2) < .01, (res['pick'], res['drag_to_corner'])
    S("()=>__carom.undo&&__carom.undo()") if S("()=>typeof __carom.undo==='function'") else None
    # a shot on both engines: off-table red stays off, cushions at the large table's edges
    S("()=>__carom.setBalls([{x:710,y:892.5},{x:2130,y:710},{x:-999,y:-999,off:true},{x:710,y:710}])")
    for k in ('classic', 'spin'):
        S(f"()=>__carom.setKind('{k}')"); r = S("()=>{__carom.setAim(0,100);__carom.shoot();const en=__carom.engine;let maxx=0;for(let n=0;n<400000&&en.moving();n++){en.step(1/480);maxx=Math.max(maxx,en.balls[0].x);}__carom.finishNow();return {maxx:+maxx.toFixed(2),off:en.balls[2].off&&en.balls[2].x===-999,walls:en.events.filter(e=>e.type==='wall'&&e.i===0).length}}")
        res[f'shot_{k}'] = r; assert W - D / 2 - 4 < r['maxx'] <= W - D / 2 + .01 and r['off'] and r['walls'] >= 1, (k, r)
        S("()=>__carom.setBalls([{x:710,y:892.5},{x:2130,y:710},{x:-999,y:-999,off:true},{x:710,y:710}])")
    # ---- answers: three-cushion (the red and the other cue ball, three cushions before the second)
    A.wait_for_timeout(100); res['answer_buttons'] = S("()=>[document.getElementById('answerBtn').hidden,document.getElementById('answerBtn3').hidden,document.getElementById('answerBtn3').textContent]")
    assert res['answer_buttons'] == [True, False, '💡 3구'], res['answer_buttons']
    A.click('#answerBtn3'); assert wait(A, "()=>!__carom.solving&&__carom.answers&&__carom.answers.list.length", 90000)
    lst = S("()=>__carom.answers.list.map(f=>({first:f.first,w1:f.w1,w2:f.w2}))")
    JUDGE = """()=>{const c=__carom.cueNow,opp=3-c;__carom.shoot();__carom.finishNow();const ev=__carom.engine.events;let w=0,hit=[],ok=false,foul=false;
      for(const e of ev){if(e.type==='wall'){if(e.i===c&&hit.length<2)w++;continue;}if(e.i!==c&&e.j!==c)continue;const o=e.i===c?e.j:e.i;if(o===2)foul=true;if(!hit.includes(o)){hit.push(o);if(hit.length===2&&w>=3)ok=true;}}
      return {ok:ok&&!foul&&hit.includes(1)&&hit.includes(opp),hit,w}}"""
    played = []
    for i in range(min(3, len(lst))):
        S("()=>__carom.setBalls([{x:710,y:892.5},{x:2130,y:710},{x:-999,y:-999,off:true},{x:710,y:710}])") if i else None
        if i: A.click('#answerBtn3'); A.wait_for_timeout(150)
        played.append(S(JUDGE)); S("()=>{document.getElementById('restoreBtn')&&document.getElementById('restoreBtn').click()}")
    res['answers'] = {'list': lst, 'played': played, 'toast': A.inner_text('#toast')[:30]}
    assert all(f['first'] in (1, 3) and f['w1'] + f['w2'] >= 3 for f in lst) and played[0]['ok'], res['answers']
    # ---- missions are on the middle table; leaving one brings the large table back as it was
    S("()=>__carom.setBalls([{x:500,y:400},{x:2000,y:1000},{x:-999,y:-999,off:true},{x:1400,y:700}])"); before = S(POS)
    S("()=>__carom.startMission(__carom.missions[0].id)"); A.wait_for_timeout(150); mt = S("()=>__carom.table")
    S("()=>__carom.exitMission()"); A.wait_for_timeout(150)
    res['mission'] = {'in': [mt['tbl'], S("()=>0")], 'after': [S("()=>__carom.table.tbl"), S(POS) == before]}
    assert mt['tbl'] == 'mid' and res['mission']['after'] == ['big', True], res['mission']
    # ---- saved: a reload comes back on the large table with the same balls
    A.wait_for_timeout(300); A.reload(); A.wait_for_function("()=>window.__carom"); A.wait_for_timeout(400)
    res['reload'] = [S("()=>__carom.table.tbl"), S(POS) == before]; assert res['reload'] == ['big', True], res['reload']
    # ---- local duel: four-ball is always the middle table; three-ball on the match table from the form
    S("()=>__carom.startDuel(150,150,0,true,2,false,60)"); A.wait_for_timeout(120); res['duel_4'] = [S("()=>__carom.table.tbl"), S(POS)]; S("()=>__carom.exitDuel()"); A.wait_for_timeout(120)
    assert res['duel_4'][0] == 'mid' and S("()=>__carom.table.tbl") == 'big', res['duel_4']
    A.click('#duelBtn'); A.wait_for_timeout(120); res['form'] = S("()=>[...document.querySelectorAll('[data-act^=game]')].map(b=>b.textContent+(b.getAttribute('aria-pressed')==='true'?'*':''))")
    A.click('[data-act="game3b"]'); A.wait_for_timeout(80); res['form_pick'] = [S("()=>[__carom.duelSet.three,__carom.duelSet.big]"), A.inner_text('#duelBody')[:30]]
    for _ in range(3): A.click('[data-act="t1-"]')
    A.click('[data-act="start"]'); A.wait_for_timeout(250)
    d = S("()=>({tbl:__carom.table.tbl,big:__carom.duel.big,three:__carom.duel.three,turn:__carom.duel.turn,cue:__carom.cueNow})"); dp = S(POS)
    res['duel_3_big'] = {**d, 'balls': dp, 'cards': A.inner_text('#duelCards').replace('\n', '|')[:60], 'toast': A.inner_text('#toast')[:24]}
    assert res['form'] == ['4구', '3구 중대', '3구 대대'] or res['form'][0].startswith('4구'), res['form']
    assert d == {'tbl': 'big', 'big': True, 'three': True, 'turn': 1, 'cue': 3} and dp == [[710, 710], [2130, 710], None, [710, 892.5]] and '대대 3구' in res['duel_3_big']['toast'], res['duel_3_big']   # 2P (7 points) is lower and breaks with yellow from the head string
    S("()=>__carom.duelOutcome('score',3)"); A.wait_for_timeout(80); res['duel_score'] = S("()=>__carom.duel.p.map(q=>q.score)")
    A.reload(); A.wait_for_function("()=>window.__carom"); A.wait_for_timeout(400); res['duel_reload'] = [S("()=>__carom.table.tbl"), S("()=>__carom.duel&&__carom.duel.big"), S("()=>__carom.duel.p.map(q=>q.score)")]
    assert res['duel_reload'] == ['big', True, res['duel_score']], res['duel_reload']
    S("()=>__carom.exitDuel()"); A.wait_for_timeout(120); res['after_duel'] = S("()=>__carom.table.tbl"); assert res['after_duel'] == 'big'
    # ---- back to the middle table: four balls, four-ball opening
    A.click('#face'); A.wait_for_timeout(100); res['menu_big'] = A.inner_text('#erTable'); A.click('#erTable'); A.wait_for_timeout(200)
    res['mid_again'] = [S("()=>__carom.table"), S(POS), S("()=>document.getElementById('answerBtn').hidden")]
    assert res['menu_big'] == '🎱 중대 4구로' and res['mid_again'][0]['tbl'] == 'mid' and res['mid_again'][1] == [[612, 725.22], [612, 612], [1836, 612], [2142, 612]] and res['mid_again'][2] is False, res['mid_again']
    A.click('#face'); A.wait_for_timeout(100); A.click('#erTable'); A.wait_for_timeout(200)   # back to the large table for the photo
    # ---- photo -> layout on the large table (made-up picture; red 2 stays off)
    A.click('#face'); A.wait_for_timeout(100)
    with A.expect_file_chooser() as fc: A.click('#erAlbum')
    fc.value.set_files(str(ROOT / 'photo/big/big2.jpg'))
    assert wait(A, "()=>(__carom.answers&&!__carom.solving)||!document.getElementById('photoBox').hidden", 60000); A.wait_for_timeout(300)
    got = S(POS); truth = {0: (1500, 300), 3: (2500, 1200), 1: (400, 900)}
    err = lambda flip: max(math.hypot(got[i][0] - ((W - x) if flip else x), got[i][1] - ((H - y) if flip else y)) for i, (x, y) in truth.items())
    res['photo'] = {'editor_open': A.is_visible('#photoBox'), 'balls': got, 'err_mm': round(min(err(False), err(True)), 1), 'mirrored': err(True) < err(False)}
    if res['photo']['editor_open']: res['photo']['found'] = A.inner_text('#photoFound')
    assert got[2] is None and res['photo']['err_mm'] < 25, res['photo']
    A.close()

    # ---- online: the host chooses the match table; both phones play the same shot on it
    A = page(); B = page()
    S2 = lambda pg, e, a=None: pg.evaluate(e, a)
    S2(A, "()=>__carom.netHost(10,true,'준부장',2,true,60,'two',true)"); assert wait(A, "()=>__carom.net&&__carom.net.up"); code = S2(A, "()=>__carom.net.code")
    S2(B, f"()=>__carom.netJoin('{code}',150,'김대리',8)")
    assert wait(A, "()=>!!__carom.duel", 10000) and wait(B, "()=>!!__carom.duel", 10000); B.wait_for_timeout(300)
    on = {k: [S2(pg, "()=>({tbl:__carom.table.tbl,big:__carom.duel.big,turn:__carom.duel.turn})"), S2(pg, POS)] for k, pg in (('host', A), ('guest', B))}
    res['online'] = on; assert on['host'] == on['guest'] and on['host'][0] == {'tbl': 'big', 'big': True, 'turn': 1}, on   # guest (8) is lower and breaks
    S2(B, "()=>{__carom.setAim(0,70);__carom.shoot()}"); assert wait(A, "()=>__carom.state==='running'", 4000)
    S2(B, "()=>__carom.finishNow()"); S2(A, "()=>__carom.finishNow()"); assert wait(A, "()=>__carom.state==='finished'&&!__carom.net.wait", 20000) and wait(B, "()=>__carom.state==='finished'", 20000); A.wait_for_timeout(300)
    res['online_after'] = [S2(A, POS) == S2(B, POS), S2(A, "()=>__carom.duel.turn"), S2(B, "()=>__carom.table.tbl")]; assert res['online_after'][0] and res['online_after'][2] == 'big', res['online_after']
    B.reload(); B.wait_for_function("()=>window.__carom"); B.wait_for_timeout(600)
    res['online_reload'] = wait(B, "()=>__carom.net&&__carom.net.stage==='play'&&__carom.table.tbl==='big'", 9000) and S2(B, POS) == S2(A, POS); assert res['online_reload'], [S2(B, POS), S2(A, POS)]
    S2(B, "()=>__carom.exitDuel()"); A.wait_for_timeout(300); S2(A, "()=>__carom.exitDuel()")
    res['online_left'] = [S2(A, "()=>__carom.table.tbl"), S2(B, "()=>__carom.table.tbl")]
    b.close()
finally:
    bk.terminate()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('errors', errors)
assert not errors, errors
