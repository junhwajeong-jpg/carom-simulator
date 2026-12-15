// The photo module on its own: sample pictures (not shipped: they show other people) and altered copies of one of them.
// Run after photo/prepare has written the .rgba files; skips when the samples are not there.
const fs = require('fs'), P = require('../src/photo-core.js'), dir = '/home/claude/photo/';
if (!fs.existsSync(dir + 'a.rgba')) { console.log('photo samples not present: skipped'); process.exit(0); }
const load = n => { const m = JSON.parse(fs.readFileSync(dir + n + '.json')); return { data: new Uint8ClampedArray(fs.readFileSync(dir + n + '.rgba')), width: m.w, height: m.h }; };
const run = n => P.analyze(load(n)), kinds = f => f.balls.map(b => b.kind).sort().join(','), near = (f, b) => Math.min(...f.balls.filter(x => x.kind === b.kind).map(x => Math.hypot(x.x - b.x, x.y - b.y)));
const out = {}, ok = (c, msg) => { if (!c) { console.log('FAIL', msg); process.exitCode = 1; } };
const A = run('a'), B = run('b'), C = run('c');
for (const [n, r] of [['a', A], ['b', B], ['c', C]]) { out[n] = { view: r.found.view, balls: kinds(r.found) }; ok(r.quad && r.found.ok && r.found.view === 'short' && kinds(r.found) === 'red,red,white,yellow', n + ' four balls from the short end'); }
// the red ball that did not move between the first two pictures comes out at the same place
const ra = A.found.balls.filter(b => b.kind === 'red'), rb = B.found.balls.filter(b => b.kind === 'red'), same = Math.min(...ra.flatMap(p => rb.map(q => Math.hypot(p.x - q.x, p.y - q.y)))); out.same_ball_mm = +same.toFixed(1); ok(same < 10, 'same ball, two pictures');
// one picture turned on its side, enlarged, shrunk, with a green cloth, and under dim yellowish light
for (const [n, lim, want, view] of [['b_rot', 3, 'red,red,white,yellow', 'long'], ['b_big', 15, 'red,red,white,yellow', 'short'], ['b_small', 15, 'red,red,white,yellow', 'short'], ['b_green', 5, 'red,red,white', 'short'], ['b_warm_dim', 20, 'red,red,white,yellow', 'short'], ['b_greywhite', 12, 'red,red,white,yellow', 'short'], ['b_bluish', 12, 'red,red,white,yellow', 'short'], ['b_tintwhite', 25, 'red,red,white,yellow', 'short']]) {   // the last three: a white ball that is shaded grey, tinted by the cloth, lit yellow on top
  const r = run(n), worst = r.found.ok ? Math.max(...r.found.balls.map(b => near(B.found, b))) : 1e9; out[n] = { view: r.found.view, balls: kinds(r.found), worst_mm: +worst.toFixed(1) };
  ok(r.found.ok && r.found.view === view && kinds(r.found) === want && worst < lim, n);
}
// layout: found balls go to their places, a ball that was not found stays, nothing overlaps or leaves the table
const cur = [{ x: 612, y: 612 }, { x: 1836, y: 500 }, { x: 1836, y: 700 }, { x: 1224, y: 864 }], L = P.layout(C.found.balls.filter(b => b.kind !== 'yellow'), cur), ps = L.positions;
out.layout = { placed: L.placed, yellow_kept: ps[3].x === 1224 && ps[3].y === 864 }; ok(L.placed.join() === '0,1,2' && out.layout.yellow_kept, 'layout keeps a missing ball');
const tight = P.layout([{ kind: 'white', x: -50, y: 600 }, { kind: 'yellow', x: 10, y: 610 }, { kind: 'red', x: 2500, y: 1300 }, { kind: 'red', x: 2440, y: 1220 }], cur).positions;
let gap = Infinity; for (let i = 0; i < 4; i++) for (let j = i + 1; j < 4; j++) gap = Math.min(gap, Math.hypot(tight[i].x - tight[j].x, tight[i].y - tight[j].y));
out.tight = { min_gap: +gap.toFixed(2), on_table: tight.every(p => p.x >= 32.75 && p.x <= 2448 - 32.75 && p.y >= 32.75 && p.y <= 1224 - 32.75) }; ok(gap >= 65.5 && out.tight.on_table, 'layout separates and keeps on the table');
// a picture with no cloth in it
const blank = { data: new Uint8ClampedArray(200 * 150 * 4).fill(128), width: 200, height: 150 }, nb = P.analyze(blank); out.blank = { quad: nb.quad, ok: nb.found.ok }; ok(!nb.quad && !nb.found.ok, 'no cloth');
console.log(JSON.stringify(out, null, 1)); console.log(process.exitCode ? 'FAILED' : 'photo unit ok');
