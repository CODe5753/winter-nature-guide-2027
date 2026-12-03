# 오키나와 여행 화면

`oka.html`은 날짜와 숙박 방식을 비교하는 화면으로 시작한다. 390px에서는 목적지와 추천, 날짜, 숙박 비교를 순서대로 배치한다. 나하와 모토부는 금액, 운전, 숙소 이동, 장단점이 같은 높이에 오도록 맞춘다. 넓은 화면에서는 선택 기준을 왼쪽, 숙박 비교를 오른쪽에 둔다. 화면 하단에서 정확한 가격과 산식, 항공편 조회일, 달력과 출처를 펼쳐 볼 수 있다.

일차 화면은 앞부분에 출발 목표, 첫 목적지, 차량 소요 시간과 저장된 일정 기준 Google 지도 링크를 배치한다. 일차 탭 아래에는 선택한 일정 한 건의 지도와 시간표가 이어진다. 관광일은 큰 지도를, 도착일과 귀국일은 펼쳐 보는 작은 지도를 사용한다. 가까운 핀은 정차 지점별 확대 버튼으로 확인할 수 있다. OSM 타일이 오지 않아도 OSRM 경로, 방문 순서, 구간별 길찾기가 남는다.

## 구성 요소

| 이름 | 역할 |
| --- | --- |
| `DateChooser` | 날짜 후보와 박수, 연차, 온전히 쓰는 날. 선택 문구와 `aria-current`를 함께 제공 |
| `StayCompare`, `Metric` | 요약 가격, 운전과 숙소 이동을 비교. 원 단위 금액과 산식은 상세에 표시 |
| `DayNav`, `LegRow` | 일차 이동과 순서별 구간, 차량 거리와 시간, Google 지도 및 OSRM 링크 |
| `RouteMap` | 열린 일차만 지도 초기화. 공항 지도는 펼칠 때 초기화 |
| `EvidenceNote` | 항공, 월간 달력, 정확한 예산과 출처의 접기 및 펼치기 |

`travel-ui.css`는 아이보리 바탕, 짙은 녹색 본문, 녹색 강조와 옅은 녹색 선택 상태를 사용한다. 본문은 16px 이상, 기본 줄간격은 1.6이다. 숫자는 고정 폭이며 간격은 8/12/16/24/32/48px, 조작 영역은 최소 44px이다. 로컬 Open Props 1.7.16의 크기 토큰 다섯 개를 사용하며 12px 토큰은 프로젝트에서 정의한다. Lucide의 Calendar Days와 Map Pin만 인라인 SVG로 사용하고 텍스트 레이블을 붙였다. 사진은 출처와 라이선스를 확인한 경우에만 추가한다. [Open Props](https://open-props.style/) [Calendar Days](https://lucide.dev/icons/calendar-days) [Map Pin](https://lucide.dev/icons/map-pin)

## 로컬 실행과 근거

- `python3 render_oka.py`로 `oka.html`과 `travel-demo.html`을 생성한 뒤 HTTP로 제공한다. 예를 들어 `python3 -m http.server 8080 --bind 127.0.0.1`에서 `/oka.html`을 연다.
- `/oka.html?date=2027-02-25&stay=motobu&day=3`은 2월 모토부 3일차다. 이전 링크 `#F1-2`와 `#F1-2-d3`를 해석한다. JavaScript 또는 데이터 조회가 실패하면 정적 일정과 구간별 길찾기를 제공한다.
- `travel-demo.html`은 `trips.json`의 가오슝 후보 하나로 긴 제목, 단일 날짜, 선택과 키보드 초점을 확인한다. `?empty`와 `?failure`는 빈 결과와 불러오기 실패를 재현한다.
- Python 환경에 Playwright와 Pillow가 있으면 `python3 tests/travel_ui_test.py`를 실행한다. 기본 브라우저는 Chrome이며 제한된 macOS 러너의 경우 설치된 Playwright Chromium으로 `--channel='' --single-process`를 사용할 수 있다. 테스트는 로컬 파일을 브라우저 요청에 대응시켜 실행한다.
- `qa-evidence/`의 전후 화면과 비교 시트는 사용자 승인 대기 중인 참고 캡처다. 이전 화면은 리디자인 직전 Git 버전에서 가져왔다.
