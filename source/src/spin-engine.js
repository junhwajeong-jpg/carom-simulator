/* Spin physics (beta). Units: mm, seconds, radians.
   Axes are right-handed: x right, y down (as on screen), z into the table.
   Each ball carries, besides position and velocity:
     sx, sy  velocity of the ball's surface at the cloth contact point relative to the centre
             (rolling without slipping means s = -v; follow/draw are |s| larger/smaller or reversed)
     wz      spin about the vertical axis in rad/s (positive = clockwise seen from above)
   Between collisions the ball slides (friction opposes the contact-point slip u = v + s) until u = 0,
   then rolls. Ball-ball contact is frictionless, so spins survive it; cushions act with friction at a
   contact point above the ball's centre. Defaults are literature-range values tuned to a few reference
   shots, not measurements of a real table.
   Simplification asked for by the table's owner: once a ball has travelled `slideLimit` mm since it last
   started moving, it is treated as purely rolling for the rest of that run (s = -v at all times, also
   right after a ball or cushion contact), so follow, draw and skidding no longer bend its path. Off a
   cushion such a ball keeps the rebound direction but takes the speed it would have had after the
   skid (a rolling ball loses a good part of its speed there). Side spin (wz) is not affected and keeps
   working on the cushions. */
class CaromSpinPhysics {
  constructor(positions, config = {}) {
    this.width = 2448; this.height = 1224; this.radius = 32.75; this.g = 9810;
    this.config = { ...CaromSpinPhysics.DEFAULTS, ...config };
    this.setPositions(positions);
  }
  setPositions(positions) {
    this.balls = positions.map(b => ({ x: b.x, y: b.y, vx: 0, vy: 0, sx: 0, sy: 0, wz: 0, run: 0, off: !!b.off }));   // off: not on the table
    this.time = 0; this.ballHits = 0; this.cushionHits = 0;
    this.distance = this.balls.map(() => 0); this.events = []; this.lastRebound = null;
    this.trails = this.balls.map(b => [{ x: b.x, y: b.y }]);
  }
  /* tip.a / tip.b: cue-tip offset from the ball's centre as a fraction of the radius (right / up positive). */
  launch(index, degrees, speed, tip = { a: 0, b: 0 }) {
    const a = degrees * Math.PI / 180, dx = Math.cos(a), dy = -Math.sin(a), b = this.balls[index];
    b.vx = dx * speed; b.vy = dy * speed;
    b.sx = -2.5 * tip.b * speed * dx; b.sy = -2.5 * tip.b * speed * dy;
    b.wz = -2.5 * tip.a * speed / this.radius; b.run = 0;
  }
  moving() { return this.balls.some(b => b.vx !== 0 || b.vy !== 0 || b.sx !== 0 || b.sy !== 0); }
  energy() {
    const R = this.radius;
    return this.balls.reduce((t, b) => t + .5 * (b.vx * b.vx + b.vy * b.vy) + .2 * (b.sx * b.sx + b.sy * b.sy + R * R * b.wz * b.wz), 0);
  }
  record(force = false) {
    this.balls.forEach((b, i) => {
      const path = this.trails[i], p = path[path.length - 1];
      if (Math.hypot(p.x - b.x, p.y - b.y) <= (force ? .00001 : 4)) return;
      const point = { x: b.x, y: b.y };
      if (path.length >= 2) {
        const prev = path[path.length - 2], ax = p.x - prev.x, ay = p.y - prev.y;
        const bx = b.x - p.x, by = b.y - p.y;
        if (Math.abs(ax * by - ay * bx) <= 1e-8 * Math.hypot(ax, ay) * Math.hypot(bx, by) && ax * bx + ay * by >= 0) {
          path[path.length - 1] = point;
          return;
        }
      }
      path.push(point);
    });
  }
  advance(dt) {
    if (dt <= 0) return;
    this.balls.forEach((b, i) => {
      b.x += b.vx * dt; b.y += b.vy * dt;
      const moved = Math.hypot(b.vx, b.vy) * dt;
      this.distance[i] += moved; b.run += moved;
    });
    this.record();
  }
  /* Cloth friction over dt: sliding first (constant direction, so the path is a parabola), then rolling. */
  friction(dt) {
    const c = this.config, slide = c.slideFriction * this.g, roll = c.rollFriction * this.g;
    for (const b of this.balls) {
      if (b.wz !== 0) { const d = c.spinDecay * dt; b.wz = Math.abs(b.wz) <= d ? 0 : b.wz - Math.sign(b.wz) * d; }
      let t = dt;
      const ux = b.vx + b.sx, uy = b.vy + b.sy, u = Math.hypot(ux, uy);
      if (u > .5 && b.run < c.slideLimit) {
        const use = Math.min(t, u / (3.5 * slide)), ex = ux / u, ey = uy / u;
        b.vx -= slide * use * ex; b.vy -= slide * use * ey;
        b.sx -= 2.5 * slide * use * ex; b.sy -= 2.5 * slide * use * ey;
        t -= use;
        if (t <= 0) continue;
      }
      b.sx = -b.vx; b.sy = -b.vy;
      const speed = Math.hypot(b.vx, b.vy);
      if (speed === 0) continue;
      const ratio = Math.max(0, speed - roll * t) / speed;
      b.vx *= ratio; b.vy *= ratio; b.sx = -b.vx; b.sy = -b.vy;
    }
  }
  pairTime(a, b, limit) {
    const dx = b.x - a.x, dy = b.y - a.y;
    const vx = b.vx - a.vx, vy = b.vy - a.vy;
    const approach = dx * vx + dy * vy;
    if (approach >= -1e-7 * Math.hypot(dx, dy)) return null;
    const c = dx * dx + dy * dy - (2 * this.radius) ** 2;
    if (c <= 1e-6) return 0;
    const v2 = vx * vx + vy * vy;
    const discriminant = approach * approach - v2 * c;
    if (discriminant < 0 || v2 < 1e-14) return null;
    const t = c / (-approach + Math.sqrt(discriminant));
    return t >= -1e-9 && t <= limit + 1e-9 ? Math.max(0, t) : null;
  }
  nextEvents(limit) {
    let first = limit + 1; let events = [];
    const add = (t, e) => {
      if (t === null || t < -1e-9 || t > limit + 1e-9) return;
      t = Math.max(0, Math.min(limit, t));
      if (t < first - 1e-9) { first = t; events = [e]; }
      else if (Math.abs(t - first) <= 1e-9) events.push(e);
    };
    this.balls.forEach((b, i) => {
      const r = this.radius;
      if (b.off) return;
      if (b.vx < -1e-7) add((r - b.x) / b.vx, { type: 'wall', i, axis: 'x', side: -1 });
      if (b.vx > 1e-7) add((this.width - r - b.x) / b.vx, { type: 'wall', i, axis: 'x', side: 1 });
      if (b.vy < -1e-7) add((r - b.y) / b.vy, { type: 'wall', i, axis: 'y', side: -1 });
      if (b.vy > 1e-7) add((this.height - r - b.y) / b.vy, { type: 'wall', i, axis: 'y', side: 1 });
      for (let j = i + 1; j < this.balls.length; j++) if (!this.balls[j].off) add(this.pairTime(b, this.balls[j], limit), { type: 'ball', i, j });
    });
    return events.length ? { time: first, events } : null;
  }
  /* Equal masses, no friction between balls: only the velocity along the line of centres is exchanged. */
  resolvePair(i, j) {
    const a = this.balls[i], b = this.balls[j];
    const dx = b.x - a.x, dy = b.y - a.y, dist = Math.hypot(dx, dy);
    const nx = dist > 1e-10 ? dx / dist : 1, ny = dist > 1e-10 ? dy / dist : 0;
    const normalSpeed = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
    if (normalSpeed >= -1e-7) return false;
    const impulse = -(1 + this.config.ballRestitution) * normalSpeed / 2;
    a.vx -= impulse * nx; a.vy -= impulse * ny;
    b.vx += impulse * nx; b.vy += impulse * ny;
    this.ballHits++;
    this.events.push({ type: 'ball', i, j, time: this.time });
    return true;
  }
  /* Cushion: impulse at the contact point (above the centre) with restitution along the contact normal
     and Coulomb friction in the tangent plane (sticking when friction is large enough). */
  resolveWall(e) {
    const b = this.balls[e.i], c = this.config, R = this.radius;
    const nx = e.axis === 'x' ? e.side : 0, ny = e.axis === 'y' ? e.side : 0;
    const vn = b.vx * nx + b.vy * ny;
    if (vn <= 1e-7) return false;
    const vt0 = Math.abs(-b.vx * ny + b.vy * nx);
    b[e.axis] = e.side < 0 ? R : (e.axis === 'x' ? this.width : this.height) - R;
    const sin = c.cushionHeight, cos = Math.sqrt(1 - sin * sin);
    const rx = R * cos * nx, ry = R * cos * ny, rz = -R * sin;
    let wx = -b.sy / R, wy = b.sx / R, wz = b.wz;
    const cx = b.vx + (wy * rz - wz * ry), cy = b.vy + (wz * rx - wx * rz), cz = wx * ry - wy * rx;
    const Nx = -cos * nx, Ny = -cos * ny, Nz = sin;
    const cN = cx * Nx + cy * Ny + cz * Nz;
    const pn = -(1 + c.cushionRestitution) * cN;
    const tx = cx - cN * Nx, ty = cy - cN * Ny, tz = cz - cN * Nz, slip = Math.hypot(tx, ty, tz);
    let k = c.cushionGrip;                       // 2/7 would be a perfectly gripping, rigid cushion
    if (slip > 1e-9 && k * slip > c.cushionFriction * pn) k = c.cushionFriction * pn / slip;
    const px = -k * tx, py = -k * ty, pz = -k * tz;
    b.vx += pn * Nx + px; b.vy += pn * Ny + py;
    const q = 2.5 / (R * R);
    wx += q * (ry * pz - rz * py); wy += q * (rz * px - rx * pz); wz += q * (rx * py - ry * px);
    b.sx = R * wy; b.sy = -R * wx; b.wz = wz;
    // The ball must leave the cushion.
    const out = b.vx * nx + b.vy * ny;
    if (out > -.02 * vn) { b.vx += (-.02 * vn - out) * nx; b.vy += (-.02 * vn - out) * ny; }
    // Past the slide limit the ball leaves in the direction just computed, already rolling, at the speed
    // it would have settled to once the leftover spin had been used up (no skid, no curve).
    if (b.run >= c.slideLimit) {
      const sp = Math.hypot(b.vx, b.vy), k = sp > 0 ? Math.min(1, Math.hypot(5 * b.vx - 2 * b.sx, 5 * b.vy - 2 * b.sy) / (7 * sp)) : 0;
      b.vx *= k; b.vy *= k; b.sx = -b.vx; b.sy = -b.vy;
    }
    const vnOut = Math.abs(b.vx * nx + b.vy * ny), vtOut = Math.abs(-b.vx * ny + b.vy * nx);
    this.lastRebound = { incoming: Math.atan2(vt0, vn) * 180 / Math.PI, outgoing: Math.atan2(vtOut, vnOut) * 180 / Math.PI, i: e.i };
    this.cushionHits++;
    this.events.push({ ...e, time: this.time });
    return true;
  }
  correctPositions() {
    const r = this.radius, diameter = 2 * r;
    for (let k = 0; k < 24; k++) {
      let error = 0;
      for (let i = 0; i < this.balls.length; i++) {
        const a = this.balls[i];
        if (a.off) continue;
        a.x = Math.max(r, Math.min(this.width - r, a.x));
        a.y = Math.max(r, Math.min(this.height - r, a.y));
        for (let j = i + 1; j < this.balls.length; j++) {
          const b = this.balls[j], dx = b.x - a.x, dy = b.y - a.y;
          const dist = Math.hypot(dx, dy), overlap = diameter - dist;
          if (b.off || overlap <= 1e-8) continue;
          error = Math.max(error, overlap);
          const nx = dist > 1e-10 ? dx / dist : 1, ny = dist > 1e-10 ? dy / dist : 0;
          a.x -= nx * overlap / 2; a.y -= ny * overlap / 2;
          b.x += nx * overlap / 2; b.y += ny * overlap / 2;
        }
      }
      if (error < 1e-7) break;
    }
    for (const b of this.balls) {
      b.x = Math.max(r, Math.min(this.width - r, b.x));
      b.y = Math.max(r, Math.min(this.height - r, b.y));
    }
  }
  step(dt = 1 / 240) {
    this.friction(dt / 2);
    let remaining = dt, iterations = 0;
    while (remaining > 1e-10) {
      if (++iterations > 256) throw new Error('동시 충돌 계산 한도를 초과했습니다. 배치를 조금 바꿔 다시 시도하세요.');
      const next = this.nextEvents(remaining);
      if (!next) { this.advance(remaining); this.time += remaining; remaining = 0; break; }
      this.advance(next.time); this.time += next.time; remaining -= next.time;
      this.record(true);
      for (const e of next.events) {
        if (e.type === 'ball') this.resolvePair(e.i, e.j);
        else this.resolveWall(e);
      }
      this.correctPositions();
    }
    this.friction(dt / 2);
    // A ball rests once it neither travels nor slips; leftover vertical-axis spin is dropped with it.
    for (const b of this.balls) if (Math.hypot(b.vx, b.vy) < 1 && (b.run >= this.config.slideLimit || Math.hypot(b.vx + b.sx, b.vy + b.sy) < 2)) { b.vx = 0; b.vy = 0; b.sx = 0; b.sy = 0; b.run = 0; }
    if (!this.moving()) { for (const b of this.balls) b.wz = 0; this.record(true); }
  }
}
CaromSpinPhysics.DEFAULTS = { ballRestitution: .95, cushionRestitution: .95, cushionFriction: .2, cushionGrip: .16, slideFriction: .2, rollFriction: .006, spinDecay: 4, cushionHeight: .1, slideLimit: 1070 };
CaromSpinPhysics.TIP = 6 / 32.75;      // one "tip" = about 6 mm of cue-tip offset (half a 12 mm tip)
CaromSpinPhysics.POINT = 306;          // one diamond ("point") along the long rail, mm
CaromSpinPhysics.MAX_SPEED = 7400;     // launch speed at 100 % power, mm/s
globalThis.CaromSpinPhysics = CaromSpinPhysics;
