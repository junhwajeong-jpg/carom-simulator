# 4.3 (working copy): tablet app mode is not stretched under the system bar; the photo button offers camera or album;
# cushion answers ignore gathering and four-ball gathering can be switched off; a second helper can be switched to by tapping the picture
import json, shutil, threading, http.server, functools, pathlib, subprocess, re
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path('/home/claude'); SITE = ROOT / 'tests/site25'; SITE2 = ROOT / 'tests/site25h'
shutil.rmtree(SITE, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE)
# a build with one extra helper: mirrored pictures, two recorded lines, one line in words only
H = ROOT / 'src/helpers/zz_test'; shutil.rmtree(H, ignore_errors=True); (H / 'faces').mkdir(parents=True); (H / 'clips').mkdir()
from PIL import Image, ImageOps
for k in ['idle', 'score', 'fail', 'winner']: ImageOps.mirror(Image.open(ROOT / f'src/faces/{k}.webp')).save(H / 'faces' / f'{k}.webp', quality=70)
(H / 'helper.json').write_text(json.dumps({'name': '시험이'}, ensure_ascii=False), encoding='utf-8')
(H / 'lines.json').write_text(json.dumps([{'id': 't_score', 'key': 'score', 't': '들어갔다!'}, {'id': 't_start', 'key': 'start', 't': '한 판 하자!'}, {'id': 't_fail', 'key': 'fail', 't': '에이, 아깝네'}], ensure_ascii=False), encoding='utf-8')
shutil.copy(ROOT / 'src/voice/clips/score_1.mp3', H / 'clips/t_score.mp3'); shutil.copy(ROOT / 'src/voice/clips/start_1.mp3', H / 'clips/t_start.mp3')
try:
    subprocess.run(['python3', str(ROOT / 'sound/voice_pack.py'), str(H)], check=True, capture_output=True)
    subprocess.run(['python3', str(ROOT / 'build/build.py'), '/mnt/user-data/uploads/33d7c917-4_______.html'], check=True, capture_output=True)
    shutil.rmtree(SITE2, ignore_errors=True); shutil.copytree(ROOT / 'dist', SITE2)
finally:
    shutil.rmtree(H, ignore_errors=True); subprocess.run(['python3', str(ROOT / 'build/build.py'), '/mnt/user-data/uploads/33d7c917-4_______.html'], check=True, capture_output=True)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
