# 파이오니어 드론 영상 제작 스크립트

**왜 있나요?** 멤버 주소가 추가되거나 바뀌었을 때 영상을 처음부터 새로 만들지 않고, 멤버 정보만 고쳐 다시 뽑기 위해서입니다.

## 멤버를 추가하거나 고치려면
`work/stops.json`만 고치면 됩니다. 한 사람이 한 칸입니다.

| 항목 | 뜻 |
|---|---|
| `n` / `title` | 이름 / 직함 |
| `job` | 전문분야 (화면에 가장 크게 나오는 글자) |
| `co` / `lines` | 회사명 / 설명 두 줄 |
| `addr` / `lat`, `lon` | 화면에 나올 주소 / 지도 좌표 |
| `x` | `1`이면 건물 위치가 정확함(건물을 빨간색으로 표시), `0`이면 근처 위치(원으로만 표시) |

새 장소는 `work/path.py`의 방문 순서(`sites`)에도 넣어야 합니다. 고친 뒤 Claude Code에 "drone-video 영상 다시 만들어줘"라고 하면 됩니다.

## 주소 없는 멤버 명단 넣기/빼기
`scene/opt.json`의 `list`를 `true`로 하면 마지막에 주소 없는 멤버 명단이 나오고, `false`(현재)면 주소가 있는 멤버만 나옵니다.

## 실행 순서 (`work/` 폴더에서)
준비: Python(numpy, scipy, shapely, pyarrow, opencv-python, mapbox-earcut, requests), Node + Playwright, ffmpeg.
`scene/`에 three.js(`three.module.js`, `three.core.js`), `fonts/Paperlogy-4Regular.woff2`→`p4.woff2`, `fonts/Paperlogy-7Bold.woff2`→`p7.woff2`, `pioneer/qr.png`, `pioneer/members.js`를 복사하고 `data/`, `frames/`, `comp/`, `test/` 폴더를 만듭니다.

1. 지도 받기: `ov.py b ../data/b.parquet` (같은 방식으로 `r`, `p`, `w`), `tiles.py`
2. 장면 만들기: `floors.py` → `prep_t.py` → `prep_b.py` → `water.py` → `path.py`
3. 화면 뽑기: `node serve.js 8802 ../frames`를 켜 두고 `node render.js 8802 0 1 ../frames`
4. 자막 합성: `node serve.js 8803 ../comp`를 켜 두고 `node follow.js 8803 0 1`
5. 인코딩: `bash enc.sh 0 600 1200 …` (600프레임씩 `seg/`에 1080p·720p 조각 생성)
6. 음악과 합치기: `bgm.py` → ffmpeg concat으로 `seg/` 조각을 잇고 `work/bgm.wav`를 결합

`roads.py`는 도로명주소를 지도 좌표로 추정할 때 쓰는 보조 도구입니다.

## 출처 표시 (영상에서 지우면 안 됨)
위성사진 Esri, Maxar, Earthstar Geographics · 지도 © OpenStreetMap contributors, Overture Maps Foundation
