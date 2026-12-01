import json, collections, sys, math
PER = int(sys.argv[1]) if len(sys.argv) > 1 else 3
rows = []
for f in ['cand_a.jsonl', 'cand_b.jsonl']:
    for l in open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), f)):
        l = l.strip()
        if l: rows.append(json.loads(l))
order = ['direct','c1','c2','kiss','bank','gather','gap','back','front','side','big','cross']
by = collections.defaultdict(list)
for r in rows:
    key = r['cat'] + (str(r['goal']['gather']) if r['cat'] == 'gather' else '')
    by[key].append(r)
FLOOR = 0.08
used = set(); out = []; report = []
def take(pool, idxs, course, cat, goal_over=None):
    got = []
    for i in idxs:
        j = i
        while j < len(pool) and json.dumps(pool[j]['balls']) in used: j += 1
        if j >= len(pool):
            j = i
            while j >= 0 and json.dumps(pool[j]['balls']) in used: j -= 1
        if j < 0 or j >= len(pool): continue
        r = pool[j]; used.add(json.dumps(r['balls'])); got.append(r)
    got.sort(key=lambda r: -r['measure'])
    for n, r in enumerate(got, 1):
        m = {'id': f'{course}-{cat}-{n}', 'course': course, 'cat': cat, 'no': n, 'balls': r['balls'], 'goal': r['goal'], 'sol': r['sol'], 'win': r['win'], 'measure': r['measure']}
        if r.get('gap'): m['gap'] = r['gap']
        out.append(m)
    report.append((course, cat, [r['measure'] for r in got]))
for cat in order:
    if cat == 'gather':
        for course, thr in ((150, 520), (200, 420), (300, 320)):
            pool = sorted([r for r in by['gather' + str(thr)] if r['measure'] >= 0.12], key=lambda r: -r['measure'])
            # easy = widest window at the loose limit; harder courses = tighter limit and narrower window
            start = {150: 0, 200: int(len(pool) * .4), 300: int(len(pool) * .7)}[course]
            take(pool, [start + k for k in range(PER)], course, cat)
        continue
    pool = sorted([r for r in by[cat] if r['measure'] >= FLOOR], key=lambda r: -r['measure'])
    n = len(pool)
    if not n: report.append(('-', cat, 'NONE')); continue
    easy = list(range(PER))
    mid = [min(n - 1, int(n * .45) + k) for k in range(PER)]
    firm = [i for i, r in enumerate(pool) if r['measure'] >= 0.12]
    hard = [max(0, firm[-1] - k) for k in range(PER)] if firm else [max(0, n - 1 - k) for k in range(PER)]
    take(pool, easy, 150, cat); take(pool, mid, 200, cat); take(pool, hard, 300, cat)
out.sort(key=lambda m: (m['course'], order.index(m['cat']), m['no']))
json.dump(out, open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'missions.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('candidates', {k: len(v) for k, v in sorted(by.items())})
for r in report: print(r)
print('missions', len(out), 'bytes', len(json.dumps(out, ensure_ascii=False, separators=(',', ':'))))