for port, d in [(8763, SITE), (8764, SITE2)]:
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), functools.partial(Quiet, directory=str(d))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
OUT = """()=>{const W=innerWidth,H=innerHeight,o=[];for(const e of document.querySelectorAll('button,#face,#mini,.rail')){const b=e.getBoundingClientRect();if(!b.width||!b.height)continue;if(b.left<-1||b.top<-1||b.right>W+1||b.bottom>H+1)o.push(e.id||e.className)}return {stretched:document.documentElement.style.height,outside:o}}"""
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(w, h, port=8763, init='', ua=None):
        c = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=True, is_mobile=True, **({'user_agent': ua} if ua else {}))
        if init: c.add_init_script(init)
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' and '404' not in m.text else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto(f'http://localhost:{port}/index.html'); pg.wait_for_timeout(400); (pg.check('#guideNever'), pg.click('#guideClose')); pg.wait_for_timeout(150); return c, pg
    # --- tablet, opened as an installed app, upright: the page keeps the height the browser reports ---
    mm = "const mm=window.matchMedia.bind(window);window.matchMedia=q=>q.includes('display-mode: standalone')?{matches:true,media:q,addEventListener(){},removeEventListener(){},addListener(){},removeListener(){}}:mm(q);"
    scr = lambda w, h: f"Object.defineProperty(screen,'width',{{get:()=>{w}}});Object.defineProperty(screen,'height',{{get:()=>{h}}});"
    c, pg = page(800, 1208, init=scr(800, 1280) + mm, ua='Mozilla/5.0 (Linux; Android 14; SM-X510) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'); res['tablet_app_upright'] = pg.evaluate(OUT); c.close()
    assert res['tablet_app_upright'] == {'stretched': '', 'outside': []}, res['tablet_app_upright']
    c, pg = page(1280, 752, init=scr(1280, 800) + mm); res['tablet_app_wide'] = pg.evaluate(OUT); c.close(); assert not res['tablet_app_wide']['outside']
    # the iPhone home-screen app still gets its stretch
    c, pg = page(390, 797, init=scr(390, 844) + "Object.defineProperty(navigator,'standalone',{get:()=>true});"); res['iphone_app_upright'] = pg.evaluate(OUT); c.close()
    assert res['iphone_app_upright']['stretched'] == '844px', res['iphone_app_upright']   # (the test browser's window is not really that tall, so what lies 'outside' here means nothing)

    c, pg = page(844, 390); S = lambda expr, arg=None: pg.evaluate(expr, arg)
    def swap(): pg.click('#face'); pg.wait_for_timeout(120); pg.click('#erHelper'); pg.wait_for_timeout(250)   # helper picture -> errand menu -> change helper
    # --- the helper's errand menu: photo to answer, album, opening layout, fix the last photo ---
    assert not pg.locator('#photoBtn').count()   # the placement bar no longer carries a photo button
    pg.click('#face'); pg.wait_for_timeout(150)
    res['errand'] = {'shown': pg.is_visible('#errand'), 'title': pg.inner_text('#errandTitle'), 'items': S("()=>[...document.querySelectorAll('.errgrid button')].filter(b=>!b.hidden).map(b=>b.textContent)"), 'camera_input': S("()=>[document.querySelector('#photoCam').getAttribute('capture'),document.querySelector('#photoCam').accept]"), 'fits': S("()=>{const r=document.querySelector('.askbox.errand').getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight}")}
    assert res['errand']['shown'] and '아가씨' in res['errand']['title'] and len(res['errand']['items']) == 8 and any('대대' in x for x in res['errand']['items']) and any('온돌' in x for x in res['errand']['items']) and res['errand']['camera_input'] == ['environment', 'image/*'] and res['errand']['fits'], res['errand']
    pg.screenshot(path='/home/claude/tests/251_errand.png')
    with pg.expect_file_chooser() as fc: pg.click('#erShoot')
    res['errand']['camera_opens'] = fc.value.element.get_attribute('id'); assert res['errand']['camera_opens'] == 'photoCam' and not pg.is_visible('#errand')
    if pathlib.Path('/home/claude/photo/b.jpg').exists():
        # all four balls found: no confirmation screen — the balls are placed and the four-ball answer follows by itself
        before = S("()=>__carom.engine.balls.map(b=>[Math.round(b.x),Math.round(b.y)])"); fc.value.set_files('/home/claude/photo/b.jpg')
        pg.wait_for_function("()=>__carom.answers&&__carom.answers.list.length&&!__carom.solving", timeout=60000); pg.wait_for_timeout(200)
        after = S("()=>__carom.engine.balls.map(b=>[Math.round(b.x),Math.round(b.y)])")
        res['photo_to_answer'] = {'editor_skipped': not pg.is_visible('#photoBox'), 'balls_moved': after != before, 'white_at': after[0], 'answers': S("()=>__carom.answers.list.length"), 'toast': pg.inner_text('#toast')[:22], 'mode': S("()=>document.querySelector('#shotMode').getAttribute('aria-pressed')")}
        assert res['photo_to_answer']['editor_skipped'] and res['photo_to_answer']['balls_moved'] and abs(after[0][0] - 392) < 30 and abs(after[0][1] - 263) < 30 and '정답' in res['photo_to_answer']['toast'] and res['photo_to_answer']['mode'] == 'true', res['photo_to_answer']
        # fix the last photo: the editor opens again with the same picture
        pg.click('#face'); pg.wait_for_timeout(120); assert pg.is_visible('#erFix'); pg.click('#erFix'); pg.wait_for_timeout(200)
        res['fix'] = {'editor': pg.is_visible('#photoBox'), 'balls': len(S("()=>__carom.photo.balls")), 'drawn': S("()=>{const c=document.querySelector('#photoCanvas');return c.width>100&&c.getContext('2d').getImageData(c.width>>1,c.height>>1,1,1).data[3]===255}")}
        assert res['fix'] == {'editor': True, 'balls': 4, 'drawn': True}; pg.click('#photoCancel')
        # a picture where a ball is missing opens the editor instead of guessing
        open('/home/claude/tests/blank_cloth.png', 'wb').write(__import__('base64').b64decode(S("()=>{const c=document.createElement('canvas');c.width=600;c.height=400;const g=c.getContext('2d');g.fillStyle='#7a6a55';g.fillRect(0,0,600,400);g.fillStyle='#2f74d0';g.beginPath();g.moveTo(180,60);g.lineTo(420,60);g.lineTo(560,360);g.lineTo(40,360);g.fill();g.fillStyle='#d03030';g.beginPath();g.arc(300,200,11,0,7);g.fill();return c.toDataURL('image/png').split(',')[1]}")))
        pg.click('#face'); pg.wait_for_timeout(120)
        with pg.expect_file_chooser() as fc: pg.click('#erAlbum')
        res['errand']['album_opens'] = fc.value.element.get_attribute('id'); assert res['errand']['album_opens'] == 'photoFile'
        fc.value.set_files('/home/claude/tests/blank_cloth.png'); pg.wait_for_function("()=>__carom.photo&&__carom.photo.open", timeout=8000); pg.wait_for_timeout(150)
        res['incomplete'] = {'editor': pg.is_visible('#photoBox'), 'found': pg.inner_text('#photoFound'), 'toast': pg.inner_text('#toast')[:14]}; assert res['incomplete']['editor'] and '못 찾음' in res['incomplete']['found']; pg.click('#photoCancel')
    # opening layout: the same places as a duel's first shot, for the cue ball in use
    pg.click('#face'); pg.wait_for_timeout(120); pg.click('#erBreak'); pg.wait_for_timeout(150)
    res['opening'] = {'balls': S("()=>__carom.engine.balls.map(b=>[Math.round(b.x),Math.round(b.y)])"), 'toast': pg.inner_text('#toast'), 'spots': S("()=>[...document.querySelectorAll('#board circle')].filter(c=>c.getAttribute('cy')==='612'&&!c.id).map(c=>+c.getAttribute('cx')).sort((a,b)=>a-b)")}
    assert res['opening']['balls'] == [[612, 725], [612, 612], [1836, 612], [2142, 612]] and '초구' in res['opening']['toast'] and all(x in res['opening']['spots'] for x in (612, 1836, 2142)), res['opening']
    pg.click('#undo'); pg.wait_for_timeout(120)
    pg.click('#shotMode'); pg.wait_for_timeout(120)
    # --- answers ---
    def ask(btn):
        pg.click(btn); pg.wait_for_function("()=>!__carom.solving", timeout=60000); pg.wait_for_timeout(150)
        return S("()=>((__carom.answers||{}).list||[]).map(f=>({g:f.gather,c:f.w1+f.w2,w:+f.width.toFixed(2),s:Math.round(f.spread),a:+f.ang.toFixed(2),p:f.pw}))"), pg.inner_text('#toast')
    S("()=>__carom.setBalls([{x:500,y:700},{x:1500,y:400},{x:1900,y:900},{x:1100,y:300}])"); pg.wait_for_timeout(100)
    # the first helper: four-ball answers show the easy way, nothing about gathering
    assert S("()=>[__carom.helper.id,__carom.gather]") == ['main', False]
    off, t_off = ask('#answerBtn')
    res['four_plain'] = {'n': len(off), 'none_marked': not any(f['g'] for f in off), 'toast_plain': '다음 공' not in t_off and '모아치기' not in t_off, 'first': off[0], 'cushions_in_order': [f['c'] for f in off if f['w'] >= 0.1] == sorted(f['c'] for f in off if f['w'] >= 0.1), 'label': pg.inner_text('#answerBtn')}
    assert off and res['four_plain']['none_marked'] and res['four_plain']['toast_plain'] and res['four_plain']['cushions_in_order'] and '1/' in res['four_plain']['label']
    cu, t_cu = ask('#answerBtn3'); res['cushion'] = {'n': len(cu), 'none_marked': not any(f['g'] for f in cu), 'toast_plain': '다음 공' not in t_cu, 'three_or_more': all(f['c'] >= 3 for f in cu)}
    assert res['cushion']['none_marked'] and res['cushion']['toast_plain'] and res['cushion']['three_or_more']
    # tap the picture: the other helper, and with it gathering; the four-ball button recalculates instead of stepping on
    swap(); res['switch_mode'] = {'helper': S("()=>[__carom.helper.id,__carom.helper.name,__carom.gather]"), 'toast': pg.inner_text('#toast'), 'label_reset': pg.inner_text('#answerBtn')}
    assert res['switch_mode']['helper'] == ['h2', '삼촌', True] and '모아치기' in res['switch_mode']['toast'] and '/' not in res['switch_mode']['label_reset']
    on, t_on = ask('#answerBtn')
    res['four_gather'] = {'n': len(on), 'all_marked': all(f['g'] for f in on), 'toast_tells': '다음 공' in t_on and '모아치기' in t_on, 'first': on[0]}
    assert on and res['four_gather']['all_marked'] and res['four_gather']['toast_tells']
    cu2, t_cu2 = ask('#answerBtn3'); res['cushion']['same_with_the_gathering_helper'] = [f['a'] for f in cu2] == [f['a'] for f in cu] and '다음 공' not in t_cu2; assert res['cushion']['same_with_the_gathering_helper']
    pg.click('#menu'); pg.click('#tabs button[data-tab="view"]'); pg.wait_for_timeout(100); res['menu_hint'] = pg.inner_text('#gatherHint')[:40]; assert '삼촌' in res['menu_hint'] and '모아치기' in res['menu_hint']; pg.click('#sheetClose')
    pg.reload(); pg.wait_for_timeout(400); res['kept'] = S("()=>[__carom.helper.id,__carom.gather]"); assert res['kept'] == ['h2', True]
    swap(); assert S("()=>[__carom.helper.id,__carom.gather]") == ['main', False]
    # tapping the picture goes round every helper and comes back to the first
    h0 = S("()=>__carom.helper"); seen = [h0['id']]
    for _ in range(h0['n']): swap(); seen.append(S("()=>__carom.helper.id"))
    res['round'] = seen; assert seen[0] == 'main' and seen[-1] == 'main' and len(set(seen)) == h0['n']
    c.close()

    # --- two helpers ---
    c, pg = page(844, 390, port=8764); S = lambda expr, arg=None: pg.evaluate(expr, arg)
    def swap(): pg.click('#face'); pg.wait_for_timeout(120); pg.click('#erHelper'); pg.wait_for_timeout(250)
    snd0 = 0; snd = "()=>{const s=__carom.sound;return {clips:s.clips,spoken:s.spoken.slice(),silent:s.silent||0,tts:s.viaTts}}"
    src0 = S("()=>document.querySelector('#face').src.length"); total = S("()=>__carom.helper.n")
    for _ in range(total):
        swap(); pg.wait_for_timeout(150)
        if S("()=>__carom.helper.id") == 'zz_test': break
    h = S("()=>__carom.helper"); a = S(snd)
    res['switch'] = {'now': [h['id'], h['name'], h['n']], 'picture_changed': S("()=>document.querySelector('#face').src.length") != src0, 'toast': pg.inner_text('#toast'), 'greeting': [pg.inner_text('#say'), a['spoken'][-1] if a['spoken'] else None], 'situations': h['situations']}
    assert res['switch']['now'] == ['zz_test', '시험이', total] and total >= 2 and res['switch']['picture_changed'] and '시험이' in res['switch']['toast'] and res['switch']['greeting'] == ['한 판 하자!', 't_start']
    S("()=>__carom.startDuel(30,30,0,false,2,false,0)"); pg.wait_for_timeout(250)
    out = lambda code: (S("([a])=>__carom.duelOutcome(a,0)", [code]), pg.wait_for_timeout(150), S(snd), pg.inner_text('#say'), S("()=>document.querySelector('#say').classList.contains('off')"))
    _, _, s1, say1, off1 = out('score'); _, _, s2, say2, off2 = out('one'); _, _, s3, say3, off3 = out('foul')
    res['second_helper'] = {'recorded_line': [say1, s1['spoken'][-1]], 'words_only_line': [say2, s2['clips'] - s1['clips'], s2['silent'] - s1['silent'], s2['tts'] - s1['tts']], 'falls_back_to_general_line': [say3, s3['clips'] - s2['clips'], s3['tts'] - s2['tts']], 'no_line_at_all': S("()=>__carom.line('hurry')")}
    assert res['second_helper']['recorded_line'] == ['들어갔다!', 't_score'] and res['second_helper']['words_only_line'] == ['에이, 아깝네', 0, 1, 0] and res['second_helper']['falls_back_to_general_line'] == ['에이, 아깝네', 0, 0] and res['second_helper']['no_line_at_all'] == ''
    pg.reload(); pg.wait_for_timeout(400); res['kept_after_reload'] = S("()=>__carom.helper.id"); assert res['kept_after_reload'] == 'zz_test'
    swap(); res['back'] = [S("()=>__carom.helper.id"), pg.inner_text('#say')]; assert res['back'][0] == 'main' and res['back'][1] == '자, 시작해 볼까? 화이팅!'   # zz_test sorts last, so the next one is the first again
    c.close(); b.close()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('errors', errors); assert not errors
