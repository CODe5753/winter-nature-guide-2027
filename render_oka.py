"""Build Okinawa and the demo with the shared travel view renderer."""
from html import escape
import json
from pathlib import Path
import subprocess
from stay_budget import attach
from hotel_budget import hotels_for

ROOT = Path(__file__).resolve().parent


def load(filename):
    return json.loads((ROOT / filename).read_text(encoding='utf-8'))


def write_destination(code, source, title, subtitle):
    copy = load('guides/short-copy.json').get(code, {})
    if code != 'demo':
        copy['hotelPlans'] = hotels_for(code, load(source))
    if code not in ('oka', 'demo'):
        copy['budgets'] = attach(load(source), code)
    fallback = subprocess.check_output(
        ['node', '-e', '''
const [code, source] = process.argv.slice(1);
const raw = JSON.parse(require('node:fs').readFileSync(source, 'utf8'));
raw.uiCopy = JSON.parse(process.argv[3]);
process.stdout.write(require('./travel-ui.js').renderStatic(raw, code));
''', code, source, json.dumps(copy)],
        cwd=ROOT, text=True, encoding='utf-8',
    )
    demo = code == 'demo'
    map_assets = '' if demo else (
        '<link rel="stylesheet" href="oka-assets/leaflet.css">\n'
        '  <script defer src="oka-assets/leaflet.js"></script>\n  '
    )
    demo_links = '' if not demo else (
        '    <nav class="demo-links" aria-label="컴포넌트 상태">'
        '<a href="travel-demo.html">기본</a> <a href="?empty">빈 결과</a> '
        '<a href="?failure">불러오기 실패</a></nav>\n'
    )
    page = f'''<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  {map_assets}<link rel="stylesheet" href="travel-ui.css">
  <script defer src="travel-ui.js"></script>
</head>
<body data-destination="{escape(code)}" data-source="{escape(source)}" data-copy="{escape(json.dumps(copy, ensure_ascii=False))}" data-demo="{str(demo).lower()}">
  <header class="site-header"><div class="site-header-inner">
    <a href="index.html">겨울 여행 비교</a><span>{escape(subtitle)}</span>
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
    page = '\n'.join(line.rstrip() for line in page.splitlines()) + '\n'
    filename = 'travel-demo.html' if demo else f'{code}.html'
    (ROOT / filename).write_text(page, encoding='utf-8')


def main():
    write_destination('oka', 'oka-assets/travel-data.json', '오키나와 | 날짜와 숙박 비교', '인천 ↔ 나하')
    write_destination('demo', 'trips.json', '가오슝 | 여행 컴포넌트 데모', '컴포넌트 데모')


if __name__ == '__main__':
    main()
