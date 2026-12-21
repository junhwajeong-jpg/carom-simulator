# 4.5: who breaks (lower handicap; rock-paper-scissors only when level), no-limit as the last choice, table heater (cloth x1.25 when off,
# host decides online, missions always heated), innings and averages on the scoreboard, profile photos in an online room,
# and the other player's aiming hidden until the shot.
import json, shutil, threading, http.server, functools, pathlib, subprocess, sys, time, random
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site26'; shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
# two made-up pictures: an upright one, and a noisy wide one that has to be squeezed to fit one message
im = Image.new('RGB', (600, 900), (236, 150, 60)); g = ImageDraw.Draw(im); g.ellipse((180, 200, 420, 440), fill=(40, 90, 200)); g.rectangle((0, 700, 600, 900), fill=(30, 30, 30)); im.save(ROOT / 'tests/pic_a.jpg', quality=90)
random.seed(4); im = Image.new('RGB', (900, 500)); im.putdata([(random.randrange(256), random.randrange(256), random.randrange(256)) for _ in range(900 * 500)]); im.save(ROOT / 'tests/pic_b.png')
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8921), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
bk = subprocess.Popen([sys.executable, str(ROOT / 'tests/broker.py'), '8922']); time.sleep(.8)
errors = []; res = {}
S = lambda pg, expr, arg=None: pg.evaluate(expr, arg)
def wait(pg, expr, ms=8000):
    t = time.time()
    while time.time() - t < ms / 1000:
        if S(pg, expr): return True
        pg.wait_for_timeout(60)
    return False
