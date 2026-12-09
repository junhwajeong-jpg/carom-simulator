# Packs the recorded lines (src/voice/clips/<id>.mp3, listed in src/voice/lines.json) into src/voice/voice.json for the build.
import json, base64, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent; V = ROOT / 'src' / 'voice'; out = {}; n = 0; size = 0
for e in json.loads((V / 'lines.json').read_text(encoding='utf-8')):
    f = V / 'clips' / f"{e['id']}.mp3"
    if not f.exists(): continue
    b = f.read_bytes(); out.setdefault(e['key'], []).append({'id': e['id'], 't': e['t'], 'a': base64.b64encode(b).decode()}); n += 1; size += len(b)
(V / 'voice.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'); print('lines', n, 'situations', len(out), 'mp3 bytes', size)
