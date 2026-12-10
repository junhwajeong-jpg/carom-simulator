# Packs the recorded lines (clips/<id>.mp3, listed in lines.json) into voice.json for the build.
# usage: python3 sound/voice_pack.py            -> src/voice (the built-in helper)
#        python3 sound/voice_pack.py src/helpers/<id>   -> another helper
import json, base64, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent; V = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'src' / 'voice'; out = {}; n = 0; size = 0   # a folder of another helper may be given
for e in json.loads((V / 'lines.json').read_text(encoding='utf-8')):
    f = V / 'clips' / f"{e['id']}.mp3"
    if not f.exists(): continue
    b = f.read_bytes(); out.setdefault(e['key'], []).append({'id': e['id'], 't': e['t'], 'a': base64.b64encode(b).decode()}); n += 1; size += len(b)
(V / 'voice.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'); print('lines', n, 'situations', len(out), 'mp3 bytes', size)
