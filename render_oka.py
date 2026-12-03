"""Render the local Okinawa entry and the component demo from checked-in JSON."""
from datetime import date
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(filename):
    return json.loads((ROOT / filename).read_text(encoding='utf-8'))


def money(amount):
    return f'{amount:,}원'


def link(label, href):
    return f'<a href="{escape(href, quote=True)}">{escape(label)}</a>'


def flight_text(item, airport):
    flight = item['flight']
    out, back = flight['out'], flight['back']
    return (
        f'<p>{escape(item["start"])} 인천 {out[0]} 출발, {airport} {out[1]} 도착<br>'
        f'{escape(item["end"])} {airport} {back[0]} 출발, 인천 {back[1]} 도착</p>'
        f'<p>2인 왕복 {money(flight["fare"])}. 조회일 {escape(flight["seen"])}. {escape(flight["bag"])}</p>'
        + link('같은 날짜 Google 항공편 조회', flight['url'])
    )


def fallback_oka(data):
    plans = []
    plan_links = []
    for item in data['dates']:
        start = date.fromisoformat(item['start'])
        end = date.fromisoformat(item['end'])
        date_label = f'{start.month}월 {start.day}~{end.day}일'
        for stay in item['stays']:
            title = f'{date_label} {stay["name"]} 숙박'
            plan_links.append(link(title, '#' + stay['legacy']))
            articles = []
            day_links = []
            for i, day in enumerate(stay['days'], 1):
                day_id = f'{stay["legacy"]}-d{i}'
                day_title = f'{i}일차'
                day_links.append(link(day_title, '#' + day_id))
                legs = []
                for j, key in enumerate(day['legs']):
                    origin, destination = (data['stops'][stop][0] for stop in day['stops'][j:j + 2])
                    segment = data['legs'][key]
                    legs.append(
                        f'<li>{escape(origin)}에서 {escape(destination)}까지, 차량 {segment["min"]}분 '
                        f'/ {segment["km"]:.1f}km<br>{link("Google 지도 길찾기", day["google"][j])}</li>'
                    )
                articles.append(
                    f'<article id="{day_id}"><h3>{day_title} / {day["date"]}</h3>'
                    f'<p>{escape(day["notes"])}</p><ol>{"".join(legs)}</ol>'
                    + ''.join('<p><strong>'+escape(v['time']+' / '+v['title'])+'</strong><br>'+escape(v['text'])+(' '+link('도보 길찾기',v['walk']) if v['walk'] else '')+'</p>' for v in day.get('localProgram', []))+'</article>'
                )
            low, high = (
                item['flight']['fare'] + sum(part['range'][i] for part in stay['costs'])
                for i in range(2)
            )
            plans.append(
                f'<section id="{stay["legacy"]}"><h2>{title}</h2><p>2인 예상 {low:,}~{money(high)}.</p>'
                f'<p>{escape(stay["description"])}</p>'
                f'<p>연차 {len(item["leave"])}일 / 온전히 쓰는 날 {(end - start).days - 1}일</p>'
                f'<nav aria-label="{title} 일차">{"".join(day_links)}</nav>{"".join(articles)}</section>'
            )
    flights = ''.join(flight_text(item, '나하') for item in data['dates'])
    sources = ''.join(f'<li>{link(source["label"], source["url"])}</li>' for source in data['sources'])
    return (
        '<h1>오키나와</h1><p>나하 연박과 모토부 숙박을 비교해 보세요.</p>'
        f'<nav aria-label="숙박 방식">{"".join(plan_links)}</nav>{"".join(plans)}'
        f'<details class="evidence"><summary>항공편과 출처</summary>{flights}<ul>{sources}</ul></details>'
    )


def fallback_demo(trip):
    days = ''.join(f'<li>{escape(day)}</li>' for day in trip['days'])
    return (
        f'<h1>{escape(trip["city"])} 항구와 치진을 천천히 걷는 겨울 여행</h1>'
        f'<p>{escape(trip["why"])}</p><p>{escape(trip["stay"])}</p>'
        f'{flight_text({**trip, "flight": trip}, trip["city"])}<ol>{days}</ol>'
    )


def page(title, subtitle, fallback, demo=False):
    map_assets = '' if demo else (
        '<link rel="stylesheet" href="oka-assets/leaflet.css">\n'
        '  <script defer src="oka-assets/leaflet.js"></script>\n  '
    )
    demo_links = '' if not demo else (
        '    <nav class="demo-links" aria-label="컴포넌트 상태">'
        '<a href="travel-demo.html">기본</a> <a href="?empty">빈 결과</a> '
        '<a href="?failure">불러오기 실패</a></nav>\n'
    )
    return f'''<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  {map_assets}<link rel="stylesheet" href="travel-ui.css">
  <script defer src="travel-ui.js"></script>
</head>
<body data-demo="{str(demo).lower()}">
  <header class="site-header"><div class="site-header-inner">
    <a href="index.html">겨울 여행 비교</a><span>{subtitle}</span>
  </div></header>
  <main id="top">
{demo_links}    <div id="travel-app" hidden></div>
    <div id="travel-fallback" class="fallback">
      <p id="travel-error" class="empty" role="status" hidden>비교 화면을 불러오지 못했어요. 아래에서 항공편과 일정을 볼 수 있어요.</p>
      {fallback}
    </div>
  </main>
  <footer class="site-footer">2027년 겨울 여행 / 성인 2명 기준</footer>
</body>
</html>
'''


def main():
    data = load('oka-assets/travel-data.json')
    trip = next(item for item in load('trips.json') if item['airport'] == 'KHH')
    (ROOT / 'oka.html').write_text(
        page('오키나와 | 날짜와 숙박 비교', '인천 ↔ 나하', fallback_oka(data)),
        encoding='utf-8',
    )
    (ROOT / 'travel-demo.html').write_text(
        page('가오슝 | 여행 컴포넌트 데모', '컴포넌트 데모', fallback_demo(trip), demo=True),
        encoding='utf-8',
    )


if __name__ == '__main__':
    main()
