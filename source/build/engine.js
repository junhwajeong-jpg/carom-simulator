
/* Units: mm, seconds. Equal-mass, non-spinning disks. Effective cloth drag
   approximates speed loss; these defaults are illustrative, not calibrated. */
class CaromPhysics {
  constructor(positions, config = {}) {
    this.width = 2448; this.height = 1224; this.radius = 32.75;
    this.config = { ballRestitution: .96, cushionRestitution: .84, friction: .012, ...config };
    this.setPositions(positions);
  }
  setPositions(positions) {
    this.balls = positions.map(b => ({ x: b.x, y: b.y, vx: 0, vy: 0 }));
    this.time = 0; this.ballHits = 0; this.cushionHits = 0;
    this.distance = this.balls.map(() => 0); this.events = []; this.lastRebound = null;
    this.trails = this.balls.map(b => [{ x: b.x, y: b.y }]);
  }
  launch(index, degrees, speed) {
    const a = degrees * Math.PI / 180;
    this.balls[index].vx = Math.cos(a) * speed;
    this.balls[index].vy = -Math.sin(a) * speed;
  }
  moving() { return this.balls.some(b => b.vx !== 0 || b.vy !== 0); }
  record(force = false) {
    this.balls.forEach((b, i) => {
      const path = this.trails[i], p = path[path.length - 1];
      if (Math.hypot(p.x - b.x, p.y - b.y) <= (force ? .00001 : 4)) return;
      const point = { x: b.x, y: b.y };
      // Keep straight segments compact, preserving every deflection vertex.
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
      this.distance[i] += Math.hypot(b.vx, b.vy) * dt;
    });
    this.record();
  }
  drag(dt) {
    const loss = this.config.friction * 9810 * dt;
    for (const b of this.balls) {
      const speed = Math.hypot(b.vx, b.vy);
      if (speed === 0) continue;
      const next = Math.max(0, speed - loss), ratio = next / speed;
      b.vx *= ratio; b.vy *= ratio;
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
    // Stable quadratic root for the first contact, including grazing impacts.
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
      if (b.vx < -1e-7) add((r - b.x) / b.vx, { type: 'wall', i, axis: 'x', side: -1 });
      if (b.vx > 1e-7) add((this.width - r - b.x) / b.vx, { type: 'wall', i, axis: 'x', side: 1 });
      if (b.vy < -1e-7) add((r - b.y) / b.vy, { type: 'wall', i, axis: 'y', side: -1 });
      if (b.vy > 1e-7) add((this.height - r - b.y) / b.vy, { type: 'wall', i, axis: 'y', side: 1 });
      for (let j = i + 1; j < this.balls.length; j++) {
        add(this.pairTime(b, this.balls[j], limit), { type: 'ball', i, j });
      }
    });
    return events.length ? { time: first, events } : null;
  }
  resolvePair(i, j) {
    const a = this.balls[i], b = this.balls[j];
    const dx = b.x - a.x, dy = b.y - a.y, dist = Math.hypot(dx, dy);
    const nx = dist > 1e-10 ? dx / dist : 1, ny = dist > 1e-10 ? dy / dist : 0;
    const normalSpeed = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny;
    if (normalSpeed >= -1e-7) return false;
    // Equal masses: impulse/m = -(1+e) * relativeNormalSpeed / 2.
    const impulse = -(1 + this.config.ballRestitution) * normalSpeed / 2;
    a.vx -= impulse * nx; a.vy -= impulse * ny;
    b.vx += impulse * nx; b.vy += impulse * ny;
    this.ballHits++;
    this.events.push({ type: 'ball', i, j, time: this.time });
    return true;
  }
  resolveWall(e) {
    const b = this.balls[e.i], key = e.axis === 'x' ? 'vx' : 'vy';
    if (b[key] * e.side <= 1e-7) return false;
    const vn = Math.abs(b[key]), vt = Math.abs(b[key === 'vx' ? 'vy' : 'vx']);
    b[e.axis] = e.side < 0 ? this.radius : (e.axis === 'x' ? this.width : this.height) - this.radius;
    b[key] *= -this.config.cushionRestitution;
    // Tangential velocity is preserved: no cushion spin/throw is modeled.
    this.lastRebound = {
      incoming: Math.atan2(vt, vn) * 180 / Math.PI,
      outgoing: Math.atan2(vt, Math.abs(b[key])) * 180 / Math.PI,
      i: e.i
    };
    this.cushionHits++;
    this.events.push({ ...e, time: this.time });
    return true;
  }
  correctPositions() {
    const r = this.radius, diameter = 2 * r;
    // Iterative geometric correction is only for round-off / simultaneous contacts.
    for (let k = 0; k < 24; k++) {
      let error = 0;
      for (let i = 0; i < this.balls.length; i++) {
        const a = this.balls[i];
        a.x = Math.max(r, Math.min(this.width - r, a.x));
        a.y = Math.max(r, Math.min(this.height - r, a.y));
        for (let j = i + 1; j < this.balls.length; j++) {
          const b = this.balls[j], dx = b.x - a.x, dy = b.y - a.y;
          const dist = Math.hypot(dx, dy), overlap = diameter - dist;
          if (overlap <= 1e-8) continue;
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
    this.drag(dt / 2);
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
    this.drag(dt / 2);
    // Negligible residual velocity is removed to terminate a shot cleanly.
    for (const b of this.balls) if (Math.hypot(b.vx, b.vy) < 1) { b.vx = 0; b.vy = 0; }
    if (!this.moving()) this.record(true);
  }
}
globalThis.CaromPhysics = CaromPhysics;

