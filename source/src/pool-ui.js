/* Pocket billiards screen: free practice and eight-ball for two players on one phone.
   Its own screen and controls (the carom code is built around four balls); physics and rules are in pool-core.js.
   Controls follow the carom table: drag the table to turn the cue, ↺ ↻ for 0.1°, the bar for power, 샷 → drag → let go. */
(() => {
  const $ = id => document.getElementById(id), P = PoolPhysics, W = P.W, H = P.H, D = P.D, R = D / 2, NS = 'http://www.w3.org/2000/svg', DT = 1 / 240;
  const COLORS = ['#f6f3e8', '#f2c114', '#2460c9', '#d3272c', '#6b2f95', '#ef7d16', '#1f8a4d', '#7b2222', '#151515'];
  const colorOf = n => n === 0 ? COLORS[0] : n === 8 ? COLORS[8] : COLORS[n > 8 ? n - 8 : n], striped = n => n > 8;
  const svg = $('plSvg'), clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const el = (name, attrs = {}, parent = svg) => { const n = document.createElementNS(NS, name); for (const k in attrs) n.setAttribute(k, attrs[k]); parent.appendChild(n); return n; };
  let built = false, nodes = [], aimPath, objPath, ghost, cueG, handRing;
  let pos = null, engine = null, mode = 'free', game = null, state = 'aim';   // aim | armed | running | over
  let angle = 0, power = 45, tip = { a: 0, b: 0 }, raf = 0, prevT = null, acc = 0, seen = 0, before = null, breakNext = 0, msgTimer = 0, drag = null, hold = 0, pv = null;

  function build() {
    if (built) return; built = true;
    const a = P.CORNER / Math.SQRT2, s = P.SIDE / 2, C = 52;
    el('rect', { x: -150, y: -150, width: W + 300, height: H + 300, rx: 70, fill: '#4b3020' });
    el('rect', { x: -138, y: -138, width: W + 276, height: H + 276, rx: 60, fill: 'none', stroke: '#6b4630', 'stroke-width': 6 });
    el('rect', { x: -C, y: -C, width: W + 2 * C, height: H + 2 * C, rx: 26, fill: '#080a0a' });
    el('rect', { x: 0, y: 0, width: W, height: H, fill: '#1c77ab' });
    // cushions: a strip of cloth between each pair of pocket mouths, cut back at an angle towards the pocket
    const strip = pts => el('polygon', { points: pts.map(p => p.join(',')).join(' '), fill: '#165f8b', stroke: '#124e73', 'stroke-width': 2 });
    for (const [y, o] of [[0, -C], [H, H + C]]) { strip([[a, y], [W / 2 - s, y], [W / 2 - s + 14, o], [a - 34, o]]); strip([[W / 2 + s, y], [W - a, y], [W - a + 34, o], [W / 2 + s - 14, o]]); }
    for (const [x, o] of [[0, -C], [W, W + C]]) strip([[x, a], [x, H - a], [o, H - a + 34], [o, a - 34]]);
    for (const [x, y] of [[0, 0], [W, 0], [0, H], [W, H]]) el('circle', { cx: x + (x ? 14 : -14), cy: y + (y ? 14 : -14), r: 62, fill: '#050606' });
    for (const y of [0, H]) el('circle', { cx: W / 2, cy: y + (y ? 40 : -40), r: 58, fill: '#050606' });
    for (let k = 1; k < 8; k++) if (k !== 4) for (const y of [-100, H + 100]) el('circle', { cx: W * k / 8, cy: y, r: 9, fill: '#e9dfc8' });
    for (let k = 1; k < 4; k++) for (const x of [-100, W + 100]) el('circle', { cx: x, cy: H * k / 4, r: 9, fill: '#e9dfc8' });
    el('path', { d: `M${W / 4} 0V${H}`, stroke: '#ffffff22', 'stroke-width': 3 });
    el('circle', { cx: P.FOOT.x, cy: P.FOOT.y, r: 7, fill: '#ffffff55' }); el('circle', { cx: P.HEAD.x, cy: P.HEAD.y, r: 7, fill: '#ffffff33' });
    const defs = el('defs'); el('circle', { r: R }, el('clipPath', { id: 'plClip' }, defs));
    aimPath = el('path', { fill: 'none', stroke: '#ffffffd0', 'stroke-width': 5, 'stroke-dasharray': '18 14', 'stroke-linecap': 'round' });
    objPath = el('path', { fill: 'none', stroke: '#ffe27a', 'stroke-width': 5, 'stroke-linecap': 'round' });
    ghost = el('circle', { r: R, fill: 'none', stroke: '#ffffffd0', 'stroke-width': 4 });
    handRing = el('circle', { r: R + 16, fill: 'none', stroke: '#d0ec98', 'stroke-width': 5, 'stroke-dasharray': '14 10' });
    for (let n = 0; n < 16; n++) {
      const g = el('g'); el('circle', { r: R, fill: striped(n) ? '#f6f3e8' : colorOf(n), stroke: '#00000055', 'stroke-width': 1.5 }, g);
      if (striped(n)) el('rect', { x: -R, y: -R * .56, width: D, height: R * 1.12, fill: colorOf(n), 'clip-path': 'url(#plClip)' }, g);
      if (n) { el('circle', { r: R * .47, fill: '#fff' }, g); el('text', { y: R * .2, 'text-anchor': 'middle', 'font-size': R * .58, 'font-weight': 800, 'font-family': 'system-ui,sans-serif', fill: '#111' }, g).textContent = n; }
      else el('circle', { r: 3.5, fill: '#c62828' }, g);
      el('circle', { r: R * .42, cx: -R * .32, cy: -R * .36, fill: '#ffffff30' }, g);
      nodes.push(g);
    }
    cueG = el('g'); el('line', { x1: R + 26, y1: 0, x2: R + 1380, y2: 0, stroke: '#c9a26a', 'stroke-width': 17, 'stroke-linecap': 'round' }, cueG);
    el('line', { x1: R + 900, y1: 0, x2: R + 1380, y2: 0, stroke: '#3a2a22', 'stroke-width': 20, 'stroke-linecap': 'round' }, cueG); el('line', { x1: R + 12, y1: 0, x2: R + 40, y2: 0, stroke: '#e9eef2', 'stroke-width': 13 }, cueG);
    el('line', { x1: R + 6, y1: 0, x2: R + 14, y2: 0, stroke: '#3d7fd6', 'stroke-width': 13 }, cueG);
  }
  /* The screen is one landscape surface that the app turns by 90° on a phone held upright: map a touch into the node's own box. */
  function loc(e, node) {
    const r = node.getBoundingClientRect(), rot = $('app').classList.contains('rot');
    return rot ? [(e.clientY - r.top) / r.height, (r.right - e.clientX) / r.width] : [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height];
  }
  const tablePoint = e => { const [u, v] = loc(e, svg); return { x: -150 + u * (W + 300), y: -150 + v * (H + 300) }; };
  function fit() { const m = $('plMid'), w = m.clientWidth, h = m.clientHeight, k = Math.min(w / (W + 300), h / (H + 300)); svg.style.width = Math.floor((W + 300) * k) + 'px'; svg.style.height = Math.floor((H + 300) * k) + 'px'; }
  function say(text, ms = 4200) { const m = $('plMsg'); m.textContent = text; m.classList.remove('off'); clearTimeout(msgTimer); if (ms) msgTimer = setTimeout(() => m.classList.add('off'), ms); }
  const sfx = (name, v) => { const b = window.__poolBridge; if (b && b.sfx) try { b.sfx(name, clamp(v, 0, 1)); } catch (error) { /* sound never stops a shot */ } };
  const onTable = () => { const a = []; for (let n = 1; n < 16; n++) if (!pos[n].off) a.push(n); return a; };
  const idle = () => state === 'aim' || state === 'armed';
  const inHand = () => mode === 'duel' ? !!(game && game.inHand && !game.over) : true;
  const movable = n => idle() && state !== 'armed' && (mode === 'free' || (n === 0 && inHand()));

  /* May ball n lie at (x, y)? On the cloth, clear of every other ball, not in a pocket mouth; behind the head line for the break. */
  function fits(n, x, y) {
    if (x < R + 1 || x > W - R - 1 || y < R + 1 || y > H - R - 1) return false;
    if (mode === 'duel' && n === 0 && game && game.kitchen && x > W / 4) return false;
    for (let k = 0; k < 16; k++) if (k !== n && !pos[k].off && Math.hypot(pos[k].x - x, pos[k].y - y) < D + .6) return false;
    return true;
  }
  function freeSpot(n, from, dirX) { for (let s = 0; s < 2400; s += 6) for (const sign of [1, -1]) { const x = from.x + sign * s * dirX, y = from.y + (dirX ? 0 : sign * s); if (fits(n, x, y)) return { x, y, off: false }; if (!s) break; } return { x: from.x, y: from.y, off: false }; }
  function putCue() { pos[0] = { x: -999, y: -999, off: true }; pos[0] = freeSpot(0, P.HEAD, 1); }
  function respot(n) { pos[n] = { x: -999, y: -999, off: true }; let p = null; for (let s = 0; s < 800 && !p; s += 4) if (fits(n, P.FOOT.x + s, P.FOOT.y)) p = { x: P.FOOT.x + s, y: P.FOOT.y, off: false }; pos[n] = p || freeSpot(n, P.FOOT, 1); }

  function rack(next) {
    cancelAnimationFrame(raf); engine = null; mode = next; pos = P.rack().map(p => ({ x: p.x, y: p.y, off: false })); state = 'aim'; tip = { a: 0, b: 0 }; angle = 0; pv = null;
    game = mode === 'duel' ? Pool8.start(breakNext) : null;
    for (const id of ['plMenuBox', 'plOverBox', 'plRuleBox', 'plTipBox']) $(id).hidden = true;
    say(mode === 'duel' ? `${game.turn + 1}P 브레이크 · 수구는 헤드 라인 뒤에서 옮길 수 있습니다` : '자유 연습 · 공은 끌어서 옮길 수 있습니다', 6000); render();
  }

  /* The cue ball's path up to its second contact (the carom table's rule), the ghost ball at the first ball it meets, and that ball's line. */
  function preview() {
    const key = [angle.toFixed(3), power, tip.a.toFixed(2), tip.b.toFixed(2)].join('|'); if (pv && pv.key === key) return pv;
    const a = angle * Math.PI / 180, dx = Math.cos(a), dy = -Math.sin(a), c = pos[0]; let best = Infinity, hit = -1;
    for (let n = 1; n < 16; n++) { if (pos[n].off) continue; const ox = pos[n].x - c.x, oy = pos[n].y - c.y, along = ox * dx + oy * dy; if (along <= 0) continue; const perp2 = ox * ox + oy * oy - along * along; if (perp2 >= D * D) continue; const t = along - Math.sqrt(D * D - perp2); if (t < best) { best = t; hit = n; } }
    const e = new P(pos.map(p => ({ ...p }))); e.launch(0, angle, P.speedOf(power), tip); let n = 0, mine = 0, firstBall = -1;
    while (e.moving() && n++ < 1500 && mine < 2) { const k = e.events.length; e.step(DT); for (let q = k; q < e.events.length; q++) { const v = e.events[q]; if (v.i === 0 || v.j === 0) { if (!mine && v.type === 'ball') firstBall = v.i === 0 ? v.j : v.i; mine++; } } }
    const path = e.trails[0].map(p => ({ x: p.x, y: p.y })); if (!e.balls[0].off) path.push({ x: e.balls[0].x, y: e.balls[0].y });
    let g = null, obj = null;
    if (firstBall > 0 && firstBall === hit) { g = { x: c.x + dx * best, y: c.y + dy * best }; const o = pos[hit], ux = (o.x - g.x) / D, uy = (o.y - g.y) / D; obj = [{ x: o.x, y: o.y }, { x: o.x + ux * 420, y: o.y + uy * 420 }]; }
    return pv = { key, path, ghost: g, obj, first: firstBall };
  }
  const groupOf = n => Pool8.group(n);
  function statusHtml() {
    const mb = n => `<i class="pl-mb" style="background:${striped(n) ? `linear-gradient(#f6f3e8 24%,${colorOf(n)} 24% 76%,#f6f3e8 76%)` : colorOf(n)}"><span>${n}</span></i>`;
    if (mode === 'free') return `<span class="pl-chip on"><b>자유 연습</b> 남은 공 ${onTable().length}</span>`;
    const left = onTable(), chip = i => { const g = game.groups[i], mine = g ? left.filter(n => groupOf(n) === g) : []; const balls = !g ? '오픈' : mine.length ? mine.map(mb).join('') : left.includes(8) ? mb(8) : ''; return `<span class="pl-chip${game.turn === i && !game.over ? ' on' : ''}"><b>${i + 1}P</b>${g ? (g === 'solid' ? '솔리드' : '스트라이프') + ' ' : ''}${balls}</span>`; };
    const note = game.over ? `🏆 ${game.winner + 1}P 승리` : game.breakShot ? `${game.turn + 1}P 브레이크` : game.inHand ? `${game.turn + 1}P 프리볼` : `${game.turn + 1}P 차례`;
    return chip(0) + `<span class="pl-note">${note}</span>` + chip(1);
  }
  function render() {
    if (!pos) return;
    const live = engine ? engine.balls : pos;
    for (let n = 0; n < 16; n++) { const b = live[n]; nodes[n].setAttribute('visibility', b.off ? 'hidden' : 'visible'); if (!b.off) nodes[n].setAttribute('transform', `translate(${b.x.toFixed(1)} ${b.y.toFixed(1)})`); }
    const aiming = idle() && !pos[0].off && !(drag && drag.kind === 'ball');
    for (const n of [aimPath, objPath, ghost, cueG]) n.setAttribute('visibility', aiming ? 'visible' : 'hidden');
    handRing.setAttribute('visibility', idle() && state !== 'armed' && mode === 'duel' && inHand() && !pos[0].off ? 'visible' : 'hidden');
    if (!pos[0].off) handRing.setAttribute('transform', `translate(${pos[0].x.toFixed(1)} ${pos[0].y.toFixed(1)})`);
    if (aiming) {
      const v = preview(); aimPath.setAttribute('d', v.path.map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(''));
      ghost.setAttribute('visibility', v.ghost ? 'visible' : 'hidden'); objPath.setAttribute('visibility', v.obj ? 'visible' : 'hidden');
      if (v.ghost) { ghost.setAttribute('cx', v.ghost.x.toFixed(1)); ghost.setAttribute('cy', v.ghost.y.toFixed(1)); objPath.setAttribute('d', `M${v.obj[0].x.toFixed(1)} ${v.obj[0].y.toFixed(1)}L${v.obj[1].x.toFixed(1)} ${v.obj[1].y.toFixed(1)}`); }
      cueG.setAttribute('transform', `translate(${pos[0].x.toFixed(1)} ${pos[0].y.toFixed(1)}) rotate(${(180 - angle).toFixed(2)}) translate(${(power * 2.2).toFixed(0)} 0)`);
    }
    $('plStatus').innerHTML = statusHtml();
    $('plPowFill').setAttribute('y', (214 - 2.08 * power).toFixed(1)); $('plPowFill').setAttribute('height', (2.08 * power).toFixed(1)); $('plPowTxt').textContent = power;
    const armed = state === 'armed'; $('plShot').textContent = armed ? '발사' : '샷'; $('plShot').classList.toggle('armed', armed); $('plShot').disabled = !idle() || pos[0].off; $('plCancel').hidden = !armed;
    for (const id of ['plL', 'plR', 'plTip']) $(id).disabled = !idle();
    $('plTip').textContent = tip.a || tip.b ? '당점 ●' : '당점';
  }

  function fire() {
    if (!idle() || pos[0].off) return;
    before = onTable(); engine = new P(pos.map(p => ({ ...p }))); engine.record = () => {}; engine.launch(0, angle, P.speedOf(power), tip);
    state = 'running'; seen = 0; prevT = null; acc = 0; pv = null; sfx('cue', power / 100); $('plMsg').classList.add('off'); render(); raf = requestAnimationFrame(loop);
  }
  function sounds() { let n = 0; for (; seen < engine.events.length; seen++) { const e = engine.events[seen]; if (n >= 4) continue; n++; if (e.type === 'ball') sfx('ball', (e.speed || 0) / 4200); else if (e.type === 'pot') sfx('wall', .55); else sfx('wall', (e.speed || 0) / 4600); } }
  function loop(ts) {
    if (state !== 'running') return;
    if (prevT === null) prevT = ts; acc += Math.min((ts - prevT) / 1000, .25); prevT = ts;
    while (acc >= DT && engine.moving()) { engine.step(DT); acc -= DT; }
    sounds(); render();
    if (engine.moving() && engine.time < 120) raf = requestAnimationFrame(loop); else finish();
  }
  function finish() {
    const ev = engine.events; let first = 0; for (const e of ev) if (e.type === 'ball' && (e.i === 0 || e.j === 0)) { first = e.i === 0 ? e.j : e.i; break; }
    const potted = ev.filter(e => e.type === 'pot').map(e => e.i);
    pos = engine.balls.map(b => ({ x: b.x, y: b.y, off: !!b.off })); engine = null; tip = { a: 0, b: 0 }; state = 'aim'; pv = null;
    if (mode === 'free') {
      if (potted.includes(0)) { putCue(); say('수구가 들어갔습니다 · 헤드 스폿에 다시 놓았습니다 (끌어서 옮길 수 있음)'); }
      else if (!onTable().length) say('모두 넣었습니다 · ☰ 메뉴에서 다시 세울 수 있습니다', 8000);
      else if (potted.length) say(`${potted.join('번 · ')}번 들어감`); else if (!first) say('헛침');
    } else {
      const r = Pool8.judge(game, { first, potted, onTable: before }); game = r.state;
      if (r.out.respot8) respot(8); if (potted.includes(0)) putCue();
      say(r.out.text, 6000); sfx(r.out.foul ? 'bad' : r.out.keep || (game.over && game.winner === (r.state.turn)) ? 'good' : 'wall', .6);
      if (game.over) { state = 'over'; breakNext = 1 - breakNext; $('plOverTitle').textContent = `🏆 ${game.winner + 1}P 승리`; $('plOverNote').textContent = r.out.text; $('plOverBox').hidden = false; sfx('win', .8); }
    }
    render();
  }

  /* ---- touch: a ball that may be moved is dragged; anywhere else turns the cue about the cue ball ---- */
  function nearest(p) { let best = -1, d = 95; for (let n = 0; n < 16; n++) { if (pos[n].off || !movable(n)) continue; const q = Math.hypot(pos[n].x - p.x, pos[n].y - p.y); if (q < d) { d = q; best = n; } } return best; }
  svg.addEventListener('pointerdown', e => {
    if (!idle() || drag) return; e.preventDefault(); try { svg.setPointerCapture(e.pointerId); } catch (error) { /* older browsers */ }
    const p = tablePoint(e), n = nearest(p);
    if (n >= 0) drag = { kind: 'ball', id: e.pointerId, n, ox: pos[n].x - p.x, oy: pos[n].y - p.y, moved: false };
    else drag = { kind: 'aim', id: e.pointerId, last: Math.atan2(p.y - pos[0].y, p.x - pos[0].x), moved: false };
    render();
  });
  svg.addEventListener('pointermove', e => {
    if (!drag || drag.id !== e.pointerId) return; const p = tablePoint(e);
    if (drag.kind === 'ball') { const x = p.x + drag.ox, y = p.y + drag.oy; if (fits(drag.n, x, y)) { pos[drag.n].x = x; pos[drag.n].y = y; drag.moved = true; pv = null; } }
    else if (!pos[0].off) { const now = Math.atan2(p.y - pos[0].y, p.x - pos[0].x); let d = now - drag.last; if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; drag.last = now; if (Math.hypot(p.x - pos[0].x, p.y - pos[0].y) > 60) { angle = (angle - d * 180 / Math.PI * (state === 'armed' ? .25 : 1) + 720) % 360; drag.moved = true; } }
    render();
  });
  const drop = e => { if (!drag || drag.id !== e.pointerId) return; const d = drag; drag = null; if (d.kind === 'aim' && state === 'armed' && e.type === 'pointerup') fire(); else render(); };
  svg.addEventListener('pointerup', drop); svg.addEventListener('pointercancel', drop);
  function nudge(sign) { if (!idle()) return; angle = (angle + sign * .1 + 360) % 360; render(); }
  for (const [id, sign] of [['plL', 1], ['plR', -1]]) {
    const b = $(id), stop = () => { clearInterval(hold); hold = 0; };
    b.addEventListener('pointerdown', e => { e.preventDefault(); nudge(sign); let n = 0; stop(); hold = setInterval(() => { n++; if (n > 5) { angle = (angle + sign * (n > 30 ? 1 : .2) + 360) % 360; render(); } }, 70); });
    for (const t of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(t, stop);
  }
  const pow = $('plPow'), setPow = e => { const [, v] = loc(e, pow); power = clamp(Math.round((214 - v * 220) / 2.08), 1, 100); render(); };
  pow.addEventListener('pointerdown', e => { if (!idle()) return; e.preventDefault(); try { pow.setPointerCapture(e.pointerId); } catch (error) { /* */ } pow._on = true; setPow(e); });
  pow.addEventListener('pointermove', e => { if (pow._on) setPow(e); }); for (const t of ['pointerup', 'pointercancel']) pow.addEventListener(t, () => { pow._on = false; });
  $('plShot').onclick = () => { if (state === 'aim') { state = 'armed'; say('당구대를 끌어 미세하게 맞추고 손을 떼면 발사 · 바로 치려면 [발사]', 5000); render(); } else if (state === 'armed') fire(); };
  $('plCancel').onclick = () => { if (state === 'armed') { state = 'aim'; render(); } };
  /* tip pad */
  const tipSvg = $('plTipSvg'), showTip = () => { $('plTipDot').setAttribute('cx', (tip.a * 100).toFixed(1)); $('plTipDot').setAttribute('cy', (-tip.b * 100).toFixed(1)); const v = Math.round(tip.b * 10), h = Math.round(tip.a * 10); $('plTipTxt').textContent = !v && !h ? '중심' : [v ? (v > 0 ? `위 ${v}` : `아래 ${-v}`) : '', h ? (h > 0 ? `오른쪽 ${h}` : `왼쪽 ${-h}`) : ''].filter(Boolean).join(' · ') + ' (최대 5)'; };
  const tipSet = e => { const [u, v] = loc(e, tipSvg); let a = (u * 220 - 110) / 100, b = -(v * 220 - 110) / 100; const m = Math.hypot(a, b); if (m > .5) { a *= .5 / m; b *= .5 / m; } if (m < .06) { a = 0; b = 0; } tip = { a: Math.round(a * 20) / 20, b: Math.round(b * 20) / 20 }; pv = null; showTip(); };
  tipSvg.addEventListener('pointerdown', e => { e.preventDefault(); try { tipSvg.setPointerCapture(e.pointerId); } catch (error) { /* */ } tipSvg._on = true; tipSet(e); }); tipSvg.addEventListener('pointermove', e => { if (tipSvg._on) tipSet(e); });
  for (const t of ['pointerup', 'pointercancel']) tipSvg.addEventListener(t, () => { tipSvg._on = false; });
  $('plTip').onclick = () => { if (!idle()) return; showTip(); $('plTipBox').hidden = false; };
  $('plTipMid').onclick = () => { tip = { a: 0, b: 0 }; pv = null; showTip(); }; $('plTipOk').onclick = () => { $('plTipBox').hidden = true; render(); };
  /* menu */
  const menu = () => { if (state === 'running') return; $('plMenuNote').textContent = mode === 'duel' && game && !game.over ? '지금 8볼 대결 중입니다. 새로 시작하면 이 판은 사라집니다.' : '국제 규격 당구대(254 × 127cm)와 공(57.15mm)입니다.'; $('plMenuBox').hidden = false; };
  $('plMenu').onclick = menu; $('plMenuClose').onclick = () => { $('plMenuBox').hidden = true; };
  $('plNewDuel').onclick = () => rack('duel'); $('plNewFree').onclick = () => rack('free');
  $('plRules').onclick = () => { $('plRuleBox').hidden = false; }; $('plRuleClose').onclick = () => { $('plRuleBox').hidden = true; };
  $('plAgain').onclick = () => rack('duel'); $('plOverFree').onclick = () => rack('free');
  const close = () => { cancelAnimationFrame(raf); if (state === 'running' && engine) { let n = 0; while (engine.moving() && n++ < 60000) engine.step(DT); finish(); } $('pool').hidden = true; };
  $('plExit').onclick = close; $('plOverExit').onclick = close;
  function open() { build(); $('pool').hidden = false; fit(); if (!pos) { rack('free'); $('plMenuBox').hidden = false; } else render(); }
  window.addEventListener('resize', () => { if (!$('pool').hidden) { fit(); setTimeout(fit, 250); } });
  window.PoolUI = { open, close };
  /* for the tests */
  window.__pool = {
    open, close, rack, fire, render, get state() { return state; }, get mode() { return mode; }, get game() { return game; }, get pos() { return pos; }, get engine() { return engine; }, get preview() { return idle() && !pos[0].off ? preview() : null; },
    get aim() { return { angle, power, tip }; }, setAim(a, p, t) { angle = a; if (p !== undefined) power = p; if (t) tip = t; pv = null; render(); },
    setBalls(list) { pos = list.map(p => ({ x: p.x, y: p.y, off: !!p.off })); pv = null; render(); }, setGame(g) { game = g; render(); },
    finishNow() { if (state !== 'running') return false; cancelAnimationFrame(raf); let n = 0; while (engine.moving() && n++ < 80000) engine.step(DT); finish(); return true; }, fits, tablePoint
  };
})();
