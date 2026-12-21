/* Photo of a real table -> where the balls are, in this app's table millimetres.
   Pure functions on { data: RGBA bytes, width, height }; no page, no camera. The page shrinks the photo first.

   How it works
   1. The cloth is the largest patch of the picture's dominant saturated colour (blue or green). Its outline, reduced to four
      straight sides, gives the four corners where the cloth meets the wooden rail. The person can move those corners.
   2. Those corners are a rectangle a cushion-width larger than the playing field, lying at about the height of the cushion
      noses. That fixes the perspective.
   3. Balls are round, ball-sized patches of white, yellow and red inside the cloth. Each is mapped through the perspective and
      then moved the few millimetres that the difference in height between the noses and a ball's centre makes from the
      camera's viewpoint. */
const PhotoTable = (() => {
  let W = 2448, H = 1224, D = 65.5, R = D / 2;   // the table in use (setTable): the middle table by default
  const CUSHION = 0.041 * 1224;   // cloth-covered cushion top, rail edge to nose: about 50 mm, measured against the rail sight dots (taken to be the same on the large table)
  function setTable(w, h, d) { W = w; H = h; D = d; R = d / 2; }
  const LIFT = 5;              // the rail edge and noses sit about this much higher than the centre of a ball

  function toHsv(img) {
    const n = img.width * img.height, d = img.data, Hh = new Float32Array(n), S = new Float32Array(n), V = new Float32Array(n);
    for (let i = 0, p = 0; i < n; i++, p += 4) {
      const r = d[p] / 255, g = d[p + 1] / 255, b = d[p + 2] / 255, mx = Math.max(r, g, b), mn = Math.min(r, g, b), c = mx - mn;
      let h = 0; if (c > 1e-6) { if (mx === r) h = ((g - b) / c) % 6; else if (mx === g) h = (b - r) / c + 2; else h = (r - g) / c + 4; h *= 60; if (h < 0) h += 360; }
      Hh[i] = h; S[i] = mx > 1e-6 ? c / mx : 0; V[i] = mx;
    }
    return { H: Hh, S, V };
  }
  const hueGap = (a, b) => { const d = Math.abs(a - b) % 360; return d > 180 ? 360 - d : d; };

  /* The cloth: dominant saturated hue in the middle of the picture, then the largest connected patch of it. */
  function findCloth(img, c) {
    const w = img.width, h = img.height, bins = new Float64Array(36);
    for (let y = Math.floor(h * 0.2); y < h * 0.8; y += 2) for (let x = Math.floor(w * 0.2); x < w * 0.8; x += 2) { const i = y * w + x; if (c.S[i] > 0.3 && c.V[i] > 0.25) bins[Math.floor(c.H[i] / 10) % 36] += c.S[i]; }
    let best = 0; for (let k = 1; k < 36; k++) if (bins[k] + bins[(k + 1) % 36] > bins[best] + bins[(best + 1) % 36]) best = k;
    const total = bins.reduce((a, b) => a + b, 0); if (!total) return null;
    let sx = 0, sy = 0; for (const k of [best, (best + 1) % 36]) { const a = (k * 10 + 5) * Math.PI / 180; sx += Math.cos(a) * bins[k]; sy += Math.sin(a) * bins[k]; }
    const hue = (Math.atan2(sy, sx) * 180 / Math.PI + 360) % 360;
    /* how saturated the cloth itself is, so that paler things of the same hue (jeans, a sofa, a wall) are left out */
    const sat = []; for (let y = Math.floor(h * 0.2); y < h * 0.8; y += 3) for (let x = Math.floor(w * 0.2); x < w * 0.8; x += 3) { const i = y * w + x; if (c.S[i] > 0.3 && c.V[i] > 0.25 && hueGap(c.H[i], hue) < 14) sat.push(c.S[i]); }
    sat.sort((a, b) => a - b); const sMid = sat.length ? sat[sat.length >> 1] : 0.5, sMin = Math.max(0.22, sMid * 0.68);
    const is = new Uint8Array(w * h); for (let i = 0; i < w * h; i++) if (c.V[i] > 0.18 && c.S[i] >= sMin && hueGap(c.H[i], hue) < 24) is[i] = 1;
    /* largest 4-connected patch */
    const lab = new Int32Array(w * h), stack = new Int32Array(w * h); let top = 0, bestArea = 0;
    for (let s = 0, id = 0; s < w * h; s++) {
      if (!is[s] || lab[s]) continue; id++; let n = 0, area = 0; stack[n++] = s; lab[s] = id;
      while (n) { const i = stack[--n]; area++; const x = i % w; if (x > 0 && is[i - 1] && !lab[i - 1]) { lab[i - 1] = id; stack[n++] = i - 1; } if (x < w - 1 && is[i + 1] && !lab[i + 1]) { lab[i + 1] = id; stack[n++] = i + 1; } if (i >= w && is[i - w] && !lab[i - w]) { lab[i - w] = id; stack[n++] = i - w; } if (i < w * h - w && is[i + w] && !lab[i + w]) { lab[i + w] = id; stack[n++] = i + w; } }
      if (area > bestArea) { bestArea = area; top = id; }
    }
    if (bestArea < w * h * 0.03) return null;
    const mask = new Uint8Array(w * h); for (let i = 0; i < w * h; i++) if (lab[i] === top) mask[i] = 1;
    /* The cloth's rim is a few blurred pixels where the colour fades into the rail: let the patch grow into paler pixels of
       the same hue, a few steps only, so that the outline sits on the rim and not somewhere inside the fade. */
    const sLow = Math.max(0.15, sMid * 0.4), pale = i => !mask[i] && c.V[i] > 0.3 && c.S[i] >= sLow && hueGap(c.H[i], hue) < 26;
    for (let step = 0; step < 4; step++) {
      const add = [];
      for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) { const i = y * w + x; if (pale(i) && (mask[i - 1] || mask[i + 1] || mask[i - w] || mask[i + w])) add.push(i); }
      if (!add.length) break; for (const i of add) mask[i] = 1;
    }
    return { hue, sMin, mask, like: is, area: bestArea };
  }

  /* Outline points -> convex hull -> the four-sided shape that wraps it with the least extra area. */
  function outline(mask, w, h) {
    const pts = [];
    for (let y = 0; y < h; y++) { let a = -1, b = -1; for (let x = 0; x < w; x++) if (mask[y * w + x]) { if (a < 0) a = x; b = x; } if (a >= 0) { pts.push([a, y]); if (b !== a) pts.push([b, y]); } }
    for (let x = 0; x < w; x++) { let a = -1, b = -1; for (let y = 0; y < h; y++) if (mask[y * w + x]) { if (a < 0) a = y; b = y; } if (a >= 0) { pts.push([x, a]); if (b !== a) pts.push([x, b]); } }
    return pts;
  }
  function hullOf(points) {
    const pts = points.slice().sort((p, q) => p[0] - q[0] || p[1] - q[1]);
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), lo = [], up = [];
    for (const p of pts) { while (lo.length >= 2 && cross(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
    for (let i = pts.length - 1; i >= 0; i--) { const p = pts[i]; while (up.length >= 2 && cross(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
    lo.pop(); up.pop(); return lo.concat(up);
  }
  function meet(a, b, c, d) {   // where line a-b meets line c-d
    const x1 = a[0], y1 = a[1], x2 = b[0], y2 = b[1], x3 = c[0], y3 = c[1], x4 = d[0], y4 = d[1], den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4);
    if (Math.abs(den) < 1e-9) return null; const t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den; return [x1 + t * (x2 - x1), y1 + t * (y2 - y1)];
  }
  function fourSides(hull) {
    let P = hull.slice();
    const tri = (a, b, c) => Math.abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2;
    /* drop corners that barely bend the outline, then remove the cheapest side until four are left */
    for (let changed = true; changed && P.length > 4;) { changed = false; for (let i = 0; i < P.length && P.length > 4; i++) { const a = P[(i + P.length - 1) % P.length], b = P[i], c = P[(i + 1) % P.length]; if (tri(a, b, c) < 0.6) { P.splice(i, 1); changed = true; i--; } } }
    while (P.length > 4) {
      let bi = -1, bq = null, ba = Infinity; const n = P.length;
      for (let i = 0; i < n; i++) {   // remove side i (P[i] -> P[i+1]) by extending its two neighbours
        const a = P[(i + n - 1) % n], b = P[i], c = P[(i + 1) % n], d = P[(i + 2) % n], q = meet(a, b, d, c); if (!q) continue;
        const ahead = (q[0] - b[0]) * (b[0] - a[0]) + (q[1] - b[1]) * (b[1] - a[1]), back = (q[0] - c[0]) * (c[0] - d[0]) + (q[1] - c[1]) * (c[1] - d[1]); if (ahead < 0 || back < 0) continue;
        const area = tri(b, q, c); if (area < ba) { ba = area; bi = i; bq = q; }
      }
      if (bi < 0) break; const n2 = P.length; if (bi === n2 - 1) { P[bi] = bq; P.shift(); } else P.splice(bi, 2, bq);
    }
    return P.length === 4 ? P : null;
  }
  /* Each side again, as the straight line through the outline points that lie along it (many points instead of the two that
     happened to stick out furthest). Points well inside the line are something standing in front of the edge and are left out. */
  function refine(quad, pts) {
    const cx = (quad[0][0] + quad[1][0] + quad[2][0] + quad[3][0]) / 4, cy = (quad[0][1] + quad[1][1] + quad[2][1] + quad[3][1]) / 4, lines = [];
    for (let i = 0; i < 4; i++) {
      const a = quad[i], b = quad[(i + 1) % 4], L = Math.hypot(b[0] - a[0], b[1] - a[1]); let ux = (b[0] - a[0]) / L, uy = (b[1] - a[1]) / L, nx = uy, ny = -ux; if ((cx - a[0]) * nx + (cy - a[1]) * ny > 0) { nx = -nx; ny = -ny; }   // n points away from the table
      let px = a[0], py = a[1], use = pts.filter(p => { const t = (p[0] - a[0]) * ux + (p[1] - a[1]) * uy, d = (p[0] - a[0]) * nx + (p[1] - a[1]) * ny; return t > L * 0.1 && t < L * 0.9 && d > -3 && d < 2.5; });
      for (let round = 0; round < 4 && use.length >= 12; round++) {
        let mx = 0, my = 0; for (const p of use) { mx += p[0]; my += p[1]; } mx /= use.length; my /= use.length;
        let sxx = 0, sxy = 0, syy = 0; for (const p of use) { const dx = p[0] - mx, dy = p[1] - my; sxx += dx * dx; sxy += dx * dy; syy += dy * dy; }
        const th = 0.5 * Math.atan2(2 * sxy, sxx - syy); let vx = Math.cos(th), vy = Math.sin(th); if (vx * ux + vy * uy < 0) { vx = -vx; vy = -vy; }
        ux = vx; uy = vy; nx = uy; ny = -ux; if ((cx - mx) * nx + (cy - my) * ny > 0) { nx = -nx; ny = -ny; } px = mx; py = my;
        const keep = use.filter(p => { const d = (p[0] - px) * nx + (p[1] - py) * ny; return d > -1.1 && d < 1.6; }); if (keep.length < 12 || keep.length === use.length) break; use = keep;
      }
      lines.push([[px, py], [px + ux, py + uy]]);
    }
    const out = []; for (let i = 0; i < 4; i++) { const q = meet(lines[(i + 3) % 4][0], lines[(i + 3) % 4][1], lines[i][0], lines[i][1]); if (!q || Math.hypot(q[0] - quad[i][0], q[1] - quad[i][1]) > 12) return quad; out.push(q); }
    return out;
  }
  function orderQuad(q) {   // top-left, top-right, bottom-right, bottom-left as seen in the picture
    const cx = (q[0][0] + q[1][0] + q[2][0] + q[3][0]) / 4, cy = (q[0][1] + q[1][1] + q[2][1] + q[3][1]) / 4;
    const s = q.slice().sort((a, b) => Math.atan2(a[1] - cy, a[0] - cx) - Math.atan2(b[1] - cy, b[0] - cx));   // clockwise on a screen, starting somewhere on the left
    let k = 0; for (let i = 1; i < 4; i++) if (s[i][0] + s[i][1] < s[k][0] + s[k][1]) k = i;
    return [s[k], s[(k + 1) % 4], s[(k + 2) % 4], s[(k + 3) % 4]];
  }

  /* Perspective between four point pairs, and small matrix helpers. */
  function solve(A, b) {
    const n = b.length; for (let i = 0; i < n; i++) A[i].push(b[i]);
    for (let c = 0; c < n; c++) { let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r; if (Math.abs(A[p][c]) < 1e-12) return null; [A[c], A[p]] = [A[p], A[c]]; for (let r = 0; r < n; r++) { if (r === c) continue; const f = A[r][c] / A[c][c]; if (f) for (let k = c; k <= n; k++) A[r][k] -= f * A[c][k]; } }
    return A.map((row, i) => row[n] / row[i]);
  }
  function homography(src, dst) {
    const A = [], b = []; for (let i = 0; i < 4; i++) { const [x, y] = src[i], [u, v] = dst[i]; A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u); A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v); }
    const s = solve(A, b); return s ? [s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], 1] : null;
  }
  const map = (m, x, y) => { const k = m[6] * x + m[7] * y + m[8]; return [(m[0] * x + m[1] * y + m[2]) / k, (m[3] * x + m[4] * y + m[5]) / k]; };
  const inside = (q, x, y) => { let s = 0; for (let i = 0; i < 4; i++) { const a = q[i], b = q[(i + 1) % 4], c = (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]); if (c > 0) s++; else if (c < 0) s--; } return Math.abs(s) === 4; };
  function widthAt(q, y) { let lo = Infinity, hi = -Infinity; for (let i = 0; i < 4; i++) { const a = q[i], b = q[(i + 1) % 4]; if ((a[1] - y) * (b[1] - y) > 0 || a[1] === b[1]) continue; const x = a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0]); lo = Math.min(lo, x); hi = Math.max(hi, x); } return hi > lo ? hi - lo : 0; }

  /* Table corners that the picture's corners (top-left, top-right, bottom-right, bottom-left) stand for.
     'short': the camera is behind a short rail, which is the bottom side of the picture; the far end becomes this app's right.
     'long':  the camera is at a long rail; left in the picture stays left. Both are plain turns, never a mirror image. */
  function tableCorners(view, flip) {
    const m = CUSHION, a = view === 'short' ? [[W + m, -m], [W + m, H + m], [-m, H + m], [-m, -m]] : [[-m, -m], [W + m, -m], [W + m, H + m], [-m, H + m]];
    return flip ? a.map(p => [W - p[0], H - p[1]]) : a;
  }

  /* Round patches of white, yellow and red inside the cloth. */
  function patches(img, c, quad, cloth) {
    const w = img.width, h = img.height, cls = new Uint8Array(w * h);
    const x0 = Math.max(0, Math.floor(Math.min(...quad.map(p => p[0])))), x1 = Math.min(w - 1, Math.ceil(Math.max(...quad.map(p => p[0])))), y0 = Math.max(0, Math.floor(Math.min(...quad.map(p => p[1])))), y1 = Math.min(h - 1, Math.ceil(Math.max(...quad.map(p => p[1]))));
    /* The brightest spots on the table are the lamps' reflections on the balls: their colour is the colour of the light. Dividing
       by it makes a white ball white again under dim or yellowish lamps. */
    const hist = new Uint32Array(256); let total = 0;
    for (let y = y0; y <= y1; y += 2) for (let x = x0; x <= x1; x += 2) if (inside(quad, x, y)) { hist[Math.round(c.V[y * w + x] * 255)]++; total++; }
    let cut = 255, acc = 0; while (cut > 0 && acc + hist[cut] < Math.max(12, total * 0.003)) acc += hist[cut--];
    let lr = 0, lg = 0, lb = 0, ln = 0; const d = img.data;
    for (let y = y0; y <= y1; y += 2) for (let x = x0; x <= x1; x += 2) { const i = y * w + x; if (c.V[i] * 255 >= cut && inside(quad, x, y)) { lr += d[i * 4]; lg += d[i * 4 + 1]; lb += d[i * 4 + 2]; ln++; } }
    let gr = 1, gg = 1, gb = 1; if (ln) { lr /= ln; lg /= ln; lb /= ln; const mx = Math.max(lr, lg, lb), mn = Math.min(lr, lg, lb); if (mx > 40 && (mx - mn) / mx < 0.5) { gr = 247 / lr; gg = 247 / lg; gb = 247 / lb; } }
    const cH = new Float32Array(w * h), cS = new Float32Array(w * h), cV = new Float32Array(w * h);
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const i = y * w + x, r = Math.min(1, d[i * 4] * gr / 255), g = Math.min(1, d[i * 4 + 1] * gg / 255), b = Math.min(1, d[i * 4 + 2] * gb / 255), mx = Math.max(r, g, b), mn = Math.min(r, g, b), ch = mx - mn;
      let hh = 0; if (ch > 1e-6) { if (mx === r) hh = ((g - b) / ch) % 6; else if (mx === g) hh = (b - r) / ch + 2; else hh = (r - g) / ch + 4; hh *= 60; if (hh < 0) hh += 360; }
      cH[i] = hh; cS[i] = mx > 1e-6 ? ch / mx : 0; cV[i] = mx;
    }
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      if (!inside(quad, x, y)) continue; const i = y * w + x, hh = cH[i], s = cS[i], v = cV[i];
      if (s >= 0.3 && v >= 0.25 && (hh >= 325 || hh <= 16)) cls[i] = 3;
      else if (s >= 0.34 && v >= 0.4 && hh >= 19 && hh <= 70) cls[i] = 2;
      else if (v >= 0.76 && (s < 0.24 || (s < 0.36 && hh >= 20 && hh <= 75))) cls[i] = 1;
    }
    const seen = new Uint8Array(w * h), stack = [], out = [], span = Math.sqrt(Math.abs((quad[0][0] - quad[2][0]) * (quad[1][1] - quad[3][1]) - (quad[1][0] - quad[3][0]) * (quad[0][1] - quad[2][1])) / 2);   // side of a square as large as the cloth in the picture
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const s0 = y * w + x, k = cls[s0]; if (!k || seen[s0]) continue;
      let n = 0, sx = 0, sy = 0, ax = x, bx = x, ay = y, by = y; stack.length = 0; stack.push(s0); seen[s0] = 1; const px = [];
      while (stack.length) { const i = stack.pop(), qx = i % w, qy = (i - qx) / w; n++; sx += qx; sy += qy; px.push(i); if (qx < ax) ax = qx; if (qx > bx) bx = qx; if (qy < ay) ay = qy; if (qy > by) by = qy;
        for (const j of [i - 1, i + 1, i - w, i + w]) { if (j < 0 || j >= w * h || seen[j] || cls[j] !== k) continue; if ((j === i - 1 && qx === 0) || (j === i + 1 && qx === w - 1)) continue; seen[j] = 1; stack.push(j); } }
      const bw = bx - ax + 1, bh = by - ay + 1; if (n < 12 || bw < 5 || bh < 4) continue;
      const fill = n / (Math.PI / 4 * bw * bh), asp = bw / bh, rel = Math.max(bw, bh) / span;
      if (fill < 0.5 || asp < 0.6 || asp > 1.9 || rel < 0.012 || rel > 0.16) continue;
      let ss = 0; for (const i of px) ss += cS[i];
      out.push({ kind: k, n, cx: sx / n, cy: sy / n, ax, bx, ay, by, bw, bh, fill, asp, rel, px, sat: ss / n });
    }
    /* A white ball does not always look white: it takes on the cloth's blue underneath, the lamp's yellow on top, and may carry
       coloured dots. So also collect every light patch that is not cloth, whatever its tint ("pale"); it is used only when no
       plainly white ball is found. */
    {
      const pale = new Uint8Array(w * h);
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const i = y * w + x; if (!inside(quad, x, y)) continue; if (cls[i] === 1 || (!cls[i] && !cloth.like[i] && cV[i] >= 0.5 && cS[i] < 0.5)) pale[i] = 1; }
      const done = new Uint8Array(w * h);
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
        const s0 = y * w + x; if (!pale[s0] || done[s0]) continue;
        let n = 0, sx = 0, sy = 0, ax = x, bx = x, ay = y, by = y; stack.length = 0; stack.push(s0); done[s0] = 1; const px = [];
        while (stack.length) { const i = stack.pop(), qx = i % w, qy = (i - qx) / w; n++; sx += qx; sy += qy; px.push(i); if (qx < ax) ax = qx; if (qx > bx) bx = qx; if (qy < ay) ay = qy; if (qy > by) by = qy;
          for (const j of [i - 1, i + 1, i - w, i + w]) { if (j < 0 || j >= w * h || done[j] || !pale[j]) continue; if ((j === i - 1 && qx === 0) || (j === i + 1 && qx === w - 1)) continue; done[j] = 1; stack.push(j); } }
        const bw = bx - ax + 1, bh = by - ay + 1; if (n < 12 || bw < 5 || bh < 4) continue;
        const fill = n / (Math.PI / 4 * bw * bh), asp = bw / bh, rel = Math.max(bw, bh) / span;
        if (fill < 0.55 || asp < 0.65 || asp > 1.6 || rel < 0.012 || rel > 0.16) continue;
        out.push({ kind: 4, n, cx: sx / n, cy: sy / n, ax, bx, ay, by, bw, bh, fill, asp, rel, px });
      }
    }
    /* the whole silhouette of each patch (a white ball's shaded underside, a red ball's highlight): everything around it that is
       neither cloth nor dark, as long as that is still ball-sized */
    for (const b of out) {
      const pad = Math.ceil(Math.max(b.bw, b.bh) * 1.1) + 2, wx0 = Math.max(0, b.ax - pad), wx1 = Math.min(w - 1, b.bx + pad), wy0 = Math.max(0, b.ay - pad), wy1 = Math.min(h - 1, b.by + pad), ww = wx1 - wx0 + 1, wh = wy1 - wy0 + 1, mark = new Uint8Array(ww * wh), st = [];
      const free = i => !cloth.like[i] && cV[i] > 0.3;
      for (const i of b.px) { const qx = i % w - wx0, qy = Math.floor(i / w) - wy0; mark[qy * ww + qx] = 1; st.push(qy * ww + qx); }
      let n = 0, ax = Infinity, bx = -Infinity, ay = Infinity, by = -Infinity, edge = false;
      while (st.length) { const i = st.pop(), qx = i % ww, qy = (i - qx) / ww; n++; if (qx < ax) ax = qx; if (qx > bx) bx = qx; if (qy < ay) ay = qy; if (qy > by) by = qy; if (qx === 0 || qy === 0 || qx === ww - 1 || qy === wh - 1) edge = true;
        for (const [dx, dy] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) { const nx = qx + dx, ny = qy + dy; if (nx < 0 || ny < 0 || nx >= ww || ny >= wh || mark[ny * ww + nx]) continue; if (!free((ny + wy0) * w + nx + wx0)) continue; mark[ny * ww + nx] = 1; st.push(ny * ww + nx); } }
      const sw = bx - ax + 1, sh = by - ay + 1;
      if (!edge && sw <= b.bw * 1.9 && sh <= b.bh * 2.1 && sw / sh > 0.7 && sw / sh < 1.45) { b.ix = wx0 + (ax + bx) / 2; b.iy = wy0 + (ay + by) / 2; b.d = Math.max(sw, sh); b.whole = true; }
      else { b.ix = (b.ax + b.bx) / 2; b.iy = (b.ay + b.by) / 2; b.d = Math.max(b.bw, b.bh); b.whole = false; }
      b.score = b.fill * Math.min(b.asp, 1 / b.asp) * (b.whole ? 1.2 : 1) * Math.sqrt(b.n); delete b.px;
    }
    return out;
  }

  /* Where the camera stands, in table millimetres, from the perspective itself (assuming the lens looks at the middle of the
     picture). Used only for the small height correction, so a rough answer is enough; null when the numbers are not believable. */
  function camera(toImage, w, h) {
    const g = toImage.slice(), cx = w / 2, cy = h / 2;   // table (in metres) -> picture, origin moved to the picture's middle
    const a = [g[0] - cx * g[6], g[3] - cy * g[6], g[6]], b = [g[1] - cx * g[7], g[4] - cy * g[7], g[7]], t = [g[2] - cx * g[8], g[5] - cy * g[8], g[8]];
    const f1 = Math.abs(a[2] * b[2]) > 1e-9 ? -(a[0] * b[0] + a[1] * b[1]) / (a[2] * b[2]) : NaN, den = a[2] * a[2] - b[2] * b[2], f2 = Math.abs(den) > 1e-9 ? (b[0] * b[0] + b[1] * b[1] - a[0] * a[0] - a[1] * a[1]) / den : NaN;
    const ok = v => Number.isFinite(v) && v > (0.35 * Math.max(w, h)) ** 2 && v < (6 * Math.max(w, h)) ** 2;
    let f2use = ok(f1) && ok(f2) ? (Math.abs(a[2] * b[2]) > Math.abs(den) ? f1 : f2) : ok(f1) ? f1 : ok(f2) ? f2 : NaN; if (!ok(f2use)) return null;
    const f = Math.sqrt(f2use), m1 = [a[0] / f, a[1] / f, a[2]], m2 = [b[0] / f, b[1] / f, b[2]], m3 = [t[0] / f, t[1] / f, t[2]];
    let lam = 2 / (Math.hypot(...m1) + Math.hypot(...m2)); if (m3[2] * lam < 0) lam = -lam;
    const r1 = m1.map(v => v * lam), r2 = m2.map(v => v * lam), tt = m3.map(v => v * lam), r3 = [r1[1] * r2[2] - r1[2] * r2[1], r1[2] * r2[0] - r1[0] * r2[2], r1[0] * r2[1] - r1[1] * r2[0]];
    const dot = (p, q) => p[0] * q[0] + p[1] * q[1] + p[2] * q[2];
    return { x: -dot(r1, tt) * 1000, y: -dot(r2, tt) * 1000, z: Math.abs(dot(r3, tt)) * 1000, f, agree: ok(f1) && ok(f2) ? Math.min(f1, f2) / Math.max(f1, f2) : 0 };
  }

  /* quad: the cloth's four corners in the picture (any order). view: 'short', 'long' or null to decide from the balls' size.
     Returns the balls found, each with its place in the picture and on this app's table. */
  function locate(img, quadIn, view = null, flip = false, pre = null) {
    const c = pre && pre.c || toHsv(img), cloth = pre && pre.cloth || findCloth(img, c); if (!cloth) return { ok: false, balls: [] };
    const quad = orderQuad(quadIn), found = patches(img, c, quad, cloth);
    const sizeIn = (v, x, y) => { const cs = tableCorners(v, false), fwd = homography(quad, cs), inv = homography(cs, quad); if (!fwd || !inv) return 0; const p = map(fwd, x, y), a = map(inv, p[0] - R, p[1]), b = map(inv, p[0] + R, p[1]), e = map(inv, p[0], p[1] - R), g = map(inv, p[0], p[1] + R); return Math.max(Math.hypot(a[0] - b[0], a[1] - b[1]), Math.hypot(e[0] - g[0], e[1] - g[1])); };
    if (!view) {   // read the wrong way round, the table's grid is stretched two to one and no ball comes out ball-sized
      const round = found.filter(b => b.whole || b.fill > 0.72).sort((p, q) => q.n - p.n).slice(0, 4), off = v => { const e = round.map(b => Math.abs(Math.log(b.d / (sizeIn(v, b.ix, b.iy) || 1) / 1.07))).sort((p, q) => p - q); return e.length ? e[e.length >> 1] : 9; };
      const bottom = Math.hypot(quad[2][0] - quad[3][0], quad[2][1] - quad[3][1]), side = (Math.hypot(quad[0][0] - quad[3][0], quad[0][1] - quad[3][1]) + Math.hypot(quad[1][0] - quad[2][0], quad[1][1] - quad[2][1])) / 2;
      view = round.length ? (off('short') <= off('long') ? 'short' : 'long') : (bottom > side * 1.6 ? 'long' : 'short');
    }
    const corners = tableCorners(view, flip), toTable = homography(quad, corners), toImage = homography(corners.map(p => [p[0] / 1000, p[1] / 1000]), quad); if (!toTable || !toImage) return { ok: false, balls: [] };
    let cam = camera(toImage, img.width, img.height);
    const guess = (() => { const mid = map(toTable, (quad[2][0] + quad[3][0]) / 2, (quad[2][1] + quad[3][1]) / 2), ctr = [W / 2, H / 2], dx = mid[0] - ctr[0], dy = mid[1] - ctr[1], L = Math.hypot(dx, dy) || 1; return { x: mid[0] + dx / L * 860, y: mid[1] + dy / L * 860, z: 780, guessed: true }; })();   // about a metre behind the near rail, at standing eye height
    if (!cam || cam.z < 250 || cam.z > 4000 || Math.hypot(cam.x - W / 2, cam.y - H / 2) > 9000) cam = guess;
    const balls = [];
    for (const b of found) {
      const want = sizeIn(view, b.ix, b.iy) || 1, ratio = b.d / want; if (ratio < 0.55 || ratio > 1.75) continue;
      const p = map(toTable, b.ix, b.iy), k = LIFT / Math.max(100, cam.z - LIFT), x = p[0] + (p[0] - cam.x) * k, y = p[1] + (p[1] - cam.y) * k;
      if (x < -R || y < -R || x > W + R || y > H + R) continue;
      balls.push({ kind: ['', 'white', 'yellow', 'red', 'pale'][b.kind], ix: b.ix, iy: b.iy, d: b.d, ratio, x, y, sat: b.sat || 0, score: b.score * (1 - Math.min(0.6, Math.abs(Math.log(ratio)))) });
    }
    /* A white ball is often only partly white in the picture (lit top, shaded underside). Where a light patch covers the same
       ball more completely, take the ball's place and size from that patch. */
    for (const wb of balls) {
      if (wb.kind !== 'white') continue;
      const whole = balls.filter(o => o.kind === 'pale' && Math.hypot(o.ix - wb.ix, o.iy - wb.iy) < (o.d + wb.d) * 0.5).sort((p, q) => Math.abs(Math.log(p.ratio)) - Math.abs(Math.log(q.ratio)))[0];
      if (whole && Math.abs(Math.log(whole.ratio)) < Math.abs(Math.log(wb.ratio)) && whole.d > wb.d) { wb.ix = whole.ix; wb.iy = whole.iy; wb.d = whole.d; wb.x = whole.x; wb.y = whole.y; wb.ratio = whole.ratio; wb.score = Math.max(wb.score, whole.score); wb.widened = true; }
    }
    balls.sort((p, q) => q.score - p.score);
    const pick = [], count = { white: 0, yellow: 0, red: 0 }, most = { white: 1, yellow: 1, red: 2 };
    for (const b of balls) { if (b.kind === 'pale' || count[b.kind] >= most[b.kind]) continue; if (pick.some(o => Math.hypot(o.ix - b.ix, o.iy - b.iy) < (o.d + b.d) * 0.4)) continue; count[b.kind]++; pick.push(b); }
    if (!count.white && count.yellow) {   // under yellow lamps the white ball can read as a second, paler yellow one
      const apart = (p, q) => Math.hypot(p.ix - q.ix, p.iy - q.iy) >= (p.d + q.d) * 0.4, y1 = pick.find(b => b.kind === 'yellow');
      const y2 = balls.filter(b => b.kind === 'yellow' && b !== y1 && pick.every(o => o === y1 || apart(o, b)) && apart(y1, b) && b.ratio > 0.7 && b.ratio < 1.5)[0];
      if (y2 && Math.abs(y1.sat - y2.sat) > 0.08) { const paler = y1.sat < y2.sat ? y1 : y2, deep = paler === y1 ? y2 : y1; if (deep === y2) { pick[pick.indexOf(y1)] = y2; } paler.kind = 'white'; paler.guessed = true; pick.push(paler); count.white = 1; }
    }
    if (!count.white) {   // no plainly white ball: the best light round patch that is not one of the balls already taken
      const spare = balls.find(b => b.kind === 'pale' && b.ratio > 0.7 && b.ratio < 1.5 && !pick.some(o => Math.hypot(o.ix - b.ix, o.iy - b.iy) < (o.d + b.d) * 0.4));
      if (spare) { spare.kind = 'white'; spare.guessed = true; pick.push(spare); }
    }
    return { ok: true, view, flip, quad, cam, balls: pick, all: balls.length };
  }

  /* The cloth's corners, found without help. null when no cloth stands out. */
  function corners(img, pre = null) {
    const c = pre && pre.c || toHsv(img), cloth = pre && pre.cloth || findCloth(img, c); if (!cloth) return null;
    const pts = outline(cloth.mask, img.width, img.height), q = fourSides(hullOf(pts)); return q ? refine(orderQuad(q), pts) : null;
  }
  function analyze(img) {
    const c = toHsv(img), cloth = findCloth(img, c), pre = { c, cloth }, quad = cloth ? corners(img, pre) : null;
    return { pre, quad, hue: cloth ? cloth.hue : null, found: quad ? locate(img, quad, null, false, pre) : { ok: false, balls: [] } };
  }
  /* Positions for this app's four balls (white, red, red, yellow) from what was found; balls that were not found keep their
     place. Everything is kept on the table and apart from each other. */
  function layout(balls, current) {
    const off = current.map(p => !!p.off), out = current.map(p => (p.off ? { x: -999, y: -999, off: true } : { x: p.x, y: p.y })), reds = balls.filter(b => b.kind === 'red'), set = [];   // off: a ball not on the table (three balls)
    const put = (i, b) => { if (b && !off[i]) { out[i] = { x: Math.min(W - R, Math.max(R, b.x)), y: Math.min(H - R, Math.max(R, b.y)) }; set.push(i); } };
    put(0, balls.find(b => b.kind === 'white')); put(3, balls.find(b => b.kind === 'yellow')); put(1, reds[0]); put(2, reds[1]);
    for (let round = 0; round < 60; round++) {
      let moved = false;
      for (let i = 0; i < out.length; i++) for (let j = i + 1; j < out.length; j++) {
        if (off[i] || off[j]) continue;
        const dx = out[j].x - out[i].x, dy = out[j].y - out[i].y, dist = Math.hypot(dx, dy); if (dist >= D + 0.01) continue;
        const a = dist > 1e-6 ? Math.atan2(dy, dx) : (i + j), push = (D + 0.02 - dist) / 2, mi = set.includes(i) && !set.includes(j) ? 0 : set.includes(j) && !set.includes(i) ? 2 : 1, mj = 2 - mi;   // a ball that was not found gives way to one that was
        out[i].x -= Math.cos(a) * push * mi; out[i].y -= Math.sin(a) * push * mi; out[j].x += Math.cos(a) * push * mj; out[j].y += Math.sin(a) * push * mj; moved = true;
      }
      for (const p of out) { if (p.off) continue; p.x = Math.min(W - R, Math.max(R, p.x)); p.y = Math.min(H - R, Math.max(R, p.y)); }
      if (!moved) break;
    }
    return { positions: out, placed: set };
  }
  return { analyze, corners, locate, layout, tableCorners, homography, map, orderQuad, setTable, get W() { return W; }, get H() { return H; }, get D() { return D; }, CUSHION, LIFT };
})();
if (typeof module !== 'undefined') module.exports = PhotoTable;
