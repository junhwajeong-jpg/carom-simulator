# 4.2: a photo of a real table -> the same layout. Opens each sample picture through the file input, compares what the page
# finds with the stand-alone run of the same module, moves a corner, turns the view round, and applies the layout.
import json, shutil, threading, http.server, functools, pathlib, subprocess, math
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site24'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8762), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
subprocess.run(['node', '/home/claude/photo/run.js'], check=True, capture_output=True); ref = json.load(open('/home/claude/photo/out.json'))
errors = []; res = {}
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True); pg = c.new_page()
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' and '404' not in m.text else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = lambda expr, arg=None: pg.evaluate(expr, arg)
    pg.goto('http://localhost:8762/index.html'); pg.wait_for_timeout(400); (pg.check('#guideNever'), pg.click('#guideClose')); pg.click('#placeMode'); pg.wait_for_timeout(150)
    over = S("()=>{const r=document.querySelector('#placeBar').getBoundingClientRect(),w=document.documentElement.clientWidth;return [Math.round(r.right),w,document.documentElement.scrollWidth]}"); res['bar'] = over; assert over[0] <= over[1] and over[2] <= over[1]
    for n in 'abc':
        pg.set_input_files('#photoFile', f'/home/claude/photo/{n}.jpg'); pg.wait_for_function("()=>__carom.photo&&__carom.photo.open", timeout=8000); pg.wait_for_timeout(150)
        st = S("()=>__carom.photo"); want = ref[n]['found']['balls']
        kinds = sorted(x['kind'] for x in st['balls']); far = []
        for wb in want:
            near = min((x for x in st['balls'] if x['kind'] == wb['kind']), key=lambda x: math.hypot(x['x'] - wb['x'], x['y'] - wb['y'])); far.append(round(math.hypot(near['x'] - wb['x'], near['y'] - wb['y']), 1))
        res[n] = {'auto': st['auto'], 'view': st['view'], 'kinds': kinds, 'vs_standalone_mm': far, 'found_text': pg.inner_text('#photoFound')}
        assert st['auto'] and st['view'] == 'short' and kinds == ['red', 'red', 'white', 'yellow'] and max(far) < 25, res[n]
        fit = S("()=>{const s=document.querySelector('#photoStage').getBoundingClientRect(),c=document.querySelector('#photoCanvas').getBoundingClientRect(),a=document.querySelector('#photoApply').getBoundingClientRect();return [c.width<=s.width+1&&c.height<=s.height+1, a.bottom<=innerHeight, a.right<=innerWidth]}"); pg.screenshot(path=f'/home/claude/tests/240_{n}.png'); assert all(fit), fit
        pg.screenshot(path=f'/home/claude/tests/240_{n}.png')
        if n == 'a':
            # drag the bottom-left corner 40 px to the left: the grid of the table stretches, so the balls move; put it back
            q = st['quad'][3]; box = pg.locator('#photoCanvas').bounding_box(); sx = box['x'] + q[0] * st['scale']; sy = box['y'] + q[1] * st['scale']
            pg.mouse.move(sx + 12, sy - 10); pg.mouse.down(); pg.mouse.move(sx - 8, sy - 10, steps=4); pg.wait_for_timeout(80); loupe = pg.is_visible('#photoLoupe'); pg.screenshot(path='/home/claude/tests/241_drag.png'); pg.mouse.move(sx - 28, sy - 10, steps=4); pg.mouse.up(); pg.wait_for_timeout(120)
            st2 = S("()=>__carom.photo"); moved = st2['quad'][3][0] - q[0]; shift = max(abs(x['y'] - y['y']) for x, y in zip(sorted(st['balls'], key=lambda t: t['ix']), sorted(st2['balls'], key=lambda t: t['ix'])))
            res['drag'] = {'corner_moved_px': round(moved, 1), 'loupe_shown': loupe, 'loupe_hidden_after': not pg.is_visible('#photoLoupe'), 'balls_shift_mm': round(shift, 1), 'balls': len(st2['balls'])}
            assert abs(moved + 40 / st['scale']) < 2 and loupe and not pg.is_visible('#photoLoupe') and shift > 5 and len(st2['balls']) == 4
            pg.mouse.move(sx - 28, sy - 10); pg.mouse.down(); pg.mouse.move(sx + 12, sy - 10, steps=4); pg.mouse.up(); pg.wait_for_timeout(120)
            back = S("()=>__carom.photo"); assert abs(back['quad'][3][0] - q[0]) < 1
            # seen from the other end: every ball lands at the opposite point of the table
            pg.click('#photoFlip'); pg.wait_for_timeout(100); fl = S("()=>__carom.photo"); w0 = next(x for x in back['balls'] if x['kind'] == 'white'); w1 = next(x for x in fl['balls'] if x['kind'] == 'white')
            res['flip'] = [round(w0['x']), round(w0['y']), round(w1['x']), round(w1['y'])]; assert abs(w0['x'] + w1['x'] - 2448) < 12 and abs(w0['y'] + w1['y'] - 1224) < 12
            pg.click('#photoFlip'); pg.wait_for_timeout(100)
            # long side / short side: the other reading is offered and can be undone
            pg.click('#photoView'); pg.wait_for_timeout(100); assert S("()=>__carom.photo.view") == 'long'; pg.click('#photoView'); pg.wait_for_timeout(100); assert S("()=>__carom.photo.view") == 'short'
        if n == 'c':
            before = S("()=>__carom.engine.balls.map(b=>[b.x,b.y])"); st = S("()=>__carom.photo"); pg.click('#photoApply'); pg.wait_for_timeout(200)
            after = S("()=>__carom.engine.balls.map(b=>[b.x,b.y])"); want = {k: [x for x in st['balls'] if x['kind'] == k] for k in ('white', 'yellow', 'red')}
            d = lambda a, x: math.hypot(a[0] - x['x'], a[1] - x['y'])
            res['applied'] = {'white': round(d(after[0], want['white'][0]), 1), 'yellow': round(d(after[3], want['yellow'][0]), 1), 'reds': sorted(round(min(d(after[i], x) for x in want['red']), 1) for i in (1, 2)), 'closed': not pg.is_visible('#photoBox'), 'toast': pg.inner_text('#toast'), 'gaps_ok': all(math.hypot(after[i][0] - after[j][0], after[i][1] - after[j][1]) >= 65.5 for i in range(4) for j in range(i + 1, 4)), 'state': S("()=>__carom.state")}
            assert res['applied']['white'] < 1 and res['applied']['yellow'] < 1 and max(res['applied']['reds']) < 1 and res['applied']['closed'] and res['applied']['gaps_ok'] and after != before
            pg.screenshot(path='/home/claude/tests/242_applied.png')
            pg.click('#undo'); pg.wait_for_timeout(150); res['undo'] = S("()=>__carom.engine.balls.map(b=>[b.x,b.y])") == before; assert res['undo']
        else:
            pg.click('#photoCancel'); pg.wait_for_timeout(100); assert not pg.is_visible('#photoBox')
    # not offered during a duel
    S("()=>__carom.startDuel(30,30,0,false,2,false,0)"); pg.wait_for_timeout(200); pg.click('#face'); pg.wait_for_timeout(120); res['duel'] = {'photo_errands_off': S("()=>['erShoot','erAlbum','erBreak'].map(i=>document.querySelector('#'+i).disabled)"), 'note': pg.inner_text('#errandNote')}; assert res['duel']['photo_errands_off'] == [True, True, True] and '연습 모드' in res['duel']['note']
    b.close()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('errors', errors); assert not errors
