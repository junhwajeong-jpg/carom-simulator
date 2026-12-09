import json, asyncio, threading, http.server, functools, subprocess, sys, time, websockets
from playwright.sync_api import sync_playwright
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 8777), functools.partial(Quiet, directory='/home/claude/dist')); threading.Thread(target=srv.serve_forever, daemon=True).start()
bk = subprocess.Popen([sys.executable, '/home/claude/tests/broker.py', '8778']); time.sleep(.8)
def s2(t): b = t.encode(); return bytes([len(b) >> 8, len(b) & 255]) + b
def vi(n):
    o = bytearray()
    while True:
        d = n % 128; n //= 128; o.append(d | 128 if n else d)
        if not n: return bytes(o)
async def publish(topic, msgs):
    async with websockets.connect('ws://127.0.0.1:8778/mqtt', subprotocols=['mqtt']) as ws:
        body = s2('MQTT') + bytes([4, 2, 0, 60]) + s2('evil'); await ws.send(bytes([0x10]) + vi(len(body)) + body); await ws.recv()
        for m in msgs:
            body = s2(topic) + (m if isinstance(m, bytes) else json.dumps(m).encode()); await ws.send(bytes([0x30]) + vi(len(body)) + body)
        await asyncio.sleep(.4)
def pub(topic, msgs):
    t = threading.Thread(target=lambda: asyncio.run(publish(topic, msgs))); t.start(); t.join()
