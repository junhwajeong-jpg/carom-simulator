# Jun's Carom 모바일 — 소스 (mobile 3.8, build 3be8082d)

실행 주소: https://junhwajeong-jpg.github.io/carom-simulator/
저장소: https://github.com/junhwajeong-jpg/carom-simulator

이 `source/` 폴더가 소스이고, 실제 서비스 파일(index.html, sw.js, manifest, 아이콘)은 저장소 최상위에 있습니다.

`source/` 안에서 `python3 build/build.py` 를 실행하면 `dist/index.html` 이 만들어지며,
현재 서비스 중인 파일과 바이트 단위로 같습니다 (sha256 784a82fdb32081a8…).

## 폴더

| 폴더 | 내용 |
|---|---|
| `original/web-original.html` | 처음 주신 웹판. 물리 엔진(CaromPhysics)의 원본이며 빌드 때 여기서 그대로 꺼냅니다 |
| `src/app.template.html` | 모바일 앱의 화면(HTML/CSS)과 동작(JS). 엔진·미션이 들어갈 자리가 비어 있습니다 |
| `src/spin-engine.js` | 회전 물리(베타) 엔진 CaromSpinPhysics. 기본값(`DEFAULTS`), 1팁 크기(`TIP`), 최대 타구 속도(`MAX_SPEED`)가 여기 있습니다 |
| `calib/` | 회전 엔진 점검·보정 스크립트: `node calib/checks.cjs`(이론값), `node calib/calib.cjs`(바퀴 수·팁별 복귀 위치) |
| `src/mission-core.js` | 미션 유형 12가지의 판정 규칙과 안내 문구. 앱과 미션 탐색기가 같이 씁니다 |
| `missions/missions.json` | 미션 108개 (배치, 목표, 정답 예시, 성공 각도 폭) |
| `missions/gen.cjs` | 미션 후보 탐색기 (Node). 무회전 엔진으로 배치를 전수 탐색합니다 |
| `missions/select.py` | 후보에서 과정별(150/200/300) 미션을 고르는 스크립트 |
| `build/build.py` | 빌드 스크립트 |
| (저장소 최상위) | 배포 파일: index.html, sw.js, manifest.webmanifest, 아이콘 |
| `tests/` | 자동 시험 스크립트 (Playwright, Node). 경로는 작업 환경 기준이라 참고용입니다 |

## 고치는 곳

- 화면·조작·문구: `src/app.template.html`
- 미션 유형의 이름·판정 기준·설명: `src/mission-core.js` 의 `CATS`, `describe`, `reason`
- 미션 배치·정답: `missions/missions.json` (직접 고치면 정답 검증은 따로 해야 합니다)
- 오프라인·업데이트 동작: 저장소 최상위의 `sw.js`
- 클래식 물리 엔진: `original/web-original.html` 의 `<script id="physics-engine">` (웹판과 공유)
- 회전 물리 엔진과 보정값: `src/spin-engine.js`

고친 뒤 `python3 build/build.py` → 만들어진 `dist/index.html` 을 저장소 최상위의 `index.html` 로 올리면, 설치된 앱은 다음 실행 때 자동으로 새 버전을 받습니다.

## 미션을 다시 만들 때

```
python3 build/build.py                                  # build/engine.js 생성
node missions/gen.cjs 101 540 general missions/cand_a.jsonl   # 시드, 초, 종류(general|close|gap|gather), 출력
node missions/gen.cjs 303 150 gap     missions/cand_b.jsonl
node missions/gen.cjs 404 160 gather  missions/cand_b.jsonl
python3 missions/select.py 3                            # 유형·과정별 3개씩 선별 → missions.json
python3 build/build.py
```

탐색은 무작위 배치를 쓰므로 시간과 시드에 따라 결과가 달라집니다.

## 알아둘 점

