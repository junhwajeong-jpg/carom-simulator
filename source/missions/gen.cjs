// Mission candidate search. Usage: node gen.cjs <seed> <seconds> <mode:general|gap|gather> <outfile>
const fs = require('fs'), vm = require('vm');
const ctx = {}; vm.createContext(ctx); vm.runInContext(fs.readFileSync(require('path').join(__dirname, '..', 'build', 'engine.js'), 'utf8'), ctx);
const P = ctx.CaromPhysics, M = require(require('path').join(__dirname, '..', 'src', 'mission-core.js'));
const { W, H, R, D } = M, DT = 1 / 240;
let seed = +process.argv[2] >>> 0; const SECONDS = +process.argv[3], MODE = process.argv[4], OUT = process.argv[5];
const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296, rr = (a, b) => a + rnd() * (b - a);
const r2 = v => Math.round(v * 100) / 100;
const inside = p => p.x >= R + 25 && p.x <= W - R - 25 && p.y >= R + 25 && p.y <= H - R - 25;
const apart = (ps, min) => ps.every((a, i) => ps.every((b, j) => j <= i || Math.hypot(a.x - b.x, a.y - b.y) >= min));
const rp = (m = 30) => ({ x: Math.round(rr(R + m, W - R - m)), y: Math.round(rr(R + m, H - R - m)) });

