# Cuts one recording that holds several spoken lines into one clip per line, by the silences between them.
# usage: python3 sound/voice_cut.py <recording> <id,id,...>  [--join 8+9]  [--from N --to M]
# Each clip is trimmed, levelled to the same loudness and written to src/voice/clips/<id>.mp3 (32 kHz mono).
import numpy as np, wave, subprocess, sys, pathlib, tempfile, json
ROOT = pathlib.Path(__file__).resolve().parent.parent
def load(path):
    tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(path), '-ac', '1', '-ar', '44100', tmp], check=True)
    w = wave.open(tmp); sr = w.getframerate(); return np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(float) / 32768, sr
def segments(y, sr, gap_ms=400, floor_db=-45, min_ms=80):
    hop = int(sr * 0.01); n = len(y) // hop; db = 20 * np.log10(np.array([np.sqrt(np.mean(y[i * hop:(i + 1) * hop] ** 2)) for i in range(n)]) + 1e-9); on = db > floor_db; gap = gap_ms // 10; out = []; i = 0
    while i < n:
        if on[i]:
            j = i
            while j < n and (on[j] or on[j:j + gap].any()): j += 1
            if (j - i) * 10 >= min_ms: out.append((i * hop, j * hop))
            i = j
        else: i += 1
    return out
def clip(y, sr, a, b):
    a = max(0, a - int(sr * 0.04)); b = min(len(y), b + int(sr * 0.09)); x = y[a:b].copy(); fi, fo = int(sr * 0.005), int(sr * 0.03); x[:fi] *= np.linspace(0, 1, fi); x[-fo:] *= np.linspace(1, 0, fo)
    hop = int(sr * 0.02); e = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2)) for i in range(0, len(x) - hop, hop)]); act = e[e > e.max() * 0.1]; rms = np.sqrt(np.mean(act ** 2))
    g = 10 ** (-19 / 20) / rms; g = min(g, 0.92 / np.abs(x).max()); return x * g
def save_mp3(x, sr, path):
    tmp = tempfile.NamedTemporaryFile(suffix='.wav', delete=False).name; w = wave.open(tmp, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes()); w.close()
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-ac', '1', '-ar', '32000', '-c:a', 'libmp3lame', '-b:a', '56k', str(path)], check=True)
if __name__ == '__main__':
    rec, ids = sys.argv[1], sys.argv[2].split(','); args = sys.argv[3:]; y, sr = load(rec); segs = segments(y, sr)
    joins = [tuple(int(v) for v in args[i + 1].split('+')) for i, a in enumerate(args) if a == '--join']
    for j in sorted(joins, reverse=True): segs[j[0] - 1:j[-1]] = [(segs[j[0] - 1][0], segs[j[-1] - 1][1])]
    lo = int(args[args.index('--from') + 1]) if '--from' in args else 1; hi = int(args[args.index('--to') + 1]) if '--to' in args else len(segs); use = segs[lo - 1:hi]
    out = pathlib.Path(args[args.index('--out') + 1]) if '--out' in args else ROOT / 'src' / 'voice' / 'clips'; out.mkdir(parents=True, exist_ok=True)
    assert len(use) == len(ids), f'{len(use)} pieces for {len(ids)} lines'
    for (a, b), name in zip(use, ids):
        x = clip(y, sr, a, b); save_mp3(x, sr, out / f'{name}.mp3'); print(f'{name:10s} {a / sr:6.2f}-{b / sr:6.2f}  {(b - a) / sr:.2f}s  peak {np.abs(x).max():.2f}  {(out / (name + ".mp3")).stat().st_size} B')
