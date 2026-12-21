import json, subprocess, sys, time
from playwright.sync_api import sync_playwright
URL='file:///home/claude/dist/index.html'
errors=[]
def new(p, w, h):
    b=p.chromium.launch()
    c=b.new_context(viewport={'width':w,'height':h}, device_scale_factor=3, has_touch=True, is_mobile=True)
    pg=c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type=='error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_timeout(300)
    if pg.evaluate("()=>!document.getElementById('guide').hidden"): (pg.check('#guideNever'), pg.click('#guideClose'))
    return b,pg
def center(pg, sel):
    r=pg.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2,r.width,r.height]}", sel); return r
def table_to_screen(pg, x, y, rotated):
    # inverse of the app's own mapping, computed independently here
    r=pg.evaluate("()=>{const r=document.getElementById('stage').getBoundingClientRect();return [r.left,r.top,r.width,r.height,r.right]}")
    vb=[-150,-150,2748,1524]
    lw,lh=(r[3],r[2]) if rotated else (r[2],r[3])
    s=min(lw/vb[2],lh/vb[3]); lx=(x-vb[0])*s+(lw-vb[2]*s)/2; ly=(y-vb[1])*s+(lh-vb[3]*s)/2
    return (r[4]-ly, r[1]+lx) if rotated else (r[0]+lx, r[1]+ly)
def drag(pg, pts, steps=12):
    pg.mouse.move(*pts[0]); pg.mouse.down()
    for a,b in zip(pts,pts[1:]):
        for i in range(1,steps+1): pg.mouse.move(a[0]+(b[0]-a[0])*i/steps, a[1]+(b[1]-a[1])*i/steps)
    pg.mouse.up()