ST = "()=>{const d=__carom.duel,n=__carom.net;return {turn:d.turn,over:d.over,heat:d.heat,s:d.p.map(p=>p.score),inn:d.p.map(p=>p.innings),seq:n.seq,pos:__carom.engine.balls.map(b=>[+b.x.toFixed(6),+b.y.toFixed(6)])}}"
try:
  with sync_playwright() as p:
    b = p.chromium.launch()
    def page(w=844, h=390):
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True)
        c.add_init_script("window.__caromRelays=['ws://127.0.0.1:8922/mqtt']")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8921/index.html'); pg.wait_for_function("()=>window.__carom"); pg.wait_for_timeout(400); (pg.check('#guideNever'), pg.click('#guideClose')); return pg
    A = page()
    # ---- the frame: neon rim drawn, no filter on it; heater lamp lit
    res['table'] = S(A, "()=>({rim:document.querySelectorAll('#neonRim rect').length,filter:!!document.querySelector('#neonRim [filter]'),lamp:document.querySelector('#heatLamp').classList.contains('on'),W:__carom.engine.width||2448,R:__carom.engine.balls[0].r||32.75})")
    assert res['table']['rim'] == 4 and not res['table']['filter'] and res['table']['lamp'], res['table']
    # ---- who breaks on one phone
    def first(expr): S(A, expr); A.wait_for_timeout(120); t = S(A, "()=>__carom.duel.turn"); S(A, "()=>__carom.exitDuel()"); return t
    res['break'] = {'150v120': first("()=>__carom.startDuel(150,120,0,true,2,false,0)"), '120v150_form_says_2P': first("()=>__carom.startDuel(120,150,1,true,2,false,0)"), 'level_1P': first("()=>__carom.startDuel(150,150,0,true,2,false,0)"), 'level_2P': first("()=>__carom.startDuel(150,150,1,true,2,false,0)"),
                    'three_ball_8v5': first("()=>__carom.startDuel(8,5,0,true,2,true,0)"), 'three_players': first("()=>__carom.startDuelN('three',[50,30,80],{})"), 'teams_B_lower': first("()=>__carom.startDuelN('team',[30,30,50,30],{})"), 'teams_level': first("()=>__carom.startDuelN('team',[30,50,50,30],{})"),
                    'low': S(A, "()=>[__carom.lowSeats('two',[150,120]),__carom.lowSeats('two',[80,80]),__carom.lowSeats('three',[50,30,30]),__carom.lowSeats('team',[30,30,50,30])]")}
    assert res['break'] == {'150v120': 1, '120v150_form_says_2P': 0, 'level_1P': 0, 'level_2P': 1, 'three_ball_8v5': 1, 'three_players': 1, 'teams_B_lower': 1, 'teams_level': 0, 'low': [[1], [0, 1], [1, 2], [1]]}, res['break']
    # the form: level players choose who breaks; otherwise it only says who does. The time limit ends with "no limit"
    first("()=>__carom.startDuel(150,150,0,true,2,false,20)")   # back to two level players for the form
    A.click('#duelBtn'); A.wait_for_timeout(120)
    lim = lambda: A.inner_text('.duelrow:has([data-act="lim+"]) strong')
    for _ in range(8): A.click('[data-act="lim-"]')
    seen = [lim()]
    for _ in range(8): A.click('[data-act="lim+"]'); seen.append(lim())
    res['limit'] = {'up': seen}
    assert seen == ['10초', '15초', '20초', '30초', '40초', '60초', '무제한', '무제한', '무제한'], res['limit']
    res['form_level'] = S(A, "()=>!!document.querySelector('[data-act=first0]')")
    A.click('[data-act="h1-"]'); A.wait_for_timeout(80); res['form_unequal'] = [S(A, "()=>!!document.querySelector('[data-act=first0]')"), '수지가 낮은 2P' in A.inner_text('#duelBody')]
    A.click('[data-act="h1+"]'); A.click('[data-act="close"]'); assert res['form_level'] and res['form_unequal'] == [False, True], res
    # ---- heater: the cloth coefficient, nothing else
    roll = "()=>{const b0=__carom.engine.balls[0],x=b0.x,y=b0.y;__carom.setAim(0,1);__carom.shoot();__carom.finishNow();const b=__carom.engine.balls[0];return [Math.hypot(b.x-x,b.y-y),__carom.engine.cushionHits+__carom.engine.ballHits]}"
    S(A, "()=>__carom.setKind('classic')"); A.wait_for_timeout(80)   # the classic engine first (spin is the default since 4.11)
    S(A, "()=>__carom.setBalls([{x:400,y:300},{x:2000,y:1000},{x:2100,y:1100},{x:2200,y:200}])")
    def dist(): r = S(A, roll); assert r[1] == 0, ('the test roll must not touch anything', r); return r[0]
    A.click('#face'); A.wait_for_timeout(100); res['menu'] = S(A, "()=>[...document.querySelectorAll('.errgrid button')].filter(b=>!b.hidden).map(b=>b.textContent)"); A.click('#erClose')
    assert '🔥 온돌 끄기' in res['menu'], res['menu']
    cfg_on = S(A, "()=>({...__carom.engine.config})"); d_on = dist()
    A.click('#face'); A.wait_for_timeout(100); A.click('#erHeat'); A.wait_for_timeout(150)
    cfg_off = S(A, "()=>({...__carom.engine.config})"); d_off = dist()
    res['heater_classic'] = {'friction': [cfg_on['friction'], cfg_off['friction']], 'other_values_same': all(cfg_on[k] == cfg_off[k] for k in cfg_on if k != 'friction') and set(cfg_on) == set(cfg_off), 'roll_mm': [round(d_on, 2), round(d_off, 2)], 'ratio': round(d_off / d_on, 4), 'lamp_off': not S(A, "()=>document.querySelector('#heatLamp').classList.contains('on')"), 'toast': A.inner_text('#toast'), 'saved': S(A, "()=>localStorage.getItem('jun-carom-heat-v1')")}
    assert abs(cfg_off['friction'] - cfg_on['friction'] * 1.25) < 1e-12 and res['heater_classic']['other_values_same'] and abs(res['heater_classic']['ratio'] - .8) < .01 and res['heater_classic']['lamp_off'] and res['heater_classic']['saved'] == '0', res['heater_classic']
    # the replay of that cold shot stays cold after the heater is switched back on
    S(A, "()=>__carom.setHeat(true)"); S(A, "()=>{document.getElementById('replay').click()}"); A.wait_for_timeout(100); S(A, "()=>__carom.finishNow()"); A.wait_for_timeout(100)
    res['replay_keeps_cloth'] = [S(A, "()=>__carom.lastShot.cold"), abs(S(A, "()=>__carom.engine.config.friction") - cfg_on['friction'] * 1.25) < 1e-12]; assert res['replay_keeps_cloth'] == [True, True], res['replay_keeps_cloth']
    S(A, "()=>__carom.setHeat(false)")
    # spin engine: only the rolling resistance
    S(A, "()=>__carom.setKind('spin')"); A.wait_for_timeout(100); c2 = S(A, "()=>({...__carom.engine.config})"); d2 = dist(); S(A, "()=>__carom.setHeat(true)"); c1 = S(A, "()=>({...__carom.engine.config})"); d1 = dist()
    res['heater_spin'] = {'roll': [c1['rollFriction'], c2['rollFriction']], 'slide_same': c1['slideFriction'] == c2['slideFriction'], 'others_same': all(c1[k] == c2[k] for k in c1 if k != 'rollFriction'), 'ratio': round(d2 / d1, 4)}
    assert abs(c2['rollFriction'] - c1['rollFriction'] * 1.25) < 1e-12 and res['heater_spin']['others_same'] and .78 < res['heater_spin']['ratio'] < .9, res['heater_spin']
    S(A, "()=>__carom.setKind('classic')"); S(A, "()=>__carom.setHeat(false)")
    # a mission plays heated whatever the switch says, and the switch cannot be turned there
    S(A, "()=>__carom.startMission(__carom.missions[0].id)"); A.wait_for_timeout(150)
    A.click('#face'); A.wait_for_timeout(100)
    res['mission'] = {'friction': S(A, "()=>__carom.engine.config.friction"), 'on': S(A, "()=>__carom.heatOn"), 'lamp': S(A, "()=>document.querySelector('#heatLamp').classList.contains('on')"), 'switch_off': S(A, "()=>document.getElementById('erHeat').disabled"), 'refused': S(A, "()=>__carom.setHeat(true)") is False}
    A.click('#erClose'); S(A, "()=>__carom.exitMission()"); A.wait_for_timeout(100)
    assert res['mission'] == {'friction': cfg_on['friction'], 'on': True, 'lamp': True, 'switch_off': True, 'refused': True}, res['mission']
    res['after_mission'] = [S(A, "()=>__carom.heat"), abs(S(A, "()=>__carom.engine.config.friction") - cfg_on['friction'] * 1.25) < 1e-12]; assert res['after_mission'] == [False, True]
    # a duel on one phone takes the switch as it stands, and keeps it after a reload
    S(A, "()=>__carom.startDuel(30,30,0,false,2,false,0)"); A.wait_for_timeout(150)
    res['duel_cold'] = [S(A, "()=>__carom.duel.heat"), abs(S(A, "()=>__carom.engine.config.rollFriction") - c1['rollFriction'] * 1.25) < 1e-12]
    # ---- innings and averages
    card = lambda pg=A: pg.inner_text('#duelCards').replace('\n', '|')
    seq = [card()]
    out = lambda code: (S(A, f"()=>{{__carom.duelOutcome('{code}',0);__carom.setAim(10,40)}}"), A.wait_for_timeout(80))   # the hook scores a turn without a shot; setAim redraws
    out('score'); out('score'); runs = "()=>[...document.querySelectorAll('#duelCards .rb')].map(n=>[n.classList.contains('on'),n.textContent,getComputedStyle(n).backgroundColor])"
    res['run_in_this_inning'] = [seq[0], card(), S(A, runs)]   # as on a broadcast scoreboard: the shooter's ball-coloured circle carries the points of this inning
    assert '0/3|0|1이닝' in seq[0] and '2/3|2|1이닝' in res['run_in_this_inning'][1] and res['run_in_this_inning'][2] == [[True, '2', 'rgb(241, 237, 224)'], [False, '', 'rgb(245, 189, 10)']], res['run_in_this_inning']
    out('miss'); res['run_passes_on'] = S(A, runs); assert res['run_passes_on'] == [[False, '', 'rgb(241, 237, 224)'], [True, '0', 'rgb(245, 189, 10)']], res['run_passes_on']
    seq.append(card()); out('one'); seq.append(card()); out('foul'); seq.append(card())
    res['innings'] = {'cards': seq, 'avg': [S(A, "()=>__carom.avg(0)"), S(A, "()=>__carom.avg(1)")], 'inn': S(A, "()=>__carom.duel.p.map(q=>q.innings)"), 'score': S(A, "()=>__carom.duel.p.map(q=>q.score)")}
    assert '1이닝' in seq[0] and 'Avg –' in seq[0] and '1이닝' in seq[1] and 'Avg 2.00' in seq[1] and '2이닝' in seq[2] and res['innings']['inn'] == [2, 1] and res['innings']['score'] == [1, 0] and res['innings']['avg'] == ['0.50', '0.00'], res['innings']
    A.click('#duelBtn'); A.wait_for_timeout(120); res['live_table'] = A.inner_text('#duelBody').replace('\n', '|')[:200]; assert 'Avg' in res['live_table'] and '온돌 끔' in res['live_table'] and '0.50' in res['live_table'], res['live_table']
    A.click('[data-act="close"]'); A.reload(); A.wait_for_function("()=>window.__carom"); A.wait_for_timeout(500)
    res['duel_cold'] += [S(A, "()=>__carom.duel&&__carom.duel.heat"), abs(S(A, "()=>__carom.engine.config.rollFriction") - c1['rollFriction'] * 1.25) < 1e-12]; assert res['duel_cold'] == [False, True, False, True], res['duel_cold']
    A.click('#face'); A.wait_for_timeout(100); res['duel_switch'] = [A.inner_text('#erHeat'), S(A, "()=>document.getElementById('erHeat').disabled")]; A.click('#erClose'); assert res['duel_switch'] == ['🔥 온돌 꺼짐', True], res['duel_switch']
    S(A, "()=>__carom.exitDuel()"); A.wait_for_timeout(100)

    # ---- online: photos, level players (rock-paper-scissors), hidden aim, the host's heater
    B = page()
    # host: photo from the album through the form (the heater is still off on this phone)
    A.click('#duelBtn'); A.wait_for_timeout(100); A.click('[data-act="mode-host"]'); A.wait_for_timeout(80); A.fill('#nameIn', '준부장')
    for _ in range(5): A.click('[data-act="h0-"]')
    for _ in range(4): A.click('[data-act="lim+"]')
    A.click('[data-act="pic"]'); A.wait_for_timeout(100); res['pic_ask'] = {'shown': A.is_visible('#picAsk'), 'del_off': S(A, "()=>document.getElementById('picDel').disabled"), 'inputs': S(A, "()=>[document.getElementById('picCam').getAttribute('capture'),document.getElementById('picFile').hasAttribute('capture')]"), 'fits': S(A, "()=>{const r=document.querySelector('#picAsk .askbox').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight}")}
    assert res['pic_ask'] == {'shown': True, 'del_off': True, 'inputs': ['user', False], 'fits': True}, res['pic_ask']
    with A.expect_file_chooser() as fc: A.click('#picAlbum')
    assert fc.value.element.get_attribute('id') == 'picFile'; fc.value.set_files(str(ROOT / 'tests/pic_a.jpg'))
    assert wait(A, "()=>__carom.myPic.length>0", 5000)
    A.wait_for_timeout(100); A.screenshot(path=str(ROOT / 'tests/460_pic_ask.png')); A.click('#picClose')
    res['pic_a'] = {'chars': S(A, "()=>__carom.myPic.length"), 'saved': S(A, "()=>localStorage.getItem('jun-carom-pic-v1')===__carom.myPic"), 'button': S(A, "()=>{const b=document.querySelector('[data-act=pic]');return [b.classList.contains('mine'),getComputedStyle(b).backgroundImage.startsWith('url(\"data:image/jpeg;base64,'),b.textContent]}"),
                    'size': S(A, "()=>new Promise(r=>{const im=new Image();im.onload=()=>r([im.naturalWidth,im.naturalHeight]);im.onerror=()=>r(null);im.src='data:image/jpeg;base64,'+__carom.myPic})"),
                    'crop_shows_the_face_part': S(A, "()=>new Promise(r=>{const im=new Image();im.onload=()=>{const c=document.createElement('canvas');c.width=c.height=96;const g=c.getContext('2d');g.drawImage(im,0,0);const d=g.getImageData(48,36,1,1).data;r(d[2]>d[0])};im.src='data:image/jpeg;base64,'+__carom.myPic})")}
    assert 200 <= res['pic_a']['chars'] <= 6000 and res['pic_a']['saved'] and res['pic_a']['button'] == [True, True, ''] and res['pic_a']['size'] == [96, 96] and res['pic_a']['crop_shows_the_face_part'], res['pic_a']
    A.click('[data-act="host"]'); assert wait(A, "()=>__carom.net&&__carom.net.up"); code = S(A, "()=>__carom.net.code")
    # guest: photo with the camera button; a noisy picture is squeezed until it fits
    B.click('#duelBtn'); B.wait_for_timeout(100); B.click('[data-act="mode-join"]'); B.wait_for_timeout(80); B.fill('#nameIn', '김대리')
    for _ in range(5): B.click('[data-act="h1-"]')
    B.click('[data-act="pic"]'); B.wait_for_timeout(100)
    with B.expect_file_chooser() as fc: B.click('#picShoot')
    assert fc.value.element.get_attribute('id') == 'picCam'; fc.value.set_files(str(ROOT / 'tests/pic_b.png'))
    assert wait(B, "()=>__carom.myPic.length>0", 8000); B.click('#picClose')
    res['pic_b'] = {'chars': S(B, "()=>__carom.myPic.length"), 'size': S(B, "()=>new Promise(r=>{const im=new Image();im.onload=()=>r([im.naturalWidth,im.naturalHeight]);im.onerror=()=>r(null);im.src='data:image/jpeg;base64,'+__carom.myPic})")}
    assert 200 <= res['pic_b']['chars'] <= 6000 and res['pic_b']['size'] and res['pic_b']['size'][0] <= 96, res['pic_b']
    for ch in code: B.click(f'[data-act="k{ch}"]')
    B.click('[data-act="join"]')
    # level (30 : 30): rock-paper-scissors, with both photos on both phones
    assert wait(A, "()=>__carom.net.stage==='rps'&&!document.getElementById('duelBox').hidden") and wait(B, "()=>__carom.net.stage==='rps'&&!document.getElementById('duelBox').hidden")
    res['pics_both'] = wait(A, "()=>__carom.pics.every(n=>n>0)", 8000) and wait(B, "()=>__carom.pics.every(n=>n>0)", 8000); assert res['pics_both'], [S(A, "()=>__carom.pics"), S(B, "()=>__carom.pics")]
    shown = "()=>[...document.querySelectorAll('#duelBody .vs .pp')].map(n=>getComputedStyle(n).backgroundImage.length>200)"
    res['rps_vs'] = [S(A, shown), S(B, shown), '온돌' not in B.inner_text('#duelBody')]; assert res['rps_vs'][0] == [True, True] and res['rps_vs'][1] == [True, True], res['rps_vs']
    res['same_picture_arrived'] = S(A, "()=>document.getElementById('picCss').textContent.includes(__carom.myPic)") and S(B, "(d)=>document.getElementById('picCss').textContent.includes(d)", S(A, "()=>__carom.myPic")); assert res['same_picture_arrived']
    A.wait_for_timeout(100); A.screenshot(path=str(ROOT / 'tests/461_rps.png'))
    A.click('[data-act="rps0"]'); B.wait_for_timeout(300); res['no_peek'] = S(B, "()=>__carom.rpsState.done===null&&!document.getElementById('duelBody').innerText.includes('가위 ·')")
    B.click('[data-act="rps0"]'); res['tie'] = wait(A, "()=>__carom.rpsState.ties===1&&__carom.rpsState.my===null") and wait(B, "()=>__carom.rpsState.ties===1&&__carom.rpsState.my===null")
    A.click('[data-act="rps0"]'); B.click('[data-act="rps1"]'); res['rps_done'] = wait(A, "()=>__carom.rpsState&&__carom.rpsState.done&&__carom.rpsState.done.winner===1", 4000)   # scissors against rock: the guest breaks
    assert res['no_peek'] and res['tie'] and res['rps_done'], res
    assert wait(A, "()=>!!__carom.duel") and wait(B, "()=>!!__carom.duel"); B.wait_for_timeout(250)
    a, g = S(A, ST), S(B, ST)
    res['start'] = {'turn': [a['turn'], g['turn']], 'heat': [a['heat'], g['heat']], 'cloth': [S(A, "()=>__carom.engine.config.rollFriction"), S(B, "()=>__carom.engine.config.rollFriction")], 'guest_own_switch': S(B, "()=>__carom.heat"), 'lampB': S(B, "()=>document.querySelector('#heatLamp').classList.contains('on')"),
                    'flash': [S(A, "()=>[!document.getElementById('turnPic').hidden,document.getElementById('turnPicName').textContent]"), S(B, "()=>[!document.getElementById('turnPic').hidden,document.getElementById('turnPicName').textContent]")],
                    'cardsA': card(A), 'chips': [S(A, "()=>[...document.querySelectorAll('#duelCards .pp')].map(n=>[n.className,getComputedStyle(n).backgroundImage.length>200])"), S(B, "()=>[...document.querySelectorAll('#duelCards .pp')].map(n=>[n.className,getComputedStyle(n).backgroundImage.length>200])")]}
    assert res['start']['turn'] == [1, 1] and res['start']['heat'] == [False, False] and abs(res['start']['cloth'][0] - c1['rollFriction'] * 1.25) < 1e-12 and res['start']['cloth'][0] == res['start']['cloth'][1] and res['start']['guest_own_switch'] is True and res['start']['lampB'] is False, res['start']
    assert res['start']['flash'] == [[True, '김대리 차례'], [True, '내 차례']] and res['start']['chips'][0] == [['pp s0', True], ['pp s1 b1', True]] and res['start']['chips'][1] == res['start']['chips'][0] and '1이닝' in res['start']['cardsA'], res['start']
    A.screenshot(path=str(ROOT / 'tests/462_online_A.png')); B.screenshot(path=str(ROOT / 'tests/463_online_B.png'))
    # the host watches: no cue, no path, and nothing of the guest's aiming arrives
    a0 = S(A, "()=>[__carom.angle,__carom.power,__carom.tip[0],__carom.tip[1]]"); S(B, "()=>{__carom.setTip(1,-1);__carom.setAim(123.45,67)}"); A.wait_for_timeout(900)
    res['aim_hidden'] = {'unchanged': S(A, "()=>[__carom.angle,__carom.power,__carom.tip[0],__carom.tip[1]]") == a0, 'cue': S(A, "()=>document.getElementById('aim').getAttribute('visibility')"), 'shooter': S(B, "()=>document.getElementById('aim').getAttribute('visibility')"), 'label': A.inner_text('#engineState'), 'aim_messages': 0}
    assert res['aim_hidden']['unchanged'] and res['aim_hidden']['cue'] == 'hidden' and res['aim_hidden']['shooter'] == 'visible' and res['aim_hidden']['label'] == '상대 차례', res['aim_hidden']
    S(B, "()=>__carom.setTip(0,0)")
    # an old-style aim message, should one arrive, changes nothing either
    ids = S(A, "()=>__carom.netIds"); S(A, "(m)=>__carom.netFake(JSON.stringify(m))", {'t': 'aim', 'g': S(A, "()=>__carom.net.g"), 'seq': a['seq'], 'a': 33, 'p': 99, 'ta': 0, 'tb': 0, 'i': ids[1], 'v': 6})
    assert S(A, "()=>[__carom.angle,__carom.power]") == a0[:2]
    # the shot itself is seen: both phones play it on the cold cloth and end the same
    S(B, "()=>{__carom.setAim(200,60);__carom.shoot()}"); assert wait(A, "()=>__carom.state==='running'", 3000); res['shot_seen'] = S(A, "()=>[Math.abs(__carom.angle-200)<1e-6,__carom.power,__carom.lastShot.cold]")
    S(B, "()=>__carom.finishNow()"); S(A, "()=>__carom.finishNow()"); assert wait(B, "()=>__carom.state==='finished'", 20000) and wait(A, "()=>__carom.state==='finished'&&!__carom.net.wait", 20000); A.wait_for_timeout(200)
    a, g = S(A, ST), S(B, ST); res['after_shot'] = {'same': a == g, 'turn': a['turn'], 'inn': a['inn']}; assert res['shot_seen'] == [True, 60, True] and a == g, (res['shot_seen'], a, g)
    # bad photo messages are ignored: wrong letters, too long, from a stranger
    good = S(B, "()=>__carom.myPic"); before = S(A, "()=>document.getElementById('picCss').textContent")
    for bad in [{'t': 'pic', 'd': 'x' * 300 + '");}body{display:none}', 'i': ids[1]}, {'t': 'pic', 'd': 'A' * 6001, 'i': ids[1]}, {'t': 'pic', 'd': 'A' * 400, 'i': 'zzzzzzzz'}]:
        S(A, "(m)=>__carom.netFake(JSON.stringify(m))", {**bad, 'v': 6, 'ph': 'deadbeef'})
    res['bad_pics_ignored'] = S(A, "()=>document.getElementById('picCss').textContent") == before and A.is_visible('#board'); assert res['bad_pics_ignored']
    # the guest takes the photo away: it goes from the host's screen too (the next message says so)
    S(B, "()=>__carom.setMyPic('')"); res['removed'] = wait(A, "()=>__carom.pics[1]===0", 9000); assert res['removed'], S(A, "()=>__carom.pics")
    A.wait_for_timeout(200)
    res['chips_after_removal'] = S(A, "()=>[...document.querySelectorAll('#duelCards .dcard')].map(n=>[!!n.querySelector('.pp'),!!n.querySelector('.rb')])"); assert res['chips_after_removal'] == [[True, True], [False, True]], res['chips_after_removal']
    S(B, "(d)=>__carom.setMyPic(d)", good); assert wait(A, "()=>__carom.pics[1]>0", 9000)
    # the guest reloads: the room, the cold cloth and both photos come back
    B.wait_for_timeout(500); B.reload(); B.wait_for_function("()=>window.__carom"); B.wait_for_timeout(600)
    res['guest_reload'] = wait(B, "()=>__carom.net&&__carom.net.up&&__carom.net.stage==='play'", 8000) and wait(B, "()=>__carom.pics.every(n=>n>0)", 9000) and S(B, ST) == S(A, ST) and S(B, "()=>__carom.duel.heat") is False
    assert res['guest_reload'], [S(B, "()=>__carom.pics"), S(B, ST), S(A, ST)]
    # the in-game table and the winner's ceremony carry the photos too
    A.click('#duelBtn'); A.wait_for_timeout(120); res['table_pics'] = S(A, "()=>document.querySelectorAll('#duelBody .score .pp').length"); A.click('[data-act="close"]'); assert res['table_pics'] == 2
    A.screenshot(path=str(ROOT / 'tests/464_cards.png'), clip={'x': 80, 'y': 0, 'width': 520, 'height': 44})
    S(A, "()=>__carom.exitDuel()"); B.wait_for_timeout(300); S(B, "()=>__carom.exitDuel()")

    # ---- the host's heater on: the guest (whose own switch is off) plays heated; a narrow phone with long names still fits
    S(A, "()=>__carom.setHeat(true)"); S(B, "()=>__carom.setHeat(false)")
    C = page(667, 375); S(C, "(d)=>__carom.setMyPic(d)", good)
    S(A, "()=>__carom.netHost(150,true,'준부장준부장준부장',2,false,0)"); assert wait(A, "()=>__carom.net&&__carom.net.up"); code = S(A, "()=>__carom.net.code")
    S(C, f"()=>__carom.netJoin('{code}',120,'김대리김대리김대리')")
    assert wait(A, "()=>!!__carom.duel", 9000) and wait(C, "()=>!!__carom.duel", 9000); C.wait_for_timeout(300)
    res['unequal_online'] = {'rps': S(A, "()=>__carom.rpsState"), 'turn': [S(A, "()=>__carom.duel.turn"), S(C, "()=>__carom.duel.turn")], 'heat': [S(A, "()=>__carom.duel.heat"), S(C, "()=>__carom.duel.heat")], 'cloth': [S(A, "()=>__carom.engine.config.rollFriction"), S(C, "()=>__carom.engine.config.rollFriction")], 'lampC': S(C, "()=>document.querySelector('#heatLamp').classList.contains('on')")}
    assert res['unequal_online'] == {'rps': None, 'turn': [1, 1], 'heat': [True, True], 'cloth': [c1['rollFriction'], c1['rollFriction']], 'lampC': True}, res['unequal_online']
    assert wait(C, "()=>__carom.pics.every(n=>n>0)", 9000)
    fit = "()=>{const bar=document.getElementById('duelCards').parentElement.getBoundingClientRect(),kids=[...document.getElementById('duelCards').parentElement.children].filter(n=>!n.hidden&&n.getBoundingClientRect().width>0);const last=Math.max(...kids.map(n=>n.getBoundingClientRect().right));return {bar:Math.round(bar.right),last:Math.round(last),chips:[...document.querySelectorAll('#duelCards .dcard,#duelCards .inn')].map(n=>Math.round(n.getBoundingClientRect().width)),avg:[...document.querySelectorAll('#duelCards .nm small')].map(n=>[n.textContent,n.getBoundingClientRect().width>20])}}"
    res['narrow'] = S(C, fit); res['wide'] = S(A, fit)
    C.screenshot(path=str(ROOT / 'tests/465_narrow.png')); A.screenshot(path=str(ROOT / 'tests/466_wide_long.png'))
    assert res['narrow']['last'] <= res['narrow']['bar'] + 1 and res['wide']['last'] <= res['wide']['bar'] + 1, (res['narrow'], res['wide'])
    S(C, "()=>__carom.exitDuel()"); A.wait_for_timeout(300); S(A, "()=>__carom.exitDuel()")
    b.close()
finally:
    bk.terminate()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('errors', errors)
assert not errors, errors
