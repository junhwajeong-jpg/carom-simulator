/* Mission rules, shared by the generator (Node) and the app.
   Balls: 0 white (cue), 1 red ①, 2 red ②, 3 yellow (opponent's cue ball).
   Rails: top/bottom are the long rails (장), left/right the short rails (단). */
const MissionCore = (() => {
  const W = 2448, H = 1224, R = 32.75, D = 65.5, YELLOW = 3;
  const CATS = [
    { key: 'direct', name: '기본 두께', goal: { pre: [0, 0], mid: [0, 0] } },
    { key: 'c1', name: '1쿠션 치기', goal: { pre: [0, 0], mid: [1, 1] } },
    { key: 'c2', name: '2쿠션 치기', goal: { pre: [0, 0], mid: [2, 2] } },
    { key: 'kiss', name: '걸어치기', goal: { pre: [1, 1], mid: [0, 1] } },
    { key: 'bank', name: '빈쿠션', goal: { pre: [2, 3], mid: [0, 6] } },
    { key: 'gather', name: '모아치기', goal: { pre: [0, 0], mid: [0, 2], gather: 420 } },
    { key: 'gap', name: '구멍치기', goal: { pre: [0, 3], mid: [0, 6], gap: true } },
    { key: 'back', name: '뒤돌리기', goal: { pre: [0, 0], mid: [3, 6], pattern: ['장', '단', '장'], firstRail: 'near' } },
    { key: 'front', name: '앞돌리기', goal: { pre: [0, 0], mid: [3, 6], pattern: ['장', '단', '장'], firstRail: 'far' } },
    { key: 'side', name: '옆돌리기', goal: { pre: [0, 0], mid: [3, 6], pattern: ['단', '장'] } },
    { key: 'big', name: '대회전', goal: { pre: [0, 0], mid: [4, 7] } },
    { key: 'cross', name: '횡단', goal: { pre: [0, 0], mid: [3, 6], pattern: ['장', '장', '장'] } }
  ];
  const railOf = e => e.axis === 'y' ? (e.side < 0 ? 'top' : 'bottom') : (e.side < 0 ? 'left' : 'right');
  const kindOf = rail => rail === 'top' || rail === 'bottom' ? '장' : '단';
  const nearLong = p => p.y < H / 2 ? 'top' : 'bottom';
  /* The cue ball's own contacts, in order, from the engine's event list. */
  function timeline(events, cue) {
    const out = [];
    for (const e of events) {
      if (e.type === 'ball') { if (e.i === cue || e.j === cue) out.push({ k: 'ball', b: e.i === cue ? e.j : e.i }); }
      else if (e.i === cue) out.push({ k: 'rail', rail: railOf(e) });
    }
    return out;
  }
  /* Route check on a (possibly unfinished) timeline: 'fail', 'scored' or 'open'. */
  function scan(goal, line, balls) {
    const s = { status: 'open', why: '', first: -1, pre: 0, mid: 0, rails: [] };
    const fail = why => { s.status = 'fail'; s.why = why; return s; };
    for (const ev of line) {
      if (ev.k === 'ball') {
        if (ev.b === YELLOW) return fail('yellow');
        if (s.first < 0) {
          if (s.pre < goal.pre[0]) return fail('pre');
          s.first = ev.b;
        } else if (ev.b !== s.first) {
          if (s.mid < goal.mid[0]) return fail('mid');
          if (goal.pattern) for (let i = 0; i < goal.pattern.length; i++) if (kindOf(s.rails[i]) !== goal.pattern[i]) return fail('pattern');
          if (goal.firstRail) {
            const near = nearLong(balls[s.first]);
            if ((goal.firstRail === 'near') !== (s.rails[0] === near)) return fail('firstRail');
          }
          s.status = 'scored'; return s;
        }
      } else if (s.first < 0) {
        if (++s.pre > goal.pre[1]) return fail('pre');
      } else {
        s.rails.push(ev.rail);
        if (++s.mid > goal.mid[1]) return fail('mid');
        if (goal.pattern && s.mid <= goal.pattern.length && kindOf(ev.rail) !== goal.pattern[s.mid - 1]) return fail('pattern');
        if (goal.firstRail && s.mid === 1 && (goal.firstRail === 'near') !== (ev.rail === nearLong(balls[s.first]))) return fail('firstRail');
      }
    }
    return s;
  }
  const cross = (a, b, c, d) => {
    const o = (p, q, r) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
    return o(a, b, c) * o(a, b, d) < 0 && o(c, d, a) * o(c, d, b) < 0;
  };
  /* Gap: the two ends of the opening (ball centres, or a ball centre and the point on the rail next to it). */
  function gapEnds(m) {
    const a = m.balls[m.gap[0]];
    if (typeof m.gap[1] === 'number') return [a, m.balls[m.gap[1]]];
    const rail = m.gap[1];
    return [a, rail === 'top' ? { x: a.x, y: 0 } : rail === 'bottom' ? { x: a.x, y: H } : rail === 'left' ? { x: 0, y: a.y } : { x: W, y: a.y }];
  }
  function gapWidth(m) { const [a, b] = gapEnds(m); return Math.hypot(a.x - b.x, a.y - b.y) - (typeof m.gap[1] === 'number' ? D : R); }
  /* Final verdict for a finished shot. run = { line, trail (cue polyline), finals (all balls at rest) }. */
  function judge(m, run) {
    const goal = m.goal, s = scan(goal, run.line, m.balls);
    const out = { ok: false, why: s.why, pre: s.pre, mid: s.mid, rails: s.rails, spread: 0 };
    if (s.status === 'open') { out.why = 'noscore'; return out; }
    if (s.status === 'fail') return out;
    if (run.line.some(ev => ev.k === 'ball' && ev.b === YELLOW)) { out.why = 'yellow'; return out; }
    if (m.gap) {
      const [a, b] = gapEnds(m);
      if (!(run.trail.length > 1 && cross(run.trail[0], run.trail[1], a, b))) { out.why = 'gap'; return out; }
    }
    if (goal.gather) {
      const p = [run.finals[0], run.finals[1], run.finals[2]];
      out.spread = Math.max(Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y), Math.hypot(p[0].x - p[2].x, p[0].y - p[2].y), Math.hypot(p[1].x - p[2].x, p[1].y - p[2].y));
      if (out.spread > goal.gather) { out.why = 'gather'; return out; }
    }
    out.ok = true; out.why = '';
    return out;
  }
  const ballName = i => ['흰공', '적구 ①', '적구 ②', '노란공'][i];
  const railName = r => ({ top: '위쪽 장쿠션', bottom: '아래쪽 장쿠션', left: '왼쪽 단쿠션', right: '오른쪽 단쿠션' })[r];
  function gapText(m) { return typeof m.gap[1] === 'number' ? `${ballName(m.gap[0])}과 ${ballName(m.gap[1])} 사이` : `${ballName(m.gap[0])}과 ${railName(m.gap[1])} 사이`; }
  /* Goal in words: [short, full]. */
  function describe(m) {
    const tail = ' 노란공을 맞히면 실패입니다.';
    switch (m.cat) {
      case 'direct': return ['쿠션 없이 적구 → 적구', '쿠션을 거치지 않고 적구 두 개를 차례로 맞히세요.' + tail];
      case 'c1': return ['적구 → 쿠션 1회 → 적구', '적구 하나를 맞힌 뒤 쿠션을 정확히 1회 거쳐 나머지 적구를 맞히세요.' + tail];
      case 'c2': return ['적구 → 쿠션 2회 → 적구', '적구 하나를 맞힌 뒤 쿠션을 정확히 2회 거쳐 나머지 적구를 맞히세요.' + tail];
      case 'kiss': return ['쿠션 1회 먼저 → 적구 → 적구', '쿠션을 먼저 1회 맞힌 뒤 적구 두 개를 맞히세요. 두 적구 사이 쿠션은 1회까지 됩니다.' + tail];
      case 'bank': return ['쿠션 2~3회 먼저 → 적구 두 개', '쿠션을 2~3회 먼저 맞힌 뒤 적구 두 개를 맞히세요.' + tail];
      case 'gather': return [`득점 + 세 공 ${m.goal.gather}mm 안에 모으기`, `쿠션보다 적구를 먼저 맞혀 득점하고, 모두 멈췄을 때 흰공과 두 적구의 중심 간격이 모두 ${m.goal.gather}mm 이내가 되게 하세요.` + tail];
      case 'gap': return [`${gapText(m)} 틈 통과 → 득점`, `${gapText(m)} 틈(여유 ${Math.round(gapWidth(m) - D)}mm)을 건드리지 않고 지나간 뒤 적구 두 개를 맞히세요.` + tail];
      case 'back': return ['적구 → 가까운 장쿠션부터 장·단·장 → 적구', '첫 적구를 맞힌 뒤, 그 적구에서 가까운 장쿠션부터 장-단-장 순서로 쿠션을 3회 이상 돌려 나머지 적구를 맞히세요.' + tail];
      case 'front': return ['적구 → 먼 장쿠션부터 장·단·장 → 적구', '첫 적구를 맞힌 뒤, 그 적구에서 먼 쪽 장쿠션부터 장-단-장 순서로 쿠션을 3회 이상 돌려 나머지 적구를 맞히세요.' + tail];
      case 'side': return ['적구 → 단·장 쿠션부터 3쿠션 → 적구', '첫 적구를 맞힌 뒤 단쿠션-장쿠션 순서로 시작해 쿠션을 3회 이상 거쳐 나머지 적구를 맞히세요.' + tail];
      case 'big': return ['적구 → 쿠션 4회 이상 → 적구', '첫 적구를 맞힌 뒤 쿠션을 4회 이상 크게 돌려 나머지 적구를 맞히세요.' + tail];
      case 'cross': return ['적구 → 장·장·장 횡단 → 적구', '첫 적구를 맞힌 뒤 위아래 장쿠션만 3회 이상 오가며 나머지 적구를 맞히세요.' + tail];
    }
    return ['', ''];
  }
  function reason(m, v) {
    const g = m.goal, order = v.rails.map(kindOf).join('-') || '없음';
    switch (v.why) {
      case 'yellow': return '노란공을 맞혔습니다.';
      case 'noscore': return '적구 두 개를 모두 맞히지 못했습니다.';
      case 'pre': return `첫 적구 전 쿠션 ${v.pre}회 · 조건은 ${g.pre[0] === g.pre[1] ? g.pre[0] + '회' : g.pre[0] + '~' + g.pre[1] + '회'}입니다.`;
      case 'mid': return `두 적구 사이 쿠션 ${v.mid}회 · 조건은 ${g.mid[0] === g.mid[1] ? g.mid[0] + '회' : g.mid[0] + '~' + g.mid[1] + '회'}입니다.`;
      case 'pattern': return `쿠션 순서 ${order} · 조건은 ${g.pattern.join('-')}입니다.`;
      case 'firstRail': return `첫 쿠션이 ${g.firstRail === 'near' ? '먼' : '가까운'} 쪽 장쿠션이었습니다.`;
      case 'gap': return '틈을 통과하지 않았습니다.';
      case 'gather': return `득점했지만 세 공 간격이 ${Math.round(v.spread)}mm · 조건은 ${g.gather}mm 이내입니다.`;
    }
    return '';
  }
  return { CATS, timeline, scan, judge, describe, reason, gapEnds, gapWidth, kindOf, railOf, W, H, R, D };
})();
if (typeof module !== 'undefined') module.exports = MissionCore;
