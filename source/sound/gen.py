# Builds the three impact sounds from measured numbers (which frequencies are present, how fast each dies away,
# how the loudness moves in the first milliseconds). No recorded audio goes into the app: every sample here is
# computed from the tables below. Three slightly different takes of each so repeated hits do not sound stamped.
import numpy as np, json, base64, pathlib, sys
SR = 24000
rng = np.random.default_rng(20261209)
def t(ms): return np.arange(int(SR * ms / 1000)) / SR
def modes(parts, ms, phase='zero', jit=0.03):
    x = t(ms); y = np.zeros_like(x)
    for f, a, tau in parts:
        f2 = f * (1 + rng.uniform(-jit, jit)); a2 = a * rng.uniform(0.8, 1.2); ph = 0 if phase == 'zero' else rng.uniform(0, 2 * np.pi)
        y += a2 * np.exp(-x / (tau / 1000)) * np.cos(2 * np.pi * f2 * x + ph)
    return y
def band_noise(ms, lo, hi):
    n = int(SR * ms / 1000); S = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1 / SR)
    edge = lambda f0, w: 1 / (1 + np.exp(-(f - f0) / w)); S *= edge(lo, lo * 0.08) * (1 - edge(hi, hi * 0.08)); return np.fft.irfft(S, n)
def place(out, y, at_ms, gain=1.0):
    i = int(SR * at_ms / 1000); n = min(len(y), len(out) - i); out[i:i + n] += gain * y[:n]
def lowpass(y, hz):
    S = np.fft.rfft(y); f = np.fft.rfftfreq(len(y), 1 / SR); return np.fft.irfft(S / np.sqrt(1 + (f / hz) ** 4), len(y))
def fade(y, ms=4):
    n = int(SR * ms / 1000); y[-n:] *= np.linspace(1, 0, n); return y
def norm(y, peak=0.95): return y / np.abs(y).max() * peak

# ---- measured targets (from a reference clip of a real table): level per frequency band in dB, and how the
#      loudness moves over time. The sounds below are pulled toward these numbers; the samples themselves are computed.
EDGES = [160, 250, 320, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3200, 4000, 5000, 6300]
T_BALL = dict(db=[-51, -53, -60, -46, -35, -28, -24, -13, -3, 0, -1, -3, -15, -32, -37], step=1,
              env=[1.0, .96, .2, .09, .17, .25, .08, .07, .28, .29, .35, .38, .14, .07, .1, .06, .03, .05, .06, .08, .08, .08, .09, .11, .13, .25, .2, .15, .12, .11, .08, .06, .05, .04, .03, .02])
T_CUE = dict(db=[-29, -30, -25, -9, -2, 0, -3, 0, -6, -11, 0, -4, -4, -5, -10], step=1,
             env=[.75, .67, .77, 1.0, .3, .25, .31, .2, .09, .22, .19, .12, .15, .1, .05, .11, .09, .11, .12, .06, .05, .06, .04, .06, .06, .04, .06, .06, .06, .08, .05, .04, .03, .03, .02, .02])
T_WALL = dict(db=[-27, -11, 0, -7, -15, -22, -27, -36, -30, -38, -44, -44, -49, -52, -50], step=5,
              env=[.3, .7, .92, .85, .9, .75, .62, .6, .6, .52, .46, .4, .33, .27, .21, .16, .12, .09, .07, .05, .04, .03, .02, .015, .01])
# A firmer hit, and a hard one, from a second clip: the crack is the same millisecond, but the room answers for a quarter of a second.
T_BALL2 = dict(db=[-45, -46, -46, -45, -31, -21, -14, -6, 0, 0, -3, -10, -22, -21, -23], step=1,
               env=[1.0, .27, .09, .13, .08, .05, .04, .05, .03, .03, .07, .06, .04, .18, .1, .03, .05, .08, .04, .03, .05, .07, .04, .04, .04, .05, .03, .08, .07, .04, .04, .02, .05, .04, .05, .05, .06, .12, .14, .1],
               tstep=10, tail=[.14, .13, .11, .16, .12, .07, .09, .09, .06, .04, .04, .05, .05, .03, .03, .03, .02, .02, .02, .01, .01, .006])
