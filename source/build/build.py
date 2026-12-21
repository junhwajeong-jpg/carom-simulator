"""Jun's Carom 모바일 빌드.

사용법:  python3 build/build.py
  original/web-original.html 의 물리 엔진(<script id="physics-engine">)을 한 글자도 바꾸지 않고 꺼내
  src/app.template.html 에 끼워 넣고, 미션 규칙(src/mission-core.js)과 미션 데이터(missions/missions.json)를
  합치고 회전 물리 엔진(src/spin-engine.js)을 더해 dist/index.html 을 만듭니다. dist/ 의 나머지 파일(sw.js, manifest, 아이콘)은 그대로 둡니다.
"""
import re, sys, json, hashlib, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = (ROOT / 'original' / 'web-original.html').read_text(encoding='utf-8')
tpl = (ROOT / 'src' / 'app.template.html').read_text(encoding='utf-8')
engine = re.search(r'<script id="physics-engine">(.*?)</script>', src, re.S).group(1)
print('engine sha256', hashlib.sha256(engine.encode()).hexdigest())
assert tpl.count('/*__ENGINE__*/') == 1
base = tpl.replace('/*__ENGINE__*/', engine)
core = (ROOT / 'src' / 'mission-core.js').read_text(encoding='utf-8')
spin = (ROOT / 'src' / 'spin-engine.js').read_text(encoding='utf-8')            # 회전 물리(베타) 엔진
# 당구대 사진에서 공 위치를 읽는 모듈
assert base.count('/*__PHOTO_CORE__*/') == 1
base = base.replace('/*__PHOTO_CORE__*/', (ROOT / 'src' / 'photo-core.js').read_text(encoding='utf-8'))
assert base.count('/*__POOL_CORE__*/') == 1
base = base.replace('/*__POOL_CORE__*/', (ROOT / 'src' / 'pool-core.js').read_text(encoding='utf-8'))   # 포켓볼: 포켓 물리와 8볼 규칙
assert base.count('/*__POOL_UI__*/') == 1
base = base.replace('/*__POOL_UI__*/', (ROOT / 'src' / 'pool-ui.js').read_text(encoding='utf-8'))   # 포켓볼 화면
assert base.count('/*__SPIN_ENGINE__*/') == 1
base = base.replace('/*__SPIN_ENGINE__*/', spin)
missions = json.loads((ROOT / 'missions' / 'missions.json').read_text(encoding='utf-8'))
for m in missions: m.pop('win', None); m.pop('measure', None)      # 난이도 측정값은 앱에 싣지 않음
assert base.count('/*__MISSION_CORE__*/') == 1 and base.count('/*__MISSIONS__*/[]') == 1
base = base.replace('/*__MISSION_CORE__*/', core).replace('/*__MISSIONS__*/[]', json.dumps(missions, ensure_ascii=False, separators=(',', ':')))
# 캐릭터 표정 그림(src/faces/*.webp)을 파일 안에 그대로 넣습니다. 그림을 바꾸려면 같은 이름의 webp 로 교체합니다.
import base64
faces = {k: 'data:image/webp;base64,' + base64.b64encode((ROOT / 'src' / 'faces' / f'{k}.webp').read_bytes()).decode() for k in ['idle', 'score', 'fail', 'smoke', 'win', 'hurry', 'stop', 'sleep', 'winner']}
# 충돌 효과음(sound/gen.py 가 만든 src/sfx/sfx.json)을 파일 안에 넣습니다.
# 녹음한 도우미 대사(sound/voice_pack.py 가 만든 src/voice/voice.json). 없으면 폰의 음성으로 읽습니다.
voice_file = (ROOT / 'src' / 'voice' / 'voice.json')
assert base.count('/*__VOICE__*/{}') == 1
base = base.replace('/*__VOICE__*/{}', voice_file.read_text(encoding='utf-8') if voice_file.exists() else '{}')
# 추가 도우미: src/helpers/<id>/ 에 helper.json({"name": ...}), faces/<상황>.webp|png|jpg, lines.json, voice.json(sound/voice_pack.py <폴더> 로 만듦)
helpers = []
helpers_dir = (ROOT / 'src' / 'helpers')
if helpers_dir.exists():
    for d in sorted(q for q in helpers_dir.iterdir() if q.is_dir()):
        meta = json.loads((d / 'helper.json').read_text(encoding='utf-8')) if (d / 'helper.json').exists() else {}
        kinds = {'.webp': 'webp', '.png': 'png', '.jpg': 'jpeg', '.jpeg': 'jpeg'}
        pics = {f.stem: 'data:image/' + kinds[f.suffix.lower()] + ';base64,' + base64.b64encode(f.read_bytes()).decode() for f in sorted((d / 'faces').glob('*')) if f.suffix.lower() in kinds} if (d / 'faces').exists() else {}
        said = {}
        if (d / 'lines.json').exists():
            for e in json.loads((d / 'lines.json').read_text(encoding='utf-8')): said.setdefault(e['key'], []).append(e['t'])
        helpers.append({'id': d.name, 'name': meta.get('name', d.name), 'faces': pics, 'voice': json.loads((d / 'voice.json').read_text(encoding='utf-8')) if (d / 'voice.json').exists() else {}, 'lines': said, 'alias': meta.get('alias', {}), 'gather': bool(meta.get('gather'))})
assert base.count('/*__HELPERS__*/[]') == 1
base = base.replace('/*__HELPERS__*/[]', json.dumps(helpers, ensure_ascii=False, separators=(',', ':')))
assert base.count('/*__SFX__*/null') == 1
base = base.replace('/*__SFX__*/null', (ROOT / 'src' / 'sfx' / 'sfx.json').read_text())
assert base.count('/*__FACES__*/{}') == 1
base = base.replace('/*__FACES__*/{}', json.dumps(faces, separators=(',', ':')))
# 빌드 번호: 내용이 같으면 번호도 같습니다. 앱의 업데이트 확인이 이 번호를 비교합니다.
build_id = (sys.argv[1] if len(sys.argv) > 1 else '') or hashlib.sha256(base.encode()).hexdigest()[:8]
base = base.replace('__BUILD_ID__', build_id)
links = '<link rel="manifest" href="manifest.webmanifest">\n<link rel="apple-touch-icon" href="apple-touch-icon.png">\n<link rel="icon" type="image/png" href="icon-192.png">'
sw = "if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) navigator.serviceWorker.register('sw.js').catch(() => {});"
out = base.replace('<!--PWA_LINKS-->', links).replace('/*__SW__*/', sw).replace('/*__UPDATES__*/false', "('serviceWorker' in navigator)")
(ROOT / 'dist').mkdir(exist_ok=True)
(ROOT / 'dist' / 'index.html').write_text(out, encoding='utf-8')
(ROOT / 'build' / 'engine.js').write_text(engine, encoding='utf-8')   # 미션 탐색기(missions/gen.cjs)가 사용
print('missions', len(missions), '| build', build_id, '| dist/index.html', len(out.encode()), 'bytes', hashlib.sha256(out.encode()).hexdigest()[:16])