errors = []; res = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    def page():
        c = b.new_context(viewport={'width': 844, 'height': 390}, has_touch=True, is_mobile=True); c.add_init_script("window.__caromRelays=['ws://127.0.0.1:8778/mqtt']")
        pg = c.new_page(); pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None); pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.goto('http://localhost:8777/index.html'); pg.wait_for_timeout(400); pg.click('#guideClose'); return pg
    A = page(); B = page()
    A.evaluate("()=>__carom.netHost(30)"); A.wait_for_timeout(600); code = A.evaluate("()=>__carom.net.code")
    B.evaluate(f"()=>__carom.netJoin('{code}',50)"); B.wait_for_timeout(900)
    A.evaluate("()=>__carom.rps(1)"); B.evaluate("()=>__carom.rps(0)"); B.wait_for_function("()=>!!__carom.duel", timeout=8000); B.wait_for_timeout(300)
    snap = "()=>JSON.stringify([__carom.duel,__carom.net.seq,__carom.net.g,__carom.engine.balls.map(b=>[b.x,b.y]),__carom.angle,__carom.power,__carom.state,document.getElementById('goal').innerHTML.includes('<img')])"
    before = B.evaluate(snap); host = A.evaluate("()=>__carom.net.peer"); hid = B.evaluate("()=>__carom.net.peer"); g = B.evaluate("()=>__carom.net.g")
    good = [[612, 612], [1836, 612], [1224, 360], [1224, 864]]
    evil = [b'not json', b'\xff\xfe\x00', {'t': 'state'}, {'t': 'state', 'i': 'zzzzzzzz', 'g': g, 'seq': 5, 'd': {}, 'pos': good},
        {'t': 'state', 'i': hid, 'g': g, 'seq': 9, 'd': {'p': [{'handi': 30, 'score': '<img src=x onerror=alert(1)>', 'innings': 0, 'run': 0, 'best': 0, 'fouls': 0}] * 2, 'turn': 0}, 'pos': good},
        {'t': 'state', 'i': hid, 'g': g, 'seq': 9, 'd': {'p': [{'handi': 30, 'score': 1, 'innings': 0, 'run': 0, 'best': 0, 'fouls': 0}] * 2, 'turn': 0}, 'pos': [[612, 612], [613, 612], [1224, 360], [1224, 864]]},
        {'t': 'state', 'i': hid, 'g': g, 'seq': 9, 'd': {'p': [{'handi': 31, 'score': 1, 'innings': 0, 'run': 0, 'best': 0, 'fouls': 0}] * 2, 'turn': 0}, 'pos': good},
        {'t': 'state', 'i': hid, 'g': g, 'seq': 9, 'd': {'p': [{'handi': 30, 'score': 1, 'innings': 0, 'run': 0, 'best': 0, 'fouls': 0}] * 2, 'turn': 0}, 'pos': [[1e9, 0], [1836, 612], [1224, 360], [1224, 864]]},
        {'t': 'result', 'i': hid, 'g': g, 'seq': 0, 'code': '<b>win</b>', 'c': 3, 'pos': good, 'chk': 'x'}, {'t': 'result', 'i': hid, 'g': g, 'seq': 0, 'code': 'win', 'c': 3, 'pos': 'nope', 'chk': 'x'},
        {'t': 'aim', 'i': hid, 'g': g, 'seq': 0, 'a': 'x', 'p': 50, 'ta': 0, 'tb': 0}, {'t': 'aim', 'i': hid, 'g': g, 'seq': 0, 'a': 10, 'p': 50, 'ta': 9, 'tb': 9},
        {'t': 'shot', 'i': hid, 'g': g, 'seq': 0, 'pos': [[0, 0]] * 4, 'a': 10, 'p': 50, 'ta': 0, 'tb': 0}, {'t': 'shot', 'i': hid, 'g': g + 1, 'seq': 0, 'pos': good, 'a': 10, 'p': 50, 'ta': 0, 'tb': 0},
        {'t': 'join', 'i': hid, 'h': 30}, {'t': 'x' * 5000, 'i': hid}, {'t': 'state', 'i': hid, 'g': 'a', 'seq': 99, 'd': None, 'pos': None}]
    evil = [dict(m, v=5) if isinstance(m, dict) else m for m in evil] + [{'t': 'state', 'i': hid, 'g': g, 'seq': 9, 'd': {'p': [{'handi': 30, 'score': 1, 'innings': 0, 'run': 0, 'best': 0, 'fouls': 0}] * 2, 'turn': 0}, 'pos': good}, {'t': 'rs', 'i': hid, 'v': 5, 'r': 100, 'h': [30, 50], 't3': [10, 10], 'lim': 20, 'nm': ['<img src=x>', 'x'], 'miss': True}, {'t': 'rs', 'i': hid, 'v': 5, 'r': 100000, 'h': [30, 50], 't3': [999, 'x'], 'lim': -5, 'nm': ['a', 'b']}, {'t': 'result', 'i': hid, 'v': 5, 'g': g, 'seq': 7, 'code': 'time', 'c': 0, 'pos': good, 'chk': 'x'}, {'t': 'state', 'i': hid, 'v': 5, 'g': g, 'seq': 9, 'd': {'p': [{'handi': 999, 'score': 1, 'innings': 0, 'run': 0, 'best': 0, 'fouls': 0}] * 2, 'turn': 0, 'three': True, 'limit': 'x'}, 'pos': good}, {'t': 'rv', 'i': hid, 'v': 5, 'r': 100, 'k': 2, 'n': '0' * 16}, {'t': 'rc', 'i': hid, 'v': 5, 'r': 100, 'c': 'zz'}]
    pub(f'junscarom/1/{code}/h', evil); B.wait_for_timeout(500)
    res['guest_unchanged'] = B.evaluate(snap) == before
    # a second device trying to take the guest seat is ignored by the host
    hb = A.evaluate(snap); pub(f'junscarom/1/{code}/g', [{'t': 'join', 'i': 'intruder', 'h': 500, 'v': 5}, {'t': 'join', 'i': 'abcdefgh', 'h': 500, 'v': 5, 'nm': '<script>'}, {'t': 'state', 'i': 'abcdefgh', 'g': g, 'seq': 50, 'd': {}, 'pos': good, 'v': 5}]); A.wait_for_timeout(400)
    res['host_unchanged'] = A.evaluate(snap) == hb
    res['still_playable'] = A.evaluate("()=>{__carom.setAim(33,40);__carom.shoot();return __carom.state}") == 'running' and B.wait_for_function("()=>__carom.state==='running'", timeout=3000) is not None
    b.close()
bk.terminate(); print(json.dumps(res), 'errors', errors)
