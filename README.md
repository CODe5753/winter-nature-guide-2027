# 겨울 자연 여행 가이드

`python3 render_oka.py && python3 build_regions.py` 후 `python3 -m http.server 8080 --bind 127.0.0.1`로 실행한다. index.html은 여섯 여행지의 통합 진입점이다. 오키나와 자료는 oka-assets/travel-data.json, 다른 지역의 날짜·숙소·일자·근거는 guides/*.json에서 수정한다. 화면 규칙은 DESIGN.md 참조. `python3 tests/regions_check.py http://127.0.0.1:8080`으로 통합 경로를 검사한다.

