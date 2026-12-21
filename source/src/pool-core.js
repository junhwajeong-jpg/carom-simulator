/* Pocket billiards (pool) on the spin engine: a table with six pockets, and the rules of eight-ball.
   Units as in the spin engine: mm, seconds. Ball 0 is the cue ball, balls 1-15 are the object balls by number.

   Table (WPA 9 ft): playing surface 2540 x 1270 mm between the cushion noses, balls 57.15 mm.
   Pockets are openings in the cushions: the corner mouths are CORNER mm wide (measured across the corner, between the
   ends of the two cushions), the side mouths SIDE mm. Each cushion end is a point the ball can strike ("jaw").
   A ball whose centre passes the line between the two ends of a mouth has dropped. Real pockets have angled, padded
   facings and a shelf behind the mouth; this model has neither, so how balls rattle in the jaws is only approximate. */
class PoolPhysics extends CaromSpinPhysics {
  constructor(positions, config = {}) {
    super(positions, { ...PoolPhysics.DEFAULTS, ...config });
    this.width = PoolPhysics.W; this.height = PoolPhysics.H; this.radius = PoolPhysics.D / 2;
    const W = this.width, H = this.height, a = PoolPhysics.CORNER / Math.SQRT2, s = PoolPhysics.SIDE / 2;
    this.cornerA = a; this.sideS = s;
    this.jaws = [[a, 0], [W / 2 - s, 0], [W / 2 + s, 0], [W - a, 0], [a, H], [W / 2 - s, H], [W / 2 + s, H], [W - a, H], [0, a], [0, H - a], [W, a], [W, H - a]];
  }
  setPositions(positions) { super.setPositions(positions); this.potted = []; }
  onLongRail(x) { const W = this.width, a = this.cornerA, s = this.sideS; return (x >= a && x <= W / 2 - s) || (x >= W / 2 + s && x <= W - a); }
  onShortRail(y) { return y >= this.cornerA && y <= this.height - this.cornerA; }
  /* Pocket a ball's centre has dropped into: 0 1 2 along the top (left corner, side, right corner), 3 4 5 along the bottom; -1: none. */
  pocketOf(b) {
    const W = this.width, H = this.height, a = this.cornerA, s = this.sideS, drop = PoolPhysics.DROP;
    if (Math.abs(b.x - W / 2) < s) { if (b.y < drop) return 1; if (b.y > H - drop) return 4; }
    if (b.x + b.y < a) return 0; if (W - b.x + b.y < a) return 2; if (b.x + H - b.y < a) return 3; if (W - b.x + H - b.y < a) return 5;
    if (b.x < -this.radius || b.y < -this.radius || b.x > W + this.radius || b.y > H + this.radius) return (b.y < H / 2 ? 0 : 3) + (b.x < W / 3 ? 0 : b.x < 2 * W / 3 ? 1 : 2);   // never left outside
    return -1;
  }
  advance(dt) {
    super.advance(dt);
    this.balls.forEach((b, i) => {
      if (b.off) return; const p = this.pocketOf(b); if (p < 0) return;
      this.events.push({ type: 'pot', i, pocket: p, time: this.time, speed: Math.hypot(b.vx, b.vy) }); this.potted.push(i);
      b.off = true; b.vx = 0; b.vy = 0; b.sx = 0; b.sy = 0; b.wz = 0; b.run = 0; b.kx = 0; b.ky = 0;
    });
  }
  jawTime(b, J, limit) {
    const px = b.x - J[0], py = b.y - J[1], approach = px * b.vx + py * b.vy;
    if (approach >= -1e-7 * Math.hypot(px, py)) return null;
    const c = px * px + py * py - this.radius * this.radius;
    if (c <= 1e-6) return 0;
    const v2 = b.vx * b.vx + b.vy * b.vy, disc = approach * approach - v2 * c;
    if (disc < 0 || v2 < 1e-14) return null;
    const t = c / (-approach + Math.sqrt(disc));
    return t >= -1e-9 && t <= limit + 1e-9 ? Math.max(0, t) : null;
  }
  nextEvents(limit) {
    let first = limit + 1; let events = [];
    const add = (t, e) => {
      if (t === null || !(t >= -1e-9) || t > limit + 1e-9) return;
      t = Math.max(0, Math.min(limit, t));
      if (t < first - 1e-9) { first = t; events = [e]; }
      else if (Math.abs(t - first) <= 1e-9) events.push(e);
    };
    const r = this.radius;
    this.balls.forEach((b, i) => {
      if (b.off) return;
      // a cushion is only there between the pocket mouths: where the ball would meet the cushion line decides
      const wall = (t, axis, side) => { if (!(t >= -1e-9) || t > limit + 1e-9) return; const q = axis === 'x' ? b.y + b.vy * t : b.x + b.vx * t; if (axis === 'x' ? this.onShortRail(q) : this.onLongRail(q)) add(t, { type: 'wall', i, axis, side }); };
      if (b.vx < -1e-7) wall((r - b.x) / b.vx, 'x', -1);
      if (b.vx > 1e-7) wall((this.width - r - b.x) / b.vx, 'x', 1);
      if (b.vy < -1e-7) wall((r - b.y) / b.vy, 'y', -1);
      if (b.vy > 1e-7) wall((this.height - r - b.y) / b.vy, 'y', 1);
      if (b.vx !== 0 || b.vy !== 0) for (let k = 0; k < this.jaws.length; k++) add(this.jawTime(b, this.jaws[k], limit), { type: 'jaw', i, k });
      for (let j = i + 1; j < this.balls.length; j++) if (!this.balls[j].off) add(this.pairTime(b, this.balls[j], limit), { type: 'ball', i, j });
    });
    return events.length ? { time: first, events } : null;
  }
  /* The end of a cushion: the ball bounces off the point, losing more than on the cushion's face. */
  resolveJaw(e) {
    const b = this.balls[e.i], J = this.jaws[e.k]; let nx = b.x - J[0], ny = b.y - J[1]; const d = Math.hypot(nx, ny) || 1; nx /= d; ny /= d;
    const vn = b.vx * nx + b.vy * ny; if (vn >= -1e-7) return false;
    const before = Math.hypot(b.vx, b.vy), j = -(1 + PoolPhysics.JAW) * vn; b.vx += j * nx; b.vy += j * ny; b.run = 0;
    if (vn > -5) return true;   // only brushed it (a ball running along the cushion): not a hit worth counting
    this.cushionHits++; this.events.push({ type: 'jaw', i: e.i, k: e.k, time: this.time, speed: before });
    return true;
  }
  resolveWall(e) {
    if (e.type === 'jaw') return this.resolveJaw(e);
    const b = this.balls[e.i], speed = Math.hypot(b.vx, b.vy), n = this.events.length, done = super.resolveWall(e);
    if (done && this.events.length > n) this.events[this.events.length - 1].speed = speed;
    return done;
  }
  resolvePair(i, j) {
    const a = this.balls[i], b = this.balls[j], rel = Math.hypot(a.vx - b.vx, a.vy - b.vy), n = this.events.length, done = super.resolvePair(i, j);
    if (done && this.events.length > n) this.events[this.events.length - 1].speed = rel;
    return done;
  }
  correctPositions() {
    const r = this.radius, D = 2 * r, W = this.width, H = this.height;
    const keep = b => {
      if (this.onShortRail(b.y)) b.x = Math.max(r, Math.min(W - r, b.x));
      if (this.onLongRail(b.x)) b.y = Math.max(r, Math.min(H - r, b.y));
      for (const J of this.jaws) { const dx = b.x - J[0], dy = b.y - J[1], d = Math.hypot(dx, dy); if (d < r && d > 1e-9) { b.x = J[0] + dx / d * r; b.y = J[1] + dy / d * r; } }
    };
    for (let k = 0; k < 24; k++) {
      let error = 0;
      for (let i = 0; i < this.balls.length; i++) {
        const a = this.balls[i]; if (a.off) continue;
        keep(a);
        for (let j = i + 1; j < this.balls.length; j++) {
          const b = this.balls[j]; if (b.off) continue;
          const dx = b.x - a.x, dy = b.y - a.y, dist = Math.hypot(dx, dy), overlap = D - dist;
          if (overlap <= 1e-8) continue;
          error = Math.max(error, overlap);
          const nx = dist > 1e-10 ? dx / dist : 1, ny = dist > 1e-10 ? dy / dist : 0;
          a.x -= nx * overlap / 2; a.y -= ny * overlap / 2; b.x += nx * overlap / 2; b.y += ny * overlap / 2;
        }
      }
      if (error < 1e-7) break;
    }
    for (const b of this.balls) if (!b.off) keep(b);
  }
  step(dt = 1 / 240) {
    this.friction(dt / 2);
    let remaining = dt, iterations = 0;
    while (remaining > 1e-10) {
      if (++iterations > 4000) { this.advance(remaining); this.time += remaining; break; }   // a packed rack makes long chains of contacts; never stall on them
      const next = this.nextEvents(remaining);
      if (!next) { this.advance(remaining); this.time += remaining; remaining = 0; break; }
      this.advance(next.time); this.time += next.time; remaining -= next.time;
      this.record(true);
      for (const e of next.events) {
        if (this.balls[e.i].off || (e.type === 'ball' && this.balls[e.j].off)) continue;   // dropped in this very instant
        if (e.type === 'ball') this.resolvePair(e.i, e.j); else this.resolveWall(e);
      }
      this.correctPositions();
    }
    this.friction(dt / 2);
    for (const b of this.balls) if (Math.hypot(b.vx, b.vy) < 1 && Math.hypot(b.vx + b.sx, b.vy + b.sy) < 2) { b.vx = 0; b.vy = 0; b.sx = 0; b.sy = 0; b.run = 0; b.kx = 0; b.ky = 0; }
    if (!this.moving()) { for (const b of this.balls) b.wz = 0; this.record(true); }
  }
}
PoolPhysics.W = 2540; PoolPhysics.H = 1270; PoolPhysics.D = 57.15;
PoolPhysics.CORNER = 115; PoolPhysics.SIDE = 130;   // pocket mouths, mm (WPA: 114-117 and 127-130)
PoolPhysics.DROP = 4;                               // a side pocket takes the ball once its centre is this close to the cushion line
PoolPhysics.JAW = .45;                              // restitution off the end of a cushion
PoolPhysics.MAX_SPEED = 7000;                       // cue-ball speed at 100 % power: a firm break
/* Pool cloth and cushions are slower than a heated carom table; no slide limit (follow and draw act as they really do). */
PoolPhysics.DEFAULTS = { ballRestitution: .95, cushionRestitution: .9, cushionFriction: .3, cushionGrip: .25, slideFriction: .2, rollFriction: .01, spinDecay: 6, cushionHeight: .27, slideLimit: 1e9 };   // a rolling ball square into a cushion comes back with about 55 % of its speed
PoolPhysics.speedOf = pct => 150 + (PoolPhysics.MAX_SPEED - 150) * Math.pow(Math.max(0, Math.min(1, pct / 100)), 1.35);   // finer steps at the soft end
PoolPhysics.HEAD = { x: PoolPhysics.W / 4, y: PoolPhysics.H / 2 }; PoolPhysics.FOOT = { x: 3 * PoolPhysics.W / 4, y: PoolPhysics.H / 2 };
/* Eight-ball rack: apex on the foot spot, the 8 in the middle of the third row, a solid and a stripe in the two back corners. */
PoolPhysics.rack = (random = Math.random) => {
  const D = PoolPhysics.D + .05, dx = D * Math.sqrt(3) / 2, spots = [];
  for (let k = 0; k < 5; k++) for (let j = 0; j <= k; j++) spots.push({ x: PoolPhysics.FOOT.x + k * dx, y: PoolPhysics.FOOT.y + (j - k / 2) * D, k, j });
  const shuffle = a => { for (let i = a.length - 1; i > 0; i--) { const q = Math.floor(random() * (i + 1)); [a[i], a[q]] = [a[q], a[i]]; } return a; };
  const solids = shuffle([1, 2, 3, 4, 5, 6, 7]), stripes = shuffle([9, 10, 11, 12, 13, 14, 15]), flip = random() < .5;
  const cornerA = (flip ? solids : stripes).pop(), cornerB = (flip ? stripes : solids).pop(), rest = shuffle(solids.concat(stripes));
  const balls = [{ x: PoolPhysics.HEAD.x, y: PoolPhysics.HEAD.y }];
  // no rack is perfectly tight: hair-width gaps, a little different every time, are what make each break different
  for (const s of spots) balls[s.k === 2 && s.j === 1 ? 8 : s.k === 4 && s.j === 0 ? cornerA : s.k === 4 && s.j === 4 ? cornerB : rest.pop()] = { x: s.x + (s.k ? (random() - .5) * .1 : 0), y: s.y + (s.k ? (random() - .5) * .1 : 0) };
  return balls;
};

