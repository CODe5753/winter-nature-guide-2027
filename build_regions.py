"""Build the destination index and generate the five guides from shared views."""
from render_oka import ROOT, load, write_destination

REGIONS = {
    'oka': ('오키나와', '일본', '해안 드라이브와 비세 마을 산책'),
    'cts': ('홋카이도', '일본', '시코쓰호 설경과 삿포로'),
    'khh': ('가오슝', '대만', '항구와 치진 해안 산책'),
    'pqc': ('푸꾸옥', '베트남', '섬 해변과 바닷가 휴식'),
    'hkt': ('푸껫', '태국', '팡아만과 섬 여행'),
    'sin': ('싱가포르', '싱가포르', '열대 정원과 저수지 숲길'),
}


def write_index():
    entries = ''.join(
        f'<a class="entry" href="{code}.html"><small>{country}</small><h2>{city}</h2>'
        f'<p>{description}</p><strong>날짜와 일정 보기 →</strong></a>'
        for code, (city, country, description) in REGIONS.items()
    )
    page = f'''<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>두 사람의 겨울 자연 여행</title>
  <link rel="stylesheet" href="travel-ui.css">
</head>
<body>
  <header class="site-header"><div class="site-header-inner">
    <a href="index.html">겨울 자연 여행</a><span>2027년 1월과 2월 / 인천 출발</span>
  </div></header>
  <main>
    <header class="page-intro"><small>인천 출발 / 성인 2명 / 연차 최대 3일</small>
      <h1>겨울 자연 여행</h1>
      <p>여행지를 고른 뒤 날짜와 숙소를 비교하세요. 여행 중에는 날마다 첫 이동과 길찾기를 바로 열 수 있습니다.</p>
    </header>
    <section class="destination-grid">{entries}</section>
    <p class="quiet">항공 목록 가격과 판매처 견적은 다릅니다. 조건을 확인하지 못한 일정은 후보 또는 참고용으로 구분합니다.</p>
  </main>
</body>
</html>
'''
    (ROOT / 'index.html').write_text(page, encoding='utf-8')


def main():
    for code in REGIONS:
        if code == 'oka':
            continue
        source = f'guides/{code}.json'
        guide = load(source)
        write_destination(code, source, f'{guide["city"]} | 날짜와 숙박 비교', guide['country'])
    write_index()


if __name__ == '__main__':
    main()
