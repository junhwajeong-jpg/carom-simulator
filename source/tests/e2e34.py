# 4.13: pocket billiards — its own screen (free practice, eight-ball for two on one phone), opened from the helper's menu.
import json, shutil, threading, http.server, functools, pathlib, math
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site34'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 9034), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}; W, H, D = 2540, 1270, 57.15; R = D / 2
OFF = "{x:-999,y:-999,off:true}"
def layout(cue, objs):   # objs: {number: (x, y)}
    return '[' + ','.join([f"{{x:{cue[0]},y:{cue[1]}}}"] + [f"{{x:{objs[n][0]},y:{objs[n][1]}}}" if n in objs else OFF for n in range(1, 16)]) + ']'
def toward(ob, target, back=500):   # cue position and angle to send ball `ob` straight at `target`
    dx, dy = target[0] - ob[0], target[1] - ob[1]; d = math.hypot(dx, dy); return (ob[0] - dx / d * back, ob[1] - dy / d * back), math.degrees(math.atan2(-dy, dx))
with sync_playwright() as p:
    b = p.chromium.launch()
    def ctx(w, h):
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=False); pg = c.new_page()
        pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:9034/index.html'); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(350); pg.check('#guideNever'); pg.click('#guideClose'); return c, pg
    c, pg = ctx(844, 390); S = lambda expr, arg=None: pg.evaluate(expr, arg)
    def play(lay, ang, pw=45, game=None):
        S(f"()=>__pool.setBalls({lay})"); S("(g)=>{if(g)__pool.setGame(g)}", game); S("([a,p])=>__pool.setAim(a,p)", [ang, pw]); S("()=>{__pool.fire();__pool.finishNow()}")
        return S("()=>({state:__pool.state,game:__pool.game,on:__pool.pos.map((q,i)=>q.off?null:i).filter(i=>i!==null),msg:document.getElementById('plMsg').textContent,cue:[__pool.pos[0].x,__pool.pos[0].y]})")
    def screen(x, y):   # table mm -> screen px
        return S("([x,y])=>{const s=document.getElementById('plSvg').getBoundingClientRect(),rot=document.getElementById('app').classList.contains('rot'),u=(x+150)/2840,v=(y+150)/1570;return rot?[s.right-v*s.width,s.top+u*s.height]:[s.left+u*s.width,s.top+v*s.height]}", [x, y])
    # ---- open from the helper's menu; first time the menu asks what to play
    pg.click('#face'); pg.wait_for_timeout(150); res['menu_item'] = pg.inner_text('#erPool'); pg.click('#erPool'); pg.wait_for_timeout(250)
    res['open'] = S("()=>({pool:!document.getElementById('pool').hidden,menu:!document.getElementById('plMenuBox').hidden,errand:document.getElementById('errand').hidden,mode:__pool.mode,balls:__pool.pos.filter(q=>!q.off).length})")
    assert res['menu_item'] == '🎱 포켓볼' and res['open'] == {'pool': True, 'menu': True, 'errand': True, 'mode': 'free', 'balls': 16}, res
    # the table is drawn to scale: the balls' size against the table, and the whole thing inside its area
    for w, h in ((844, 390), (667, 375), (932, 430), (740, 360)):
        pg.set_viewport_size({'width': w, 'height': h}); pg.wait_for_timeout(350)
        g = S("()=>{const s=document.getElementById('plSvg').getBoundingClientRect(),m=document.getElementById('plMid').getBoundingClientRect(),k=document.getElementById('plShot').getBoundingClientRect(),t=document.querySelector('.pl-top').getBoundingClientRect(),c=document.querySelector('#plMenuBox .pl-card').getBoundingClientRect();return {s:[s.left,s.top,s.right,s.bottom],m:[m.left,m.top,m.right,m.bottom],shot:[k.right,k.bottom],top:[t.left,t.right,document.querySelector('.pl-top').scrollWidth-document.querySelector('.pl-top').clientWidth],card:[c.top,c.bottom],vw:innerWidth,vh:innerHeight}}")
        assert g['s'][0] >= g['m'][0] - .5 and g['s'][1] >= g['m'][1] - .5 and g['s'][2] <= g['m'][2] + .5 and g['s'][3] <= g['m'][3] + .5 and g['shot'][0] <= g['vw'] and g['shot'][1] <= g['vh'] and g['top'][2] <= 0 and g['card'][0] >= 0 and g['card'][1] <= g['vh'], ((w, h), g)
        assert abs((g['s'][2] - g['s'][0]) / (g['s'][3] - g['s'][1]) - 2840 / 1570) < .01, g
    pg.set_viewport_size({'width': 844, 'height': 390}); pg.wait_for_timeout(350)
    pg.click('#plNewFree'); pg.wait_for_timeout(150)
    # ---- free practice: a straight pot, a scratch, a ball moved by hand
    cue, ang = toward((1900, 900), (W - 20, H - 20)); r = play(layout(cue, {3: (1900, 900), 9: (600, 300)}), ang, 40); res['free_pot'] = r; assert 3 not in r['on'] and 0 in r['on'] and '3번 들어감' in r['msg'], r
    r = play(layout((W - 500, H - 500), {9: (600, 300)}), -45, 40); res['free_scratch'] = r; assert 0 in r['on'] and abs(r['cue'][0] - W / 4) < 1 and abs(r['cue'][1] - H / 2) < 1 and '수구가 들어갔습니다' in r['msg'], r
    S(f"()=>__pool.setBalls({layout((600, 600), {5: (1500, 400)})})"); a = screen(1500, 400); bto = screen(1800, 700)
    pg.mouse.move(*a); pg.mouse.down(); pg.mouse.move((a[0] + bto[0]) / 2, (a[1] + bto[1]) / 2, steps=4); pg.mouse.move(*bto, steps=4); pg.mouse.up(); pg.wait_for_timeout(80)
    res['ball_dragged'] = S("()=>[__pool.pos[5].x,__pool.pos[5].y]"); assert abs(res['ball_dragged'][0] - 1800) < 8 and abs(res['ball_dragged'][1] - 700) < 8, res
    # ---- controls: drag turns the cue about the cue ball, the buttons step 0.1°, the bar sets the power, 샷 → drag → let go fires
    S("()=>__pool.setAim(0,45)"); p0 = screen(1400, 600); p1 = screen(600, 1100)       # from due east of the cue ball to due south: a quarter turn clockwise on screen
    pg.mouse.move(*p0); pg.mouse.down(); 
    for k in range(1, 13): t = k / 12 * math.pi / 2; pg.mouse.move(*screen(600 + 500 * math.cos(t), 600 + 500 * math.sin(t)))
    pg.mouse.up(); res['angle_after_drag'] = S("()=>__pool.aim.angle"); assert abs(res['angle_after_drag'] - 270) < 1.5, res
    pg.click('#plL'); pg.wait_for_timeout(60); x1 = S("()=>__pool.aim.angle"); pg.click('#plR'); pg.click('#plR'); pg.wait_for_timeout(60); x2 = S("()=>__pool.aim.angle"); res['nudge'] = [round(x1 - res['angle_after_drag'], 3), round(x2 - x1, 3)]; assert res['nudge'] == [.1, -.2], res
    bar = S("()=>{const r=document.getElementById('plPow').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}"); pg.mouse.click(bar[0] + bar[2] / 2, bar[1] + bar[3] * (214 - 2.08 * 80) / 220); res['power_tap'] = S("()=>__pool.aim.power"); assert abs(res['power_tap'] - 80) <= 1, res
    pg.click('#plTip'); tb = S("()=>{const r=document.getElementById('plTipSvg').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}"); pg.mouse.click(tb[0] + tb[2] * (110 + 20) / 220, tb[1] + tb[3] * (110 - 30) / 220); res['tip'] = S("()=>__pool.aim.tip"); assert res['tip'] == {'a': .2, 'b': .3}, res
    pg.click('#plTipOk'); assert pg.inner_text('#plTip') == '당점 ●'
    S("()=>__pool.setAim(0,30,{a:0,b:0})"); pg.click('#plShot'); res['armed'] = [S("()=>__pool.state"), pg.inner_text('#plShot'), pg.is_visible('#plCancel')]; assert res['armed'] == ['armed', '발사', True], res
    pg.click('#plCancel'); assert S("()=>__pool.state") == 'aim'; pg.click('#plShot'); q0 = screen(1400, 600); pg.mouse.move(*q0); pg.mouse.down(); pg.mouse.move(*screen(1400, 640), steps=3); fine = S("()=>__pool.aim.angle"); pg.mouse.up()
    res['fine_turn_then_fire'] = [round(fine, 2), S("()=>__pool.state")]; assert 358 < fine < 360 and res['fine_turn_then_fire'][1] == 'running', res     # a quarter of the turn while armed; letting go shoots
    pg.wait_for_function("()=>__pool.state==='aim'", timeout=30000)
    # ---- eight-ball: break behind the head line, groups, fouls and the cue ball in hand, the 8
    pg.click('#plMenu'); pg.click('#plNewDuel'); pg.wait_for_timeout(150)
    res['duel_start'] = S("()=>({g:__pool.game,chips:document.getElementById('plStatus').textContent,ok:__pool.fits(0,500,300),far:__pool.fits(0,900,300)})"); assert res['duel_start']['g']['breakShot'] and res['duel_start']['ok'] and not res['duel_start']['far'] and '1P 브레이크' in res['duel_start']['chips'], res
    h0 = screen(W / 4, H / 2); pg.mouse.move(*h0); pg.mouse.down(); pg.mouse.move(*screen(1200, 300), steps=6); pg.mouse.up(); kx = S("()=>__pool.pos[0].x"); assert kx <= W / 4 + .01, kx          # cannot leave the kitchen
    o1 = S("()=>__pool.pos.slice(1).map(q=>[q.x,q.y])"); a1 = screen(*o1[0]); pg.mouse.move(*a1); pg.mouse.down(); pg.mouse.move(a1[0] - 60, a1[1] - 60, steps=4); pg.mouse.up(); assert S("()=>__pool.pos.slice(1).map(q=>[q.x,q.y])") == o1, 'object balls are not moved by hand in a game'
    S("()=>{__pool.setAim(0,100);__pool.fire();__pool.finishNow()}"); g = S("()=>__pool.game"); res['after_break'] = g; assert g['breakShot'] is False and g['groups'] == [None, None] and g['shots'] == 1, g
    G = lambda **k: {'turn': 0, 'groups': [None, None], 'breakShot': False, 'inHand': False, 'kitchen': False, 'over': False, 'winner': -1, 'shots': 3, **k}
    cue, ang = toward((1900, 900), (W - 20, H - 20)); far = {2: (500, 300), 8: (700, 900), 10: (300, 700), 12: (900, 200)}
    r = play(layout(cue, {11: (1900, 900), **far}), ang, 40, G()); res['open_table_pot'] = r['game']; assert r['game']['groups'] == ['stripe', 'solid'] and r['game']['turn'] == 0 and 11 not in r['on'], r
    r = play(layout(cue, {11: (1900, 900), **far}), ang, 40, G(groups=['solid', 'stripe'])); res['wrong_ball_first'] = [r['game']['turn'], r['game']['inHand'], r['msg']]; assert r['game']['turn'] == 1 and r['game']['inHand'] and '파울' in r['msg'], r
    assert S("()=>document.querySelector('#plSvg circle[stroke-dasharray=\"14 10\"]').getAttribute('visibility')") == 'visible' and S("()=>__pool.fits(0,2000,300)")      # ball in hand anywhere
    r = play(layout((W - 500, H - 500), far), -45, 40, G(groups=['solid', 'stripe'])); res['scratch'] = [r['game']['turn'], r['game']['inHand'], r['msg'], 0 in r['on']]; assert res['scratch'][:2] == [1, True] and res['scratch'][3], r
    r = play(layout(cue, {8: (1900, 900), 10: (300, 700)}), ang, 40, G(groups=['solid', 'stripe'])); res['eight_wins'] = [r['state'], r['game']['winner'], pg.inner_text('#plOverTitle'), pg.is_visible('#plOverBox')]; assert res['eight_wins'] == ['over', 0, '🏆 1P 승리', True], r
    pg.click('#plAgain'); g = S("()=>__pool.game"); res['next_game_breaker'] = g['turn']; assert g['turn'] == 1 and g['breakShot'] and S("()=>__pool.pos.filter(q=>!q.off).length") == 16, g
    r = play(layout(cue, {8: (1900, 900), 3: (300, 700), 10: (300, 300)}), ang, 40, G(groups=['solid', 'stripe'])); res['early_eight'] = [r['state'], r['game']['winner']]; assert res['early_eight'] == ['over', 1], r
    pg.click('#plOverExit'); pg.wait_for_timeout(100)
    # ---- back on the carom table, untouched
    res['back'] = S("()=>({pool:document.getElementById('pool').hidden,kind:__carom.kind,balls:__carom.engine.balls.length})"); assert res['back'] == {'pool': True, 'kind': 'spin', 'balls': 4}, res
    S("()=>{__carom.setAim(20,40);__carom.shoot();__carom.finishNow()}"); assert S("()=>__carom.engine.time") > 0
    c.close()
    # ---- a phone held upright: the surface is turned, touches still land where the finger is
    c, pg = ctx(390, 844); S = lambda expr, arg=None: pg.evaluate(expr, arg)
    S("()=>{__pool.open();__pool.rack('free')}"); pg.wait_for_timeout(300); assert S("()=>document.getElementById('app').classList.contains('rot')")
    S(f"()=>__pool.setBalls({layout((600, 600), {5: (1500, 400)})})"); a = screen(1500, 400); bto = screen(1800, 700)
    pg.mouse.move(*a); pg.mouse.down(); pg.mouse.move((a[0] + bto[0]) / 2, (a[1] + bto[1]) / 2, steps=4); pg.mouse.move(*bto, steps=4); pg.mouse.up(); pg.wait_for_timeout(80)
    res['upright_ball_dragged'] = S("()=>[__pool.pos[5].x,__pool.pos[5].y]"); assert abs(res['upright_ball_dragged'][0] - 1800) < 10 and abs(res['upright_ball_dragged'][1] - 700) < 10, res
    bar = S("()=>{const r=document.getElementById('plPow').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}"); v = (214 - 2.08 * 70) / 220; pg.mouse.click(bar[0] + bar[2] * (1 - v), bar[1] + bar[3] / 2); res['upright_power'] = S("()=>__pool.aim.power"); assert abs(res['upright_power'] - 70) <= 1, res
    pg.screenshot(path='/tmp/pool_upright.png'); c.close(); b.close()
print(json.dumps(res, ensure_ascii=False)[:3000]); print('errors', errors); assert not errors, errors; print('e2e34 ok')
