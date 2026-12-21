# 3.8: sounds — cue, ball and cushion while a shot is shown, result jingles, spoken lines, mute button
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site22'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8923), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
SND = "()=>{const s=__carom.sound;return {on:s.on,ctx:s.ctx,cue:s.cue,ball:s.ball,wall:s.wall,good:s.good,bad:s.bad,start:s.start,win:s.win,tick:s.tick,spoken:s.spoken.slice()}}"
with sync_playwright() as p:
    b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
    c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = pg.evaluate
    pg.goto('http://localhost:8923/index.html'); pg.wait_for_timeout(500); (pg.check('#guideNever'), pg.click('#guideClose'))
    s0 = S(SND); res['start_state'] = [s0['on'], pg.inner_text('#soundBtn'), pg.is_visible('#soundBtn'), S("()=>{const st=document.querySelector('.strip');return st.scrollWidth<=st.clientWidth}")]
    # a shot shown in real time: one cue sound, then clacks and thumps as they happen
    S("()=>{__carom.setAim(20,70);__carom.shoot()}"); pg.wait_for_timeout(300); mid = S(SND)
    for _ in range(200):
        if S("()=>__carom.state") != 'running': break
        pg.wait_for_timeout(100)
    pg.wait_for_timeout(200); s1 = S(SND); ev = S("()=>{const e=__carom.engine.events;return [e.filter(x=>x.type==='ball').length,e.filter(x=>x.type==='wall').length]}")
    res['live_shot'] = {'ctx': s1['ctx'], 'cue_at_strike': mid['cue'] - s0['cue'], 'ball': s1['ball'] - s0['ball'], 'wall': s1['wall'] - s0['wall'], 'engine_events': ev, 'result_jingle': (s1['good'] - s0['good']) + (s1['bad'] - s0['bad']), 'spoken': s1['spoken'][-1:]}
    assert mid['cue'] - s0['cue'] == 1 and 0 < s1['ball'] - s0['ball'] <= ev[0] and 0 < s1['wall'] - s0['wall'] <= ev[1] and res['live_shot']['result_jingle'] == 1 and s1['spoken']
    # replay makes the same sounds again; skipping to the end makes only the strike
    pg.click('#replay'); pg.wait_for_timeout(250); S("()=>__carom.finishNow()"); pg.wait_for_timeout(150); s2 = S(SND); res['replay_then_skip'] = [s2['cue'] - s1['cue'], s2['good'] + s2['bad'] - s1['good'] - s1['bad']]
    # mute: nothing more is counted or spoken, and the choice survives a reload
    pg.click('#soundBtn'); pg.wait_for_timeout(100); m0 = S(SND); S("()=>{__carom.setAim(40,60);__carom.shoot()}"); pg.wait_for_timeout(1500); S("()=>__carom.finishNow()"); pg.wait_for_timeout(150); m1 = S(SND)
    res['muted'] = [pg.inner_text('#soundBtn'), m0['on'], [m1[k] - m0[k] for k in ['cue', 'ball', 'wall', 'good', 'bad']], len(m1['spoken']) == len(m0['spoken'])]
    assert m0['on'] is False and all(m1[k] == m0[k] for k in ['cue', 'ball', 'wall', 'good', 'bad'])
    pg.reload(); pg.wait_for_timeout(600); res['mute_kept_after_reload'] = [S("()=>__carom.sound.on"), pg.inner_text('#soundBtn')]
    pg.click('#soundBtn'); pg.wait_for_timeout(150); res['unmuted'] = [S("()=>__carom.sound.on"), pg.inner_text('#soundBtn')]
    # duel: start jingle and greeting, foul / time lines, countdown ticks, winner fanfare with the name
    a0 = S(SND); S("()=>__carom.startDuel(1,1,0,true,2,true,10)"); pg.wait_for_timeout(300); a1 = S(SND); res['duel_start'] = [a1['start'] - a0['start'], a1['spoken'][-1:]]
    S("()=>__carom.rush(3300)"); pg.wait_for_timeout(3900); a2 = S(SND); res['countdown'] = {'ticks': a2['tick'] - a1['tick'], 'spoken': a2['spoken'][len(a1['spoken']):]}
    assert a2['tick'] - a1['tick'] >= 3
    S(r'''()=>{const c=__carom,pos=c.engine.balls.map(b=>({x:b.x,y:b.y,off:b.off})),me=c.cueNow;for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,CaromSpinPhysics.speedOf(p),{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);let cush=0;const hit=[];for(const ev of e.events){if(ev.type==='wall'){if(ev.i===me&&hit.length<2)cush++;continue}if(ev.i!==me&&ev.j!==me)continue;const o=ev.i===me?ev.j:ev.i;if(!hit.includes(o))hit.push(o)}if(hit.length===2&&cush>=3){c.setAim(a,p);c.shoot();c.finishNow();return}}}''')
    pg.wait_for_timeout(500); a3 = S(SND); res['win'] = [S("()=>__carom.duel.over"), a3['win'] - a2['win'], a3['spoken'][-1:]]
    assert S("()=>__carom.duel.over") and a3['win'] - a2['win'] == 1 and ('승리' in a3['spoken'][-1] or a3['spoken'][-1].startswith('win_'))
    # every sound renders without clipping
    res['levels'] = {n: S("(n)=>__carom.sfxProbe(n,1)", n) for n in ['cue', 'ball', 'wall', 'good', 'bad', 'start', 'win', 'tick']}
    assert all(0.05 < v['peak'] < 1 for v in res['levels'].values())
    b.close()
for k, v in res.items(): print(k, json.dumps(v, ensure_ascii=False))
print('errors', errors)