- 클래식은 무회전 2D, 회전 물리(베타)는 당점에 따른 미끄럼·구름과 쿠션 마찰을 더한 모델이며 둘 다 240Hz 고정 계산입니다. 미션은 클래식으로 판정합니다.
- 회전 엔진 기본값은 문헌 범위 값을 기준 샷(최대 세기 1/3 두께 약 1.5바퀴·얇게 약 1.8바퀴, 장축 왕복 1팁당 약 0.7칸)에 맞춘 추정값입니다. 미리보기와 미션 판정은 같은 엔진을 그대로 돌려서 얻습니다.
- 진행 기록과 배치는 기기의 localStorage 에만 저장됩니다 (`jun-carom-mobile-v1`, `jun-carom-progress-v1`).
- 2.2: 회전 엔진은 공이 움직이기 시작해 `slideLimit`(기본 1070mm)을 지나면 구름 상태로 고정합니다(미끄러짐·밀림 없음, 좌우 회전 유지). 대결 모드 흐름 시험은 `tests/e2e4.py` 입니다.
- 3.8: 효과음은 Web Audio 로 합성(`SFX`, `sfx()`), 샷 재생 중에는 `shotSounds()` 가 물리 한 스텝마다 새 충돌 이벤트를 충돌 직전 속도로 크기를 정해 냄. 대사는 `speechSynthesis`(ko-KR 여성 음성 우선, `pickVoice`). 대사 목록은 `LINES`. `tests/e2e22.py` 추가(`sfxProbe` 로 각 효과음의 크기·길이도 확인).
- 3.7: `duel.mode`(two·three·team)와 인원수만큼의 `duel.p`. 3인은 `duel.cue` 가 차례마다 바뀌고 `rank` 로 순위, 2대2는 같은 팀 두 명이 점수를 공유. 온라인은 자리(`net.ids`) 기준이며 모든 폰이 방의 두 토픽(h·g)을 함께 구독(`tests/broker.py` 도 여러 토픽 구독 지원). 메시지 버전 5. `tests/e2e20.py`(한 기기) · `e2e21.py`(3~4대 온라인) 추가.
- 3.6: 조준 버튼은 `#aimL`/`#aimR`(왼쪽 레일, `aimHold`), 넓게 보기에서는 `#aimLw`/`#aimRw`. 대결 점수판 `#duelCards` 는 상단 띠의 칩. `layout()` 이 홈 화면 앱에서 html·body 높이를 화면 높이로 늘림. `tests/e2e19.py` 추가.
- 3.5: 모아치기 기준 추가. `ansTrial` 이 샷 뒤 수구·두 적구 사이의 가장 먼 간격(spread, mm)을 돌려주고, 길마다 그 값이 가장 작은 세기·당점·각도를 고름(조준 여유 1°를 약 6cm로 환산해 함께 고려).
- 3.4: 4구 정답은 쿠션 수 오름차순이 절대 기준(±0.05° 미만만 맨 뒤). 적구 방향 원뿔은 두께 80단계(먼 공일수록 각도 간격이 촘촘)로 탐색.
- 3.3: 정답 찾기를 4구/쿠션 두 종류로 나눔. 4구는 적구 방향 원뿔을 0.5° 간격·당점(중심·상·하 2팁)으로 먼저 훑고 쿠션 수 오름차순으로 추천. `tests/e2e18.py` 가 `e2e17.py` 를 대체.
- 3.2: 연습 정답 찾기(`solveAnswers`)는 회전 엔진으로 각도 1° 간격·세기 3단계를 모두 쳐 본 뒤 득점 구간의 가운데를 0.1° 단위로 다듬습니다. `tests/e2e17.py` 추가(보여준 답이 실제 샷에서 모두 득점되는지 확인).
- 3.1: `tests/e2e16.py`(대결 나가기 버튼) 추가.
- 3.0: `src/faces/` 에 `sleep.webp` 추가(모두 9장, 새 그림으로 교체). `tests/e2e15.py`(대사·20초 경고·5초 사이렌 카운트) 추가.
- 2.9: `tests/e2e14.py`(대결 중 각도 칸의 차례·남은 시간, 버전 표시) 추가.
- 2.8: `tests/e2e13.py`(샷 경로 숨김·대결 점수판 공 색) 추가.
- 2.7: 캐릭터 그림은 `src/faces/*.webp` 8장(idle·score·fail·smoke·win·hurry·stop 216px, winner 686px)이고 `build/build.py` 가 앱 파일 안에 넣습니다. `tests/e2e11.py`(캐릭터·게임 시간·턴 제한·3쿠션 규칙) · `e2e12.py`(온라인 턴 제한) 가 새로 생겼습니다. 온라인 메시지 버전은 4 입니다.
- 2.6: 3구 대결은 회전 엔진의 `off`(테이블에 없는 공) 표시를 씁니다(`src/spin-engine.js`). `tests/e2e9.py`(한 기기 대결 규칙·화면) · `e2e10.py`(온라인 3구) 가 새로 생겼고, 예전 `e2e4.py` 는 2.5까지의 규칙 기준이라 더 쓰지 않습니다. 온라인 메시지 버전은 3 입니다.
- 2.3~2.5: 온라인 대결은 앱 템플릿 안의 작은 MQTT 클라이언트로 공개 중계 서버(broker.emqx.io, 예비 broker.hivemq.com)에 붙습니다. `tests/broker.py` 는 시험용 최소 중계 서버이고, `tests/e2e5.py`(온라인 전체 흐름) · `e2e6.py`(잘못된 메시지 방어) · `e2e7.py`(수지별 예상 경로) · `e2e8.py`(화면 크기·넓게 보기) 가 이를 씁니다.