function run(balls, angle, power, toRest, dt = DT) {
  const c = 0, e = new P(balls, {}); e.record = () => {};
  const line = []; let first = null, firstRed = -1, scored = false, yellow = false, rails = 0;
  const pair = e.resolvePair, wall = e.resolveWall;
  e.resolvePair = function (i, j) {
    const ok = pair.call(this, i, j);
    if (ok && (i === c || j === c)) {
      const b = i === c ? j : i; if (!first) first = { x: this.balls[c].x, y: this.balls[c].y };
      line.push({ k: 'ball', b });
      if (b === 3) yellow = true; else if (firstRed < 0) firstRed = b; else if (b !== firstRed) scored = true;
    }
    return ok;
  };
  e.resolveWall = function (ev) {
    const ok = wall.call(this, ev);
    if (ok && ev.i === c) { if (!first) first = { x: this.balls[c].x, y: this.balls[c].y }; line.push({ k: 'rail', rail: M.railOf(ev) }); if (!scored) rails++; }
    return ok;
  };
  e.launch(c, angle, 150 + 35 * power);
  let guard = 0, pre = 0;
  while (e.moving() && guard++ < 12000) {
    e.step(dt);
    if (yellow) break;
    if (!scored && (firstRed < 0 ? rails > 3 : rails > 11)) break;
    if (scored && !toRest) break;
  }
  const finals = e.balls.map(b => ({ x: b.x, y: b.y }));
  return { line, trail: [balls[0], first || finals[0]], finals, scored, yellow, complete: !e.moving() };
}
const GATHER = [520, 420, 320];
function cats(mode) {
  const list = [];
  for (const c of M.CATS) {
    if (c.key === 'gap') { if (mode === 'gap') list.push({ id: 'gap', cat: 'gap', goal: c.goal }); }
    else if (c.key === 'gather') { if (mode === 'gather') for (const g of GATHER) list.push({ id: 'gather' + g, cat: 'gather', goal: { ...c.goal, gather: g } }); }
    else if (mode === 'general') list.push({ id: c.key, cat: c.key, goal: c.goal });
  }
  return list;
}
function okFull(spec, balls, gap, a, p) {
  const res = run(balls, a, p, true);
  if (!res.complete) return false;
  return M.judge({ balls, goal: spec.goal, gap }, res).ok;
}
function firstHit(balls, angle) {
  const a = angle * Math.PI / 180, dx = Math.cos(a), dy = -Math.sin(a), c = balls[0]; let best = Infinity, who = 'rail';
  for (let i = 1; i < 4; i++) {
    const ox = balls[i].x - c.x, oy = balls[i].y - c.y, along = ox * dx + oy * dy, disc = D * D - (ox * ox + oy * oy - along * along);
    if (along > 0 && disc >= 0) { const t = along - Math.sqrt(disc); if (t < best) { best = t; who = i === 3 ? 'yellow' : 'red'; } }
  }
  return who;
}
function search(balls, gap, mode, angles, powers) {
  const specs = cats(mode), hits = {}, needRest = mode === 'gather', redOnly = mode === 'gather';
  for (let pi = 0; pi < powers.length; pi++) for (const a of angles) {
    const fh = firstHit(balls, a);
    if (fh === 'yellow' || (fh === 'rail' && (redOnly || pi > 0))) continue;
    const res = run(balls, a, powers[pi], needRest, 1 / 30);
    if (!res.scored || res.yellow) continue;
    for (const s of specs) {
      const m = { balls, goal: s.goal, gap };
      const good = needRest ? (res.complete && M.judge(m, res).ok) : (M.scan(s.goal, res.line, balls).status === 'scored' && (!gap || M.judge({ ...m, goal: { ...s.goal } }, res).why !== 'gap'));
      if (good) ((hits[s.id] = hits[s.id] || {})[pi] = hits[s.id][pi] || []).push(a);
    }
  }
  const out = [];
  for (const s of specs) {
    if (!hits[s.id]) continue;
    let best = null;
    for (const pi of Object.keys(hits[s.id])) {
      const p = powers[pi], seeds = hits[s.id][pi], wins = []; let covered = -1e9;
      for (const a0 of seeds) {
        if (a0 <= covered) continue;
        if (!okFull(s, balls, gap, a0, p)) continue;
        let lo = a0, hi = a0;
        for (;;) { const st = a0 - lo < .4 ? .02 : .1; if (a0 - lo > 4 || !okFull(s, balls, gap, r2(lo - st), p)) break; lo = r2(lo - st); }
        for (;;) { const st = hi - a0 < .4 ? .02 : .1; if (hi - a0 > 4 || !okFull(s, balls, gap, r2(hi + st), p)) break; hi = r2(hi + st); }
        covered = hi; wins.push([lo, hi]);
      }
      if (!wins.length) continue;
      const measure = wins.reduce((t, w) => t + (w[1] - w[0]) + .02, 0), wide = wins.reduce((b, w) => w[1] - w[0] > b[1] - b[0] ? w : b);
      if (!best || measure > best.measure) best = { p, measure, wide, n: wins.length };
    }
    if (!best) continue;
    const a = r2((((best.wide[0] + best.wide[1]) / 2) % 360 + 360) % 360);
    if (!okFull(s, balls, gap, a, best.p)) continue;
    out.push({ cat: s.cat, goal: s.goal, balls, gap: gap || undefined, sol: { a, p: best.p }, win: r2(best.wide[1] - best.wide[0] + .02), measure: r2(best.measure), windows: best.n });
  }
  return out;
}
const sweep = step => { const a = []; for (let k = 0; k * step < 360 - 1e-9; k++) a.push(r2(k * step)); return a; };
function layoutGeneral() { for (;;) { const b = [rp(), rp(), rp(), rp()]; if (apart(b, 120)) return b; } }
function layoutGather() {
  for (;;) {
    const r1 = rp(160), t = rr(0, 6.283), d = rr(110, 380), r2b = { x: Math.round(r1.x + Math.cos(t) * d), y: Math.round(r1.y + Math.sin(t) * d) };
    const u = rr(0, 6.283), e = rr(250, 900), cue = { x: Math.round(r1.x + Math.cos(u) * e), y: Math.round(r1.y + Math.sin(u) * e) }, y = rp();
    const b = [cue, r1, r2b, y];
    if (b.every(inside) && apart(b, 100) && Math.hypot(y.x - r1.x, y.y - r1.y) > 320) return b;
  }
}
function layoutGap() {
  for (;;) {
    const kind = Math.floor(rnd() * 5), c = Math.round(rr(8, 95)), balls = [null, null, null, null]; let gap, G, n, u;
    if (kind < 2) {                       // yellow + one red
      const red = 1 + kind, other = 3 - red; G = rp(260); const t = rr(0, 6.283); u = { x: Math.cos(t), y: Math.sin(t) }; n = { x: -u.y, y: u.x };
      const half = (2 * D + c) / 2;
      balls[3] = { x: G.x + u.x * half, y: G.y + u.y * half }; balls[red] = { x: G.x - u.x * half, y: G.y - u.y * half };
      const dc = rr(260, 900), lc = rr(-120, 120), dr = rr(220, 900), lr = rr(-420, 420);
      balls[0] = { x: G.x + n.x * dc + u.x * lc, y: G.y + n.y * dc + u.y * lc }; balls[other] = { x: G.x - n.x * dr + u.x * lr, y: G.y - n.y * dr + u.y * lr };
      gap = [3, red];
    } else {                              // a ball and the rail beside it
      const who = kind === 2 ? 3 : kind - 2, rail = ['top', 'bottom', 'left', 'right'][Math.floor(rnd() * 4)], off = R + D + c;
      const A = rail === 'top' ? { x: rr(400, W - 400), y: off } : rail === 'bottom' ? { x: rr(400, W - 400), y: H - off } : rail === 'left' ? { x: off, y: rr(300, H - 300) } : { x: W - off, y: rr(300, H - 300) };
      balls[who] = A; const along = rail === 'top' || rail === 'bottom' ? { x: 1, y: 0 } : { x: 0, y: 1 }, inward = rail === 'top' ? { x: 0, y: 1 } : rail === 'bottom' ? { x: 0, y: -1 } : rail === 'left' ? { x: 1, y: 0 } : { x: -1, y: 0 };
      const sgn = rnd() < .5 ? 1 : -1, dc = rr(260, 800);
      balls[0] = { x: A.x + along.x * sgn * dc + inward.x * rr(-20, 160), y: A.y + along.y * sgn * dc + inward.y * rr(-20, 160) };
      for (let i = 1; i < 4; i++) if (!balls[i]) { const d = rr(200, 1100); balls[i] = { x: A.x - along.x * sgn * d + inward.x * rr(-40, 700), y: A.y - along.y * sgn * d + inward.y * rr(-40, 700) }; }
      gap = [who, rail];
    }
    for (const b of balls) { b.x = Math.round(b.x * 10) / 10; b.y = Math.round(b.y * 10) / 10; }
    if (!balls.every(inside) || !apart(balls, 100)) continue;
    const [a, b] = M.gapEnds({ balls, gap }), mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
    const centre = Math.atan2(balls[0].y - mid.y, mid.x - balls[0].x) * 180 / Math.PI, span = Math.atan2(Math.hypot(a.x - b.x, a.y - b.y) / 2, Math.hypot(mid.x - balls[0].x, mid.y - balls[0].y)) * 180 / Math.PI + 1;
    const angles = []; for (let d = -span; d <= span; d += .04) angles.push(r2(((centre + d) % 360 + 360) % 360));
    return { balls, gap, angles };
  }
}
const end = Date.now() + SECONDS * 1000, fd = fs.openSync(OUT, 'a'); let layouts = 0, found = 0;
while (Date.now() < end) {
  let res;
  if (MODE === 'gap') { const g = layoutGap(); res = search(g.balls, g.gap, 'gap', g.angles, [35, 55, 80]); }
  else if (MODE === 'gather') res = search(layoutGather(), null, 'gather', sweep(.25), [22, 32, 44, 58]);
  else if (MODE === 'close') res = search(layoutGather(), null, 'general', sweep(.2), [55, 35]);
  else res = search(layoutGeneral(), null, 'general', sweep(.2), [65, 40]);
  layouts++; found += res.length;
  for (const r of res) fs.writeSync(fd, JSON.stringify(r) + '\n');
}
console.log(MODE, 'layouts', layouts, 'candidates', found);