/* Eight-ball, the plain rules most halls play (no called pockets):
   - break: the table stays open; a ball down keeps the breaker at the table; the 8 down on the break is put back on the foot spot
   - open table: the first ball legally pocketed decides the groups (solids 1-7, stripes 9-15)
   - a turn goes on while the shooter pockets a ball of the own group without a foul
   - fouls: cue ball pocketed, no ball hit, first ball hit is not the shooter's (on an open table: the 8) -> the other player
     gets the cue ball in hand
   - the 8: pocketed after all of one's group, without a foul, wins; pocketed early or with a foul, loses */
const Pool8 = {
  group: n => n === 8 ? 'eight' : n >= 1 && n <= 7 ? 'solid' : n >= 9 && n <= 15 ? 'stripe' : null,
  NAME: { solid: '솔리드(1~7)', stripe: '스트라이프(9~15)' },
  start: (first = 0) => ({ turn: first, groups: [null, null], breakShot: true, inHand: true, kitchen: true, over: false, winner: -1, shots: 0 }),
  left: (onTable, group) => onTable.filter(n => Pool8.group(n) === group).length,
  /* shot: { first: number of the first ball the cue ball hit (0: none), potted: numbers in order (0: cue ball), onTable: object balls on the table before the shot } */
  judge(state, shot) {
    const me = state.turn, other = 1 - me, s = { ...state, groups: state.groups.slice(), shots: state.shots + 1, breakShot: false, kitchen: false, inHand: false };
    const potted = shot.potted, scratch = potted.includes(0), eight = potted.includes(8), objs = potted.filter(n => n !== 0 && n !== 8);
    const mine = state.groups[me], onEight = !!mine && Pool8.left(shot.onTable, mine) === 0;
    const out = { foul: '', respot8: false, text: '', keep: false, end: false };
    if (!shot.first) out.foul = '헛침'; else if (scratch) out.foul = '수구가 들어감';
    else if (!state.breakShot) {
      const g = Pool8.group(shot.first);
      if (!mine) { if (g === 'eight') out.foul = '8번을 먼저 맞힘'; }
      else if (onEight) { if (g !== 'eight') out.foul = '8번을 먼저 맞혀야 함'; }
      else if (g !== mine) out.foul = g === 'eight' ? '8번을 먼저 맞힘' : '상대 공을 먼저 맞힘';
    }
    if (eight) {
      if (state.breakShot) { out.respot8 = true; }
      else {
        s.over = true; out.end = true; s.winner = !out.foul && onEight ? me : other;
        out.text = s.winner === me ? `8번 성공 · ${me + 1}P 승리` : `8번을 ${out.foul ? '넣으며 파울(' + out.foul + ')' : '너무 일찍 넣음'} · ${other + 1}P 승리`;
        return { state: s, out };
      }
    }
    if (out.foul) { s.turn = other; s.inHand = true; out.text = `파울(${out.foul}) · ${other + 1}P 프리볼`; return { state: s, out }; }
    if (state.breakShot) {
      out.keep = objs.length > 0; if (!out.keep) s.turn = other;
      out.text = (out.respot8 ? '8번은 다시 올려놓음 · ' : '') + (out.keep ? `브레이크에서 ${objs.length}개 · ${me + 1}P 계속` : `브레이크에서 들어간 공 없음 · ${other + 1}P 차례`);
      return { state: s, out };
    }
    if (!mine) {
      if (objs.length) { const g = Pool8.group(objs[0]); s.groups[me] = g; s.groups[other] = g === 'solid' ? 'stripe' : 'solid'; out.keep = true; out.text = `${me + 1}P ${Pool8.NAME[g]} · 계속`; }
      else { s.turn = other; out.text = `들어간 공 없음 · ${other + 1}P 차례`; }
      return { state: s, out };
    }
    const own = objs.filter(n => Pool8.group(n) === mine).length;
    if (own) { out.keep = true; const left = Pool8.left(shot.onTable.filter(n => !objs.includes(n)), mine); out.text = left ? `${own}개 성공 · ${me + 1}P 계속` : `${me + 1}P 이제 8번`; }
    else { s.turn = other; out.text = (objs.length ? '상대 공만 들어감' : '들어간 공 없음') + ` · ${other + 1}P 차례`; }
    return { state: s, out };
  }
};
globalThis.PoolPhysics = PoolPhysics; globalThis.Pool8 = Pool8;