S=lambda pg,expr: pg.evaluate(expr)
res={}
with sync_playwright() as p:
    # ---------- landscape ----------
    b,pg=new(p,844,390)
    pg.screenshot(path='/home/claude/tests/01_landscape.png')
    res['ball_px']=S(pg,"()=>65.5*__carom.scale"); res['aspect_scale']=S(pg,"()=>{const s=document.querySelector('#board');const b=document.querySelectorAll('#balls circle')[1].getBoundingClientRect();const c=s.querySelector('#scene rect[fill=\"url(#felt)\"]').getBoundingClientRect();return [b.width,b.height,c.width,c.height,c.width/b.width,2448/65.5]}")
    # 1) unarmed drag = cue rotates 1:1 by the swept angle, no shot
    a0=S(pg,"()=>__carom.angle")
    cb=(612,612)
    p1=table_to_screen(pg,cb[0]+600,cb[1],False); p2=table_to_screen(pg,cb[0],cb[1]-600,False)   # sweep +90deg around the cue ball
    mid=table_to_screen(pg,cb[0]+424.26,cb[1]-424.26,False)
    drag(pg,[p1,mid,p2],steps=30); pg.wait_for_timeout(100)
    res['unarmed']={'before':a0,'after':S(pg,"()=>__carom.angle"),'state':S(pg,"()=>__carom.state")}
    # set a known aim through the keypad UI: 20.00
    pg.click('#angleBtn'); 
    for k in ['2','0','확인']: pg.click(f"#keys button:text-is('{k}')")
    res['keypad_angle']=S(pg,"()=>__carom.angle")
    # 2) tap shot -> armed, then fine drag (gain 0.2) -> release fires
    pg.click('#shoot'); pg.wait_for_timeout(80); res['armed_after_tap']=S(pg,"()=>__carom.armed")
    pg.screenshot(path='/home/claude/tests/02_armed.png')
    # sweep +10deg around the cue ball at radius 800mm -> expect +2.00deg
    import math
    arc=[table_to_screen(pg,cb[0]+800*math.cos(math.radians(t)),cb[1]-800*math.sin(math.radians(t)),False) for t in [-30,-27.5,-25,-22.5,-20]]
    pg.mouse.move(*arc[0]); pg.mouse.down()
    for a,bb in zip(arc,arc[1:]):
        for i in range(1,16): pg.mouse.move(a[0]+(bb[0]-a[0])*i/15, a[1]+(bb[1]-a[1])*i/15)
    pg.wait_for_timeout(120); pg.screenshot(path='/home/claude/tests/03_fine_drag.png')
    res['fine']={'angle_during':S(pg,"()=>__carom.angle"),'state_during':S(pg,"()=>__carom.state")}
    pred=S(pg,"()=>__carom.prediction"); res['prediction']=pred
    pg.mouse.up(); pg.wait_for_timeout(100)
    res['fine']['state_after_release']=S(pg,"()=>__carom.state")
    shot=S(pg,"()=>__carom.lastShot")
    pg.wait_for_timeout(1500); pg.screenshot(path='/home/claude/tests/04_running.png')
    pg.wait_for_function("()=>__carom.state==='finished'", timeout=60000)
    pg.screenshot(path='/home/claude/tests/05_finished.png')
    actual=S(pg,"()=>({final:__carom.engine.balls.map(b=>[b.x,b.y]),time:__carom.engine.time,ballHits:__carom.engine.ballHits,cushionHits:__carom.engine.cushionHits,trail:__carom.engine.trails[__carom.lastShot.cue],events:__carom.engine.events.slice(0,6)})")
    ref=json.loads(subprocess.check_output(['node','/home/claude/tests/ref.cjs','/home/claude/build/engine.js',json.dumps([{'cue':shot['cue'],'angle':shot['angle'],'power':shot['power'],'positions':shot['positions'],'config':shot['config']}])]))[0]
    res['shot']=shot['angle'],shot['power']
    res['vs_web']={'max_final_diff_mm':max(abs(a-b) for x,y in zip(actual['final'],ref['final']) for a,b in zip(x,y)),'time':(actual['time'],ref['time']),'hits':(actual['ballHits'],ref['ballHits'],actual['cushionHits'],ref['cushionHits'])}
    # prediction vs the cue ball's real path: first vertices of the recorded trail
    tr=actual['trail']; res['pred_vs_actual']=[(round(pp['x'],4),round(pp['y'],4),pp['kind'],round(tr[i]['x'],4),round(tr[i]['y'],4)) for i,pp in enumerate(pred)]
    res['events']=actual['events']
    # menu
    pg.click('#menu'); pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/06_menu_result.png')
    pg.click("#tabs button[data-tab=phys]"); pg.screenshot(path='/home/claude/tests/07_menu_phys.png')
    pg.click("#tabs button[data-tab=info]"); pg.screenshot(path='/home/claude/tests/08_menu_info.png')
    pg.click("#tabs button[data-tab=view]"); pg.screenshot(path='/home/claude/tests/09_menu_view.png'); pg.click('#sheetClose')
    # restore, cancel flow
    pg.click('#restore'); pg.click('#shoot'); pg.wait_for_timeout(50)
    c=center(pg,'#cancelArm'); s0=table_to_screen(pg,1500,900,False)
    drag(pg,[s0,(s0[0]+40,s0[1]-30),(c[0],c[1])],steps=10); pg.wait_for_timeout(80)
    res['cancel']={'state':S(pg,"()=>__carom.state"),'armed':S(pg,"()=>__carom.armed")}
    # hold-drag straight from the shot button, release -> fire
    sb=center(pg,'#shoot'); pg.mouse.move(sb[0],sb[1]); pg.mouse.down()
    for i in range(1,25): pg.mouse.move(sb[0]-i*2, sb[1]-i*4)
    pg.wait_for_timeout(60); st=S(pg,"()=>[__carom.state,__carom.armed]"); pg.mouse.up(); pg.wait_for_timeout(80)
    res['button_drag']={'during':st,'after':S(pg,"()=>__carom.state")}
    pg.click('#shoot'); pg.wait_for_timeout(60); res['pause']=S(pg,"()=>__carom.state"); pg.click('#restore')
    # place mode: drag red 1 to (2000,300); keypad coords
    pg.click('#placeMode'); a=table_to_screen(pg,1836,612,False); bpt=table_to_screen(pg,2000,300,False)
    pg.mouse.move(*a); pg.mouse.down(); 
    for i in range(1,21): pg.mouse.move(a[0]+(bpt[0]-a[0])*i/20, a[1]+(bpt[1]-a[1])*i/20)
    pg.wait_for_timeout(100); pg.screenshot(path='/home/claude/tests/10_place_drag.png'); pg.mouse.up()
    res['place_drag']=S(pg,"()=>__carom.engine.balls[1]")
    pg.click('#coordBtn'); pg.wait_for_timeout(50); pg.screenshot(path='/home/claude/tests/11_keypad.png')
    for k in ['1','0','0','0']: pg.click(f"#keys button:text-is('{k}')")
    pg.click('#padFields button:nth-child(2)')
    for k in ['5','0','0','.','5','확인']: pg.click(f"#keys button:text-is('{k}')")
    res['place_keypad']=S(pg,"()=>__carom.engine.balls[1]")
    pg.click("#placeBar button[data-dx='1']"); res['nudge']=S(pg,"()=>__carom.engine.balls[1].x")
    pg.click('#undo'); res['undo']=S(pg,"()=>__carom.engine.balls[1].x")
    pg.click('#shotMode'); pg.wait_for_timeout(600)
    # persistence
    pg.reload(); pg.wait_for_timeout(300); res['persist']=S(pg,"()=>[__carom.engine.balls[1].x,__carom.engine.balls[1].y,__carom.angle]")
    # real touch events through CDP: tap shot, drag on table, lift
    cdp=pg.context.new_cdp_session(pg)
    def touch(t,x,y): cdp.send('Input.dispatchTouchEvent',{'type':t,'touchPoints':[] if t=='touchEnd' else [{'x':x,'y':y,'id':1}]})
    sb=center(pg,'#shoot'); touch('touchStart',sb[0],sb[1]); touch('touchEnd',0,0); pg.wait_for_timeout(80)
    res['touch_armed']=S(pg,"()=>__carom.armed")
    s0=table_to_screen(pg,1400,1000,False); touch('touchStart',*s0)
    for i in range(1,20): touch('touchMove',s0[0]+i*3,s0[1]-i*2)
    pg.wait_for_timeout(60); touch('touchEnd',0,0); pg.wait_for_timeout(80)
    res['touch_fire']=S(pg,"()=>__carom.state")
    b.close()
    # ---------- portrait viewport (rotation lock on): app is rotated 90deg ----------
    b,pg=new(p,390,844)
    pg.evaluate("()=>{localStorage.removeItem('jun-carom-mobile-v1')}"); pg.reload(); pg.wait_for_timeout(300)
    pg.screenshot(path='/home/claude/tests/12_portrait_rotated.png')
    a0=S(pg,"()=>__carom.angle")
    p1=table_to_screen(pg,612+600,612,True); mid=table_to_screen(pg,612+424.26,612-424.26,True); p2=table_to_screen(pg,612,612-600,True)
    drag(pg,[p1,mid,p2],steps=30); pg.wait_for_timeout(80)
    res['rot_unarmed']=(a0,S(pg,"()=>__carom.angle"))
    pg.click('#placeMode'); a=table_to_screen(pg,1836,612,True); bpt=table_to_screen(pg,2000,300,True)
    drag(pg,[a,bpt],steps=20); res['rot_place']=S(pg,"()=>__carom.engine.balls[1]")
    pg.click('#shotMode')
    t=pg.evaluate("()=>{const r=document.getElementById('powerTrack').getBoundingClientRect();return [r.left,r.top,r.width,r.height]}")
    # in the rotated app the track's 'up' is the physical left
    pg.mouse.move(t[0]+t[2]*0.5,t[1]+t[3]/2); pg.mouse.down(); pg.mouse.move(t[0]+6+ (t[2]-12)*0.25,t[1]+t[3]/2); pg.mouse.up()
    res['rot_power']=pg.inner_text('#powerValue')
    pg.click('#menu'); pg.wait_for_timeout(80); pg.screenshot(path='/home/claude/tests/13_portrait_menu.png'); pg.click('#sheetClose')
    b.close()
    # small phone
    b,pg=new(p,667,375); pg.wait_for_timeout(200); pg.screenshot(path='/home/claude/tests/14_small_667.png'); res['small_ball_px']=S(pg,"()=>65.5*__carom.scale"); b.close()
res['errors']=errors
print(json.dumps(res,ensure_ascii=False,indent=1,default=str))
