# Cuts named time ranges out of a recording into one clip per line (same trimming and levelling as voice_cut.py).
# usage: python3 sound/voice_ranges.py <recording> <spec.json>     spec: [{"id": "score_1", "a": 24.85, "b": 25.44}, ...] (seconds)
# Each clip gets a little air before and after, but never past the midpoint to the neighbouring line.
import json, sys, pathlib, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import voice_cut as vc
rec, spec = sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8')); y, sr = vc.load(rec); out = vc.ROOT / 'src' / 'voice' / 'clips'; out.mkdir(parents=True, exist_ok=True)
for i, e in enumerate(spec):
    lo = (spec[i - 1]['b'] + e['a']) / 2 if i else 0; hi = (e['b'] + spec[i + 1]['a']) / 2 if i + 1 < len(spec) else len(y) / sr
    a = max(lo, e['a'] - 0.07); b = min(hi, e['b'] + 0.2); x = vc.clip(y, sr, int(a * sr) + int(sr * 0.04), int(b * sr) - int(sr * 0.09)); vc.save_mp3(x, sr, out / f"{e['id']}.mp3")
    print(f"{e['id']:10s} {a:6.2f}-{b:6.2f}  {b - a:.2f}s  peak {np.abs(x).max():.2f}")
