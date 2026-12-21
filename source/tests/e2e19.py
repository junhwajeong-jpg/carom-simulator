# 3.6: aim pad on the left rail (tap 0.1°, hold speeds up), cue pick / answers / duel scoreboard on the top bar,
#      home-screen iPhone: the page box reaches the real screen bottom
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site19'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8895), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
IN = "(a)=>{const q=s=>document.querySelector(s),r=q(a[0]),n=q(a[1]);return !!r&&!!n&&r.contains(n)&&!n.hidden&&n.getBoundingClientRect().width>0}"
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(vp, screen=None, standalone=False):
        kw = dict(viewport=vp, device_scale_factor=2, has_touch=True, is_mobile=True)
        if screen: kw['screen'] = screen
        c = b.new_context(**kw)
        if standalone: c.add_init_script("Object.defineProperty(navigator,'standalone',{get:()=>true})")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8895/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose')); return pg
    pg = page({'width': 844, 'height': 390}); S = pg.evaluate
    res['where'] = {'aim_in_left_rail': [S(IN, ['.rail.left', '#aimL']), S(IN, ['.rail.left', '#angleBtn']), S(IN, ['.rail.left', '#aimR'])], 'picks_in_top': S(IN, ['.strip', '#picks .pick']), 'answers_in_top': [S(IN, ['.strip', '#answerBtn']), S(IN, ['.strip', '#answerBtn3'])], 'old_buttons_gone': S("()=>document.querySelectorAll('[data-da=\"1\"],[data-da=\"-1\"]').length") == 0}
    res['sizes'] = S("()=>{const r=id=>{const q=document.getElementById(id).getBoundingClientRect();return [Math.round(q.width),Math.round(q.height)]};const m=document.getElementById('menu').getBoundingClientRect(),st=document.querySelector('.strip');return {aimL:r('aimL'),aimR:r('aimR'),angle:r('angleBtn'),rail_fits:m.bottom<=innerHeight,strip_fits:st.scrollWidth<=st.clientWidth}}")
    a0 = S("()=>__carom.angle"); pg.click('#aimL'); a1 = S("()=>__carom.angle"); pg.click('#aimR'); pg.click('#aimR'); a2 = S("()=>__carom.angle")
    assert round(a1 - a0, 2) == 0.1 and round(a2 - a0, 2) == -0.1, (a0, a1, a2)
    box = pg.locator('#aimL').bounding_box(); pg.mouse.move(box['x'] + 20, box['y'] + 20); pg.mouse.down(); pg.wait_for_timeout(1300); h1 = S("()=>__carom.angle"); pg.wait_for_timeout(1000); h2 = S("()=>__carom.angle"); pg.wait_for_timeout(1000); h3 = S("()=>__carom.angle"); pg.mouse.up(); pg.wait_for_timeout(250); h4 = S("()=>__carom.angle")
    res['tap_and_hold'] = {'tap': [round(a1 - a0, 2), round(a2 - a1, 2)], 'hold_deg_per_s': [round((h1 - a2) / 1.3, 1), round(h2 - h1, 1), round(h3 - h2, 1)], 'stops_on_release': h4 == h3}
    assert (h2 - h1) > (h1 - a2) and (h3 - h2) > (h2 - h1) and h4 == h3
    pg.click('#angleBtn'); pg.wait_for_timeout(150); res['angle_pad_opens'] = S("()=>!document.getElementById('pad').hidden"); S("()=>{document.getElementById('pad').hidden=true}")
    pg.click('#placeMode'); pg.wait_for_timeout(120); res['place_mode'] = [S("()=>document.getElementById('aimPad').hidden"), S(IN, ['.strip', '#picks .pick']), S("()=>!document.getElementById('placeBar').hidden")]; pg.click('#shotMode')
    # wide view folds the left rail: small turn buttons appear on the top bar
    pg.click('#wideBtn'); pg.wait_for_timeout(250); w0 = S("()=>__carom.angle"); pg.click('#aimLw'); res['wide'] = [S(IN, ['.strip', '#aimLw']), round(S("()=>__carom.angle") - w0, 2), S("()=>{const st=document.querySelector('.strip');return st.scrollWidth<=st.clientWidth}")]; pg.click('#wideBtn'); pg.wait_for_timeout(200)
    # duel: scoreboard chips on the top bar with the clock on the shooter's chip; nothing but the angle in the angle box
    S("()=>__carom.startDuel(150,200,0,true,2,false,40)"); pg.wait_for_timeout(700)
    res['duel'] = {'chips_in_top': S(IN, ['.strip', '#duelCards .dcard']), 'chips': pg.inner_text('#duelCards').split('\n'), 'angle_box': pg.inner_text('#angleBtn'), 'picks_hidden': not pg.is_visible('#picks'), 'answers_hidden': not pg.is_visible('#answerBtn'), 'quit_in_rail': S(IN, ['.rail.left', '#duelQuit']), 'strip_fits': S("()=>{const st=document.querySelector('.strip');return st.scrollWidth<=st.clientWidth}"), 'table_not_covered': S("()=>{const c=document.getElementById('duelCards').getBoundingClientRect(),t=document.getElementById('stage').getBoundingClientRect();return c.bottom<=t.top+1}")}
    S("()=>__carom.rush(4300)"); pg.wait_for_timeout(700); res['duel_hot'] = S("()=>{const e=document.querySelector('#duelCards .dcard.on em');return e&&[e.textContent,e.className]}")
    # long names squeeze with an ellipsis instead of pushing the bar wider
    S("()=>{document.querySelectorAll('#duelCards .dcard span').forEach((n,i)=>{n.lastChild.textContent=i?'김대리김대리김대리김':'준부장준부장준부장준'})}"); res['long_names_fit'] = S("()=>{const st=document.querySelector('.strip');return [st.scrollWidth<=st.clientWidth,[...document.querySelectorAll('#duelCards .dcard span')].map(n=>n.scrollWidth>n.clientWidth)]}")
    pg.screenshot(path='/home/claude/tests/k0_duel_names.png'); S("()=>__carom.exitDuel()")
    # home-screen iPhone 16: reported height is short by the status bar; html/body must be stretched to the screen
    pg2 = page({'width': 393, 'height': 793}, {'width': 393, 'height': 852}, True)
    res['standalone'] = pg2.evaluate("()=>({body:Math.round(document.body.getBoundingClientRect().height),html:Math.round(document.documentElement.getBoundingClientRect().height),app:document.getElementById('app').style.width,inner:innerHeight,rail_fits:document.getElementById('menu').getBoundingClientRect().left>=0})")
    pg2.evaluate("()=>window.dispatchEvent(new Event('resize'))"); pg2.wait_for_timeout(300); res['standalone_after_resize'] = pg2.evaluate("()=>Math.round(document.body.getBoundingClientRect().height)")
    pg2.screenshot(path='/home/claude/tests/k1_portrait.png')
    pg3 = page({'width': 393, 'height': 660}, {'width': 393, 'height': 852}, False); res['safari_tab_untouched'] = pg3.evaluate("()=>[Math.round(document.body.getBoundingClientRect().height),document.body.style.height]")
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
