# Jun's Carom 모바일 — 소스 (mobile 4.7, build 791a1379)

실행 주소: https://junhwajeong-jpg.github.io/carom-simulator/
저장소: https://github.com/junhwajeong-jpg/carom-simulator

이 `source/` 폴더가 소스이고, 실제 서비스 파일(index.html, sw.js, manifest, 아이콘)은 저장소 최상위에 있습니다.

`source/` 안에서 `python3 build/build.py` 를 실행하면 `dist/index.html` 이 만들어지며,
함께 든 배포 파일(index.html)과 바이트 단위로 같습니다 (sha256 49b210cb7306fd81…).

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
- 4.7: 점수칸의 공 색 동그라미(`.rb`)에 이번 이닝 득점(`p.run`) — 중계 화면 방식. 조준 중 첫 공 두께(`prediction.thick` = 1 − 진행선과 적구 중심의 거리 ÷ 공 지름, `#thickOut`에 1~100%). 수구 속도 표시 삭제. 공 반발계수 기본값 0.65(`DEFAULTS`, 미션은 `MISSION_CFG` 0.96 유지, 예전 기본값으로 저장된 설정은 한 번만 옮김: 저장값 `dv: 2`). 턴 제한 기본 60초. 네온 회전 빛(`#neonSpin`: 회전하는 conic-gradient를 테두리 고리 모양 마스크로 보임, transform 애니메이션, 위치는 `measure()`). 대결 물리가 바뀌어 프로토콜 `PV = 7`
- 4.6: 이닝 칸에 이번 이닝 득점(`p.run`) 표시 — 넓은 화면 `N이닝 +k`, 좁은 화면은 둘째 줄 `+k Avg`. 온라인 규약은 4.5와 같음(`PV = 6`)
- 4.5: 당구대 네온 테두리(`#neonRim`, 필터 없이 겹친 선). 온돌(`heat`, `heatOn()`, `clothed()`): 끄면 천 계수 ×1.25(클래식 `friction`, 회전 `rollFriction`) — 엔진 변수 추가 없음, 미션은 항상 켬, 대결은 `duel.heat`(온라인은 방장 값). 초구는 하수(`lowSeats`), 동급만 가위바위보(`netLevel`). 턴 제한 `LIMITS` 마지막이 무제한(0). 온라인에서 상대 조준 전송 삭제(`aim` 메시지 없음, 관전 쪽은 큐·경로 숨김). 점수칸 이닝·Avg(`duelInning`, `duelAvg`). 프로필 사진(`picLoad`→96px JPEG base64 ≤6000자, `pq`/`pic` 메시지, `picSync`가 자리별 CSS 규칙 생성, 받은 값은 `picOk`로 검사). 프로토콜 `PV = 6`
- 4.3: 도우미 여러 명(`HELPERS`). 첫 도우미는 기존 그림·대사·음성(`src/faces`, `src/voice`), 추가 도우미는 `src/helpers/<id>/` 의 `helper.json`(`name`, `gather`, 한 그림을 여러 표정에 쓰는 `alias`), `faces/`, 선택 사항인 `lines.json`·`clips/`(→ `python3 sound/voice_pack.py src/helpers/<id>`). 그림을 누르면 `nextHelper()` 로 바뀌고 `jun-carom-helper-v1` 에 기억. 대사가 없는 상황은 일반 대사(실패·득점)로, 그것도 없으면 표정만. 녹음이 있는 도우미의 글자뿐인 대사는 말풍선만. 4구 정답의 모아치기(`gatherOn`)는 도우미의 `gather` 를 따르고, 쿠션 정답은 모아치기를 보지 않음(`solveAnswers` 의 `gather`). 사진: 카메라를 바로 여는 입력(`#photoCam`, `capture`)과 사진첩 입력(`#photoFile`)을 따로 둠 — 최신 안드로이드의 사진 선택 창에 카메라가 없는 경우가 있어서. 화면 늘리기는 iOS 홈 화면 앱(`navigator.standalone`)에서만 — 안드로이드 앱 모드에서 한쪽 끝이 시스템 바 밑으로 들어가던 문제. 시험 `tests/e2e25.py`
- 4.4: 도우미 그림을 누르면 심부름 메뉴(`#errand`, `errandOpen`). 사진 → 자동 배치 → 4구 정답(`photoFrom(id, true)`, 공 4개를 다 찾았을 때만 확인 화면 생략), 방금 사진 고치기(`photoReopen`), 초구 배치(`breakLayout` = `duelBreak`), 당구대 초구 자리 점. `src/photo-core.js`: 흰공 후보 보강(옅은 색 덩어리 `pale`, 흰공 위치 보정 `widened`, 추정 흰공 `guessed`). 추가 도우미의 음성은 없음
- 4.2: 당구대 사진대로 공 배치(연습 모드 배치 탭의 📷). 분석은 `src/photo-core.js`(`PhotoTable`, 화면과 무관한 순수 함수라 node 로 시험 가능)가 하고 사진은 폰 밖으로 나가지 않음. 순서: ① 사진에서 가장 많은 채도 높은 색을 천으로 보고 가장 큰 덩어리를 찾음(가장자리의 흐린 몇 픽셀까지 넓힘) ② 그 외곽선을 감싸는 사각형을 구하고 각 변을 외곽선 점들에 맞춘 직선으로 다시 잡음 → 천이 끝나는 네 모서리 ③ 이 사각형을 '경기면 + 쿠션 폭(`CUSHION`, 약 50mm)'의 직사각형으로 보고 원근을 폄 ④ 천 안에서 조명 색을 보정한 뒤 흰·노랑·빨강의 둥근 덩어리를 찾고, 공 크기에 맞는 것만 남김 ⑤ 쿠션 높이와 공 중심 높이 차(`LIFT`)만큼 카메라 위치 기준으로 보정. 짧은 쪽에서 찍었는지 긴 쪽에서 찍었는지는 공이 공 크기로 나오는 쪽으로 정함. 화면 쪽(`photoLoad`·`photoDraw`·`photoApply`)은 모서리 끌기·돋보기·반대 방향·적용만 담당. 시험: `tests/photo_unit.js`(견본 사진은 다른 사람이 찍힌 화면이라 넣지 않았고 없으면 건너뜀), `tests/e2e24.py`. 좁은 폰(가로 720 이하)에서 배치 막대가 넘치던 것도 줄임
- 4.1: 대사는 녹음된 20개로 확정(`LINES` = `src/voice/lines.json`, 17개 상황 모두 녹음 있음). 음성이 비지 않게: 소리 엔진이 `running` 이 아니면(`suspended`·iOS 의 `interrupted`) `wake()` 로 깨우고, 터치(`pointerdown`·`pointerup`·`touchend`·`click`·`keydown`)마다와 앱이 다시 앞으로 올 때 깨움. 대사를 낼 때 엔진이 자고 있으면 깨운 뒤 재생하고 0.7초 안에 안 깨어나면 브라우저 플레이어(`elPlay`), 그것도 안 되면 폰 음성(`tts`). 디코딩에 실패한 클립도 같은 순서로 대신 재생
- 4.0: 녹음한 도우미 대사. `src/voice/lines.json`(id·상황·대사)과 `src/voice/clips/<id>.mp3`를 `python3 sound/voice_pack.py` 가 `src/voice/voice.json` 으로 묶고 빌드가 `VOICE` 로 넣음. 녹음이 있는 상황은 녹음된 대사만 고르고(`line()`), 녹음이 없는 상황은 말풍선만 나옴(기계 음성과 섞지 않음). 녹음이 하나도 없으면 3.8처럼 폰 음성으로 읽음. 긴 녹음 하나를 대사별로 자르기: `sound/voice_ranges.py <녹음> src/voice/cuts/<묶음>.json` (구간은 초 단위). 새 상황 6개(`run`·`cush`·`kiss`·`slump`·`fin`·`last`)는 `duelApply` 가 남기는 `lastTurn` 을 보고 `duelFace` 가 고름. 온라인: 보고 있던 샷의 결과와 같은 상태가 다시 오면 표를 다시 그리지 않고(`netApplyState`), 샷을 보여 주는 중에 온 다음 상태는 샷이 끝난 뒤에 적용(`net.pend`). 시험 `tests/e2e23.py`
- 3.9: 큐·공·쿠션 소리는 `sound/gen.py` 가 계산해 만든 짧은 샘플(`src/sfx/sfx.json`, 24kHz, 종류마다 3개)을 재생(`take()`). 공 소리는 세기에 따라 약(`ball`)·중(`ball2`)·강(`ball3`) 세 가지. 샘플은 실제 당구대 소리를 잰 수치(대역별 크기, 시간에 따른 크기 변화)에 맞춰 계산한 것이며 녹음 파일은 들어 있지 않음. 샘플을 못 읽으면 3.8 합성음으로 대신함. 다시 만들기: `python3 sound/gen.py` 후 `python3 build/build.py`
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