# The hard hit was recorded squashed (its peak sits only a little above its own echo), so the echo is taken at 0.7 of what was measured.
T_BALL3 = dict(db=[-31, -31, -31, -26, -20, -16, -13, -9, -5, -1, 0, -7, -20, -32, -34], step=1,
               env=[1.0, .5, .36, .41, .15, .16, .26, .15, .36, .25, .18, .23, .18, .25, .21, .21, .1, .25, .2, .2, .2, .12, .13, .18, .28, .16, .26, .18, .2, .2, .2, .2, .2, .2, .2, .2, .2, .2, .2, .2],
               tstep=10, tail=[.31, .21, .33, .21, .29, .23, .2, .24, .16, .18, .1, .13, .11, .1, .065, .065, .05, .05, .05, .05, .04, .04, .03, .03, .02, .015, .01, .006])
def band_db(y):
    sp = np.abs(np.fft.rfft(y, 32768)) ** 2; fr = np.fft.rfftfreq(32768, 1 / SR)
    return np.array([10 * np.log10(sp[(fr >= a) & (fr < b)].sum() + 1e-20) for a, b in zip(EDGES[:-1], EDGES[1:])])
def pull(y, target, rounds=3):
    """Nudge y toward the measured band levels and loudness-over-time, keeping its own fine detail."""
    cent = np.sqrt(np.array(EDGES[:-1]) * np.array(EDGES[1:])); tdb = np.array(target['db'], float); step = int(SR * target['step'] / 1000); tenv = np.array(target['env'], float)
    for _ in range(rounds):
        cur = band_db(y); gain = np.clip((tdb - tdb.max()) - (cur - cur.max()), -36, 36)
        S = np.fft.rfft(y); f = np.fft.rfftfreq(len(y), 1 / SR); g = np.interp(np.log(np.maximum(f, 1)), np.log(cent), gain, left=gain[0] - 12, right=gain[-1] - 12); y = np.fft.irfft(S * 10 ** (g / 20), len(y))
        first = np.where(np.abs(y) > 0.2 * np.abs(y).max())[0][0]; n = min(len(tenv), (len(y) - first) // step)
        cur = np.array([np.abs(y[first + k * step:first + (k + 1) * step]).max() for k in range(n)]); cur = cur / cur.max()
        ratio = np.clip(tenv[:n] / np.maximum(cur, 1e-4), 0.05, 8); at = first + (np.arange(n) + 0.5) * step; peak = np.abs(y[first:first + n * step]).max(); end = ratio[-1] * 0.5
        if 'tail' in target:      # the long echo, in coarser steps, after the fine part
            ts = int(SR * target['tstep'] / 1000); t0 = first + n * step; m = min(len(target['tail']), (len(y) - t0) // ts)
            cur2 = np.array([np.abs(y[t0 + k * ts:t0 + (k + 1) * ts]).max() for k in range(m)]) / peak
            ratio = np.concatenate([ratio, np.clip(np.array(target['tail'][:m]) / np.maximum(cur2, 1e-4), 0.05, 8)]); at = np.concatenate([at, t0 + (np.arange(m) + 0.5) * ts]); end = ratio[-1]
        y = y * np.interp(np.arange(len(y)), at, ratio, left=ratio[0], right=end)
    return y

def ball():
    # a crack one to two milliseconds long between 1.2 and 2.6 kHz, with the table's faint echoes behind it
    click = modes([(1376, .72, 1.5), (1611, .95, 1.6), (1678, .95, 1.6), (1918, .97, 1.5), (2094, 1.0, 1.4), (2334, .46, 1.3), (2797, .59, 1.1), (1230, .6, 1.8)], 14)
    out = np.zeros(int(SR * 0.075)); place(out, click, 0.4)
    place(out, click, 5.2 + rng.uniform(-.3, .3), 0.2); place(out, click, 8.6 + rng.uniform(-.4, .4), -0.3); place(out, click, 10.6 + rng.uniform(-.4, .4), 0.36); place(out, click, 25.6 + rng.uniform(-1, 1), 0.24)
    tail = band_noise(70, 1000, 2600) * np.exp(-t(70) / 0.02); place(out, tail, 1.5, 0.08 * np.abs(out).max() / np.abs(tail).max())
    return norm(fade(pull(out, T_BALL)))
def ball_room(target, parts, echoes, ms, lo, hi, fill):
    # the same crack, then the hall: a few early returns and a dense wash in the crack's own band
    click = modes(parts, 14); out = np.zeros(int(SR * ms / 1000)); place(out, click, 0.4)
    for at, g, j in echoes: place(out, click, at + rng.uniform(-j, j), g * rng.choice([-1, 1]))
    n = ms - 6; wash = band_noise(n, lo, hi) * np.minimum(1, t(n) / 0.004); place(out, wash, 2.5, fill * np.abs(out).max() / np.abs(wash).max())
    return norm(fade(pull(out, target, rounds=4), 10))
def ball2():
    return ball_room(T_BALL2, [(1095, .7, 1.6), (1187, .6, 1.6), (1306, .45, 1.5), (1458, 1.0, 1.4), (1584, .9, 1.4), (1747, .4, 1.3), (1880, .85, 1.3), (1981, .35, 1.2), (2159, .4, 1.2), (2318, .5, 1.1), (2447, .4, 1.0), (4500, .06, .5)],
                     [(3.2, .13, .2), (10.5, .07, .4), (13.2, .18, .4), (27.5, .08, 1), (37.5, .13, 1)], 265, 1000, 2600, .1)
def ball3():
    return ball_room(T_BALL3, [(1053, .35, 1.8), (1270, .5, 1.7), (1400, .6, 1.6), (1675, .65, 1.5), (1799, .5, 1.5), (1982, 1.0, 1.4), (2103, .45, 1.3), (2208, .95, 1.3), (2332, .7, 1.2), (2506, .45, 1.1), (650, .12, 2.5)],
                     [(1.6, .4, .2), (3.1, .4, .3), (6.2, .25, .4), (8.3, .35, .4), (13.5, .22, .6), (24, .26, 1), (37, .2, 1)], 325, 900, 2700, .22)
def cue():
    # leather tip: a burst of three to four milliseconds, body around 650-1130 Hz with a second hump at 2-2.7 kHz
    body = modes([(653, 1.0, 5.6), (899, .53, 3.6), (1016, .64, 3.6), (1127, .75, 3.8), (2018, .4, 4.5), (2311, .83, 4.2), (2668, .45, 3.6), (3300, .4, 3.0), (4034, .4, 2.6), (470, .35, 6.5)], 45, phase='rand')
    hit = band_noise(45, 400, 5500) * np.exp(-t(45) / 0.004)
    out = np.zeros(int(SR * 0.075)); place(out, body, 0.3); place(out, hit, 0.3, 0.8 * np.abs(body).max() / np.abs(hit).max())
    return norm(fade(pull(out, T_CUE)))
def cushion():
    # rubber: a soft low knock around 320-400 Hz that swells for a few milliseconds and is gone in a tenth of a second
    x = t(150); knock = modes([(292, .55, 40), (322, .8, 45), (357, 1.0, 45), (389, 1.0, 40), (457, .25, 30), (260, .5, 45)], 150, phase='rand', jit=0.04)
    rumble = band_noise(150, 220, 520)
    out = np.zeros(int(SR * 0.16)); place(out, knock + 0.9 * rumble * np.abs(knock).max() / np.abs(rumble).max(), 0.3)
    return norm(fade(pull(out, T_WALL), 12), 0.9)
if __name__ == '__main__':
    root = pathlib.Path(__file__).resolve().parent.parent / 'src' / 'sfx'; root.mkdir(parents=True, exist_ok=True); pack = {}
    for name, fn in [('ball', ball), ('ball2', ball2), ('ball3', ball3), ('cue', cue), ('wall', cushion)]:
        pack[name] = []
        for k in range(3):
            y = (fn() * 32767).astype('<i2'); (root / f'{name}{k}.pcm').write_bytes(y.tobytes()); pack[name].append(base64.b64encode(y.tobytes()).decode())
    (root / 'sfx.json').write_text(json.dumps({'rate': SR, **pack}, separators=(',', ':')))
    print('written', {k: [len(base64.b64decode(v)) // 2 for v in vs] for k, vs in pack.items()}, 'json bytes', (root / 'sfx.json').stat().st_size)
