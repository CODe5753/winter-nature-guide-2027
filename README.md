# 겨울 자연 여행 가이드

Python 3과 Node.js가 필요합니다. 사이트를 생성한 뒤 로컬 서버에서 `index.html`을 엽니다.

```sh
python3 render_oka.py
python3 build_regions.py
python3 -m http.server 8080 --bind 127.0.0.1
```

여섯 여행지는 `travel-ui.js`와 `travel-ui.css`를 공유합니다. 오키나와는 `oka-assets/travel-data.json`, 다른 여행지는 `guides/<여행지>.json`을 읽습니다. 빌드는 같은 구성 요소로 날짜별 비교와 일차별 정적 화면도 만들며, JavaScript와 데이터 조회 없이 링크로 이동할 수 있습니다. 화면과 링크 규칙은 [DESIGN.md](DESIGN.md)를 참조합니다.

Playwright가 설치된 Python 환경에서 통합 검사를 실행합니다. URL을 생략하면 브라우저가 작업 디렉터리의 파일을 직접 요청합니다. 오키나와 전용 회귀 검사에는 Pillow도 필요합니다.

```sh
python3 tests/regions_check.py http://127.0.0.1:8080
python3 tests/travel_ui_test.py --evidence /tmp/winter-travel-evidence
```

두 테스트는 기본으로 Chrome을 사용합니다. 제한된 macOS 환경에서는 설치된 Playwright Chromium을 `--channel='' --single-process`로 실행할 수 있습니다.
