# 4.0: recorded lines — every clip decodes, a recorded situation plays its clip, an unrecorded one shows words only
# (no machine voice mixed in), the duel start and the winner use their clips, mute silences them
import json, shutil, threading, http.server, functools, pathlib
from playwright.sync_api import sync_playwright
SITE = pathlib.Path('/home/claude/tests/site23'); shutil.rmtree(SITE, ignore_errors=True); shutil.copytree('/home/claude/dist', SITE)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8761), functools.partial(Quiet, directory=str(SITE))); threading.Thread(target=srv.serve_forever, daemon=True).start()
errors = []; res = {}
with sync_playwright() as p:
    b = p.chromium.launch(); c = b.new_context(viewport={'width': 844, 'height': 390}, device_scale_factor=2, has_touch=True, is_mobile=True)
    c.add_init_script("window.__tts=0;try{const o=speechSynthesis.speak.bind(speechSynthesis);speechSynthesis.speak=u=>{if(u.volume>0)window.__tts++;return o(u)}}catch(e){}")
    pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' and '404' not in m.text else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    S = lambda expr, arg=None: pg.evaluate(expr, arg)
    pg.goto('http://localhost:8761/index.html'); pg.wait_for_timeout(400); pg.click('#guideClose'); pg.wait_for_timeout(1500)
    v = S("()=>__carom.voiceClips"); res['clips'] = v; want = json.load(open('/home/claude/src/voice/lines.json', encoding='utf-8'))
    assert v['n'] == len(want) and len(v['decoded']) == len(want) and not v['bad'], v
    assert all(0.4 < d < 3 for _, d in v['decoded'])
    snd = "()=>{const s=__carom.sound;return {clips:s.clips,silent:s.silent,spoken:s.spoken.slice(),tts:window.__tts}}"
    # a recorded situation: only recorded words are chosen, and the clip is what plays
    a0 = S(snd); words = [S("()=>__carom.line('score')") for _ in range(12)]; rec = {e['t'] for e in want if e['key'] == 'score'}
    S("(w)=>__carom.sayNow(w)", words[0]); pg.wait_for_timeout(200); a1 = S(snd)
    res['recorded'] = {'only_recorded_words': set(words) <= rec, 'kinds': len(set(words)), 'no_repeat': all(x != y for x, y in zip(words, words[1:])), 'clip': a1['clips'] - a0['clips'], 'id': a1['spoken'][-1], 'tts': a1['tts'] - a0['tts'], 'bubble': pg.inner_text('#say')}
    assert set(words) <= rec and len(set(words)) == len(rec) and res['recorded']['no_repeat'] and a1['clips'] - a0['clips'] == 1 and a1['spoken'][-1].startswith('score_') and a1['tts'] == a0['tts']
    # 4.1: nothing the helper can say is without a recording — every written line has its clip
    L = S("()=>__carom.voiceTest.lines()"); texts = {e['t'] for e in want}
    res['coverage'] = {'situations': len(L), 'lines': sum(len(v) for v in L.values()), 'unrecorded': [t for v in L.values() for t in v if t not in texts]}
    assert len(L) == 17 and res['coverage']['lines'] == 20 and not res['coverage']['unrecorded'], res['coverage']
    a2 = S(snd)
    # the sound engine was put to sleep (as a phone does after a call or an app switch): the next line wakes it and still plays
    S("()=>__carom.voiceTest.suspend()"); pg.wait_for_timeout(200); asleep = S("()=>__carom.sound.ctx")
    S("(w)=>__carom.sayNow(w)", words[1]); pg.wait_for_timeout(900); a2b = S(snd)
    res['asleep'] = {'before': asleep, 'after': S("()=>__carom.sound.ctx"), 'clip': a2b['clips'] - a2['clips'], 'viaEl': S("()=>__carom.sound.viaEl"), 'tts': a2b['tts'] - a2['tts']}
    assert asleep == 'suspended' and res['asleep']['after'] == 'running' and a2b['clips'] - a2['clips'] == 1
    # a clip that cannot be decoded is played through the browser's own player instead of being skipped
    e0 = S("()=>__carom.sound.viaEl"); S("()=>__carom.voiceTest.breakClip('foul_1')"); S("(w)=>__carom.sayNow(w)", '어머, 감점이야!'); pg.wait_for_timeout(300)
    res['undecodable'] = {'viaEl': S("()=>__carom.sound.viaEl") - e0, 'bubble': pg.inner_text('#say')}
    assert res['undecodable']['viaEl'] == 1
    # duel start greets with the recorded start line; the winner gets the recorded win line
    S("()=>__carom.startDuel(1,1,0,true,2,false,0)"); pg.wait_for_timeout(300); a3 = S(snd); res['start'] = [a3['spoken'][-1], pg.inner_text('#say')]
    assert a3['spoken'][-1].startswith('start_')
    S(r'''()=>{const c=__carom,pos=c.engine.balls.map(b=>({x:b.x,y:b.y,off:b.off})),me=c.cueNow;for(const p of [45,70,30,90,100,60,20])for(let a=0;a<360;a+=1.5){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,150+(CaromSpinPhysics.MAX_SPEED-150)*p/100,{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);const hit=[];let foul=false;for(const ev of e.events){if(ev.type!=='ball'||(ev.i!==me&&ev.j!==me))continue;const o=ev.i===me?ev.j:ev.i;if(o===3-me)foul=true;if(!hit.includes(o))hit.push(o)}if(!foul&&hit.length===2){c.setAim(a,p);c.shoot();c.finishNow();return true}}return false}''')
    pg.wait_for_timeout(600); a4 = S(snd); res['after_score'] = [a4['spoken'][-1], a4['clips'] - a3['clips'], a4['tts'] - a3['tts']]
    assert a4['clips'] > a3['clips'] and a4['tts'] == a3['tts']
    # 4.0 situations, each with its recorded line: second and third score in a row, reaching the closing stage, a cushion made,
    # three failures in a row by the same player, three-ball scores, and object balls kissing
    last = lambda: S(snd)['spoken'][-1]
    def out(code, c=0): S("([a,b])=>__carom.duelOutcome(a,b)", [code, c]); pg.wait_for_timeout(120); return last()
    S("()=>__carom.startDuel(30,30,0,false,2,false,0)"); pg.wait_for_timeout(200)
    seq = [out('score'), out('score'), out('score'), out('win', 3)]; res['four_ball'] = seq
    assert seq[0].startswith('score_') and seq[1] == 'stop_1' and seq[2] == 'fin_1' and seq[3] in ('cush_1', 'last_1'), seq
    S("()=>__carom.startDuel(80,80,0,false,2,false,0)"); pg.wait_for_timeout(200)
    seq = [out('score'), out('score'), out('score'), out('score')]; res['run'] = seq; assert seq[2] == 'run_1' and seq[3] == 'run_1', seq
    S("()=>__carom.startDuel(80,80,0,false,2,false,0)"); pg.wait_for_timeout(200)
    seq = [out('one'), out('one'), out('miss'), out('one'), out('one'), out('one'), out('one')]; res['slump'] = seq   # players alternate: the fifth and sixth are each player's third failure
    assert seq[4] == 'slump_1' and seq[5] == 'slump_1' and seq[6].startswith('fail_') and seq[0].startswith('fail_') and seq[2] == 'miss_1', seq
    S("()=>__carom.startDuel(3,3,0,true,2,true,0)"); pg.wait_for_timeout(200)
    seq = [out('score', 3), out('score', 3)]; res['three_ball'] = seq; assert seq == ['cush_1', 'last_1'], seq
    S("()=>__carom.startDuel(80,80,0,false,2,false,0)"); pg.wait_for_timeout(200)
    kiss = S(r"""()=>{const c=__carom,me=c.cueNow,opp=3-me,pos=c.engine.balls.map(b=>({x:b.x,y:b.y,off:b.off}));for(const p of [70,90,45,100,60,30])for(let a=0;a<360;a+=1){const e=new CaromSpinPhysics(pos,{...c.cfg});e.record=()=>{};e.launch(me,a,150+(CaromSpinPhysics.MAX_SPEED-150)*p/100,{a:0,b:0});let n=0;while(e.moving()&&n++<40000)e.step(1/240);const hit=[];let foul=false,k=false;for(const ev of e.events){if(ev.type!=='ball')continue;if(ev.i!==me&&ev.j!==me){k=true;continue}const o=ev.i===me?ev.j:ev.i;if(o===opp)foul=true;else if(!hit.includes(o))hit.push(o)}if(!foul&&hit.length===1&&k){c.setAim(a,p);c.shoot();c.finishNow();return [a,p]}}return null}""")
    pg.wait_for_timeout(500); res['kiss'] = [kiss, last(), S("()=>__carom.lastTurn&&__carom.lastTurn.kiss")]
    assert kiss and last() == 'kiss_1', res['kiss']
    # mute: nothing plays
    pg.click('#soundBtn'); pg.wait_for_timeout(150); m0 = S(snd); S("(w)=>__carom.sayNow(w)", words[0]); pg.wait_for_timeout(150); m1 = S(snd); res['muted'] = m1['clips'] - m0['clips']
    assert m1['clips'] == m0['clips']
    pg.screenshot(path='/home/claude/tests/230_voice.png'); b.close()
print(json.dumps(res, ensure_ascii=False, indent=1)); print('errors', errors); assert not errors
