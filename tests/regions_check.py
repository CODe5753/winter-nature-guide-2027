"""Exercise the shared comparison and day views against every guide's source."""
import argparse
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import urlencode, urlparse

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DESTINATIONS = ('oka', 'cts', 'khh', 'pqc', 'hkt', 'sin')
TILES = 'https://tile.openstreetmap.org/**'
LOCAL = 'https://travel.test'
COMPARE_COMPONENTS = (
    '.compare-view > .recommendation',
    '.compare-view > .date-chooser > .date-options',
    '.compare-view > .stay-comparison > .stay-grid',
    '.compare-view > .condition-box',
    '.compare-view > .evidence-section',
)
DAY_COMPONENTS = (
    '.day-view > .day-nav',
    '.day-view > .departure-card',
    '.day-layout .map-content > .route-map',
    '.day-layout .map-content > .route-key',
    '.day-layout .timeline',
    '.day-layout .legs > ol',
)


def source_path(code):
    return 'oka-assets/travel-data.json' if code == 'oka' else f'guides/{code}.json'


def serve_files(route):
    path = (ROOT / urlparse(route.request.url).path.lstrip('/')).resolve()
    if path.is_relative_to(ROOT) and path.is_file():
        kind = mimetypes.guess_type(path)[0] or 'application/octet-stream'
        route.fulfill(status=200, content_type=kind, path=path)
    else:
        route.fulfill(status=404, body='Not found')


def browser_page(browser, base, **options):
    context = browser.new_context(viewport={'width': 390, 'height': 844}, **options)
    if base == LOCAL:
        context.route(base + '/**', serve_files)
    context.route(TILES, lambda route: route.abort())
    return context.new_page()


def go(page, base, path):
    response = page.goto(f'{base}/{path}', wait_until='domcontentloaded')
    if response:
        assert response.ok, response.status


def hrefs(locator):
    return locator.evaluate_all('(links) => links.map(link => link.getAttribute("href"))')


def components(root, selectors):
    for selector in selectors:
        expect(root.locator(selector)).to_have_count(1)


def no_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth === innerWidth'), page.url


def day_anchor(code, stay, date_index, stay_index, day):
    if code == 'oka':
        return f'{stay["legacy"]}-d{day}'
    return f'date-{date_index}-stay-{stay_index}-day-{day}'


def day_content(app, data, code, day, current):
    components(app, DAY_COMPONENTS)
    expect(app.locator(f'#nav-{current}')).to_have_attribute('aria-current', 'step')
    expect(app.locator('.leg')).to_have_count(len(day['legs']))
    directions = day['google'] if code == 'oka' else [leg['url'] for leg in day['legs']]
    assert hrefs(app.locator('.leg a.google-leg')) == directions
    assert app.locator('.departure-card a').get_attribute('href') == directions[0]
    map_names = (data['stopLabels'][stop] for stop in day['stops']) if code == 'oka' else (
        pin['name'] for pin in day['pins']
    )
    assert app.locator('.route-key li').all_text_contents() == [
        f'{i}{name}' for i, name in enumerate(map_names, 1)
    ]
    if code == 'oka':
        assert hrefs(app.locator('.leg a.osrm-source')) == [data['legs'][key]['source'] for key in day['legs']]
        for row in day.get('localProgram', []):
            expect(app.locator('.timeline')).to_contain_text(row['text'])
        expect(app.locator('.day-view .evidence-body').last).to_contain_text(day['notes'])
    else:
        expect(app.locator('h1')).to_have_text(day['title'])
        expect(app.locator('.departure-card')).to_contain_text(day['target'])
        expect(app.locator('.departure-card')).to_contain_text(day['first'])
        expect(app.locator('.timeline li')).to_have_count(len(day['timeline']))
        for row, item in zip(app.locator('.timeline li').all(), day['timeline']):
            expect(row).to_contain_text(item['time'])
            expect(row).to_contain_text(item['title'])
            expect(row).to_contain_text(item['note'])
        for row, leg in zip(app.locator('.leg').all(), day['legs']):
            for key in ('from', 'to', 'mode', 'time'):
                expect(row).to_contain_text(leg[key])
        expect(app.locator('.day-view .evidence-body').last).to_contain_text(day['alternative'])


def comparison_content(app, data, code, date, date_id):
    components(app, COMPARE_COMPONENTS)
    expect(app.locator('.date-option')).to_have_count(len(data['dates']))
    expect(app.locator(f'#date-{date_id}')).to_have_attribute('aria-current', 'date')
    expect(app.locator('.stay-card')).to_have_count(len(date['stays']))
    sources = app.locator('.evidence-section .evidence').last.locator('a')
    assert hrefs(sources) == [item['url'] for item in data['sources']]
    flight = app.locator('.evidence-section .evidence').filter(has_text='항공편 시간과 표시가')
    flight.locator('summary').click()
    if code == 'oka':
        expect(flight).to_contain_text(f'{date["flight"]["fare"]:,}원')
        for time in date['flight']['out'] + date['flight']['back']:
            expect(flight).to_contain_text(time)
        assert flight.locator('a').get_attribute('href') == date['flight']['url']
    else:
        expect(app.locator('.date-option[aria-current] strong')).to_have_text(date['label'])
        expect(app.locator('.fare-display')).to_have_text(date['fare'])
        expect(flight).to_contain_text(date['flight'])
        expect(flight).to_contain_text(date['evidence'])
        assert flight.locator('a').get_attribute('href') == date['source']
        expect(app.locator('.recommendation')).to_contain_text(data['recommendation'])
        for card, stay in zip(app.locator('.stay-card').all(), date['stays']):
            expect(card.locator('h3')).to_have_text(stay['name'])
            expect(card.locator('.metric').last).to_contain_text(f'{stay["moves"]}회')
            for summary in card.locator('summary').all():
                summary.click()
            for key in ('cost', 'transport', 'tradeoff'):
                expect(card).to_contain_text(stay[key])


def guide_checks(page, base, code, data):
    go(page, base, f'{code}.html')
    app = page.locator('#travel-app')
    expect(app).to_be_visible()
    assert hrefs(page.locator('link[rel="stylesheet"]')) == ['oka-assets/leaflet.css', 'travel-ui.css']
    assert page.locator('script[src]').evaluate_all('(xs) => xs.map(x => x.getAttribute("src"))') == [
        'oka-assets/leaflet.js', 'travel-ui.js'
    ]
    assert page.locator('body').get_attribute('data-source') == source_path(code)
    expected_days = sum(len(stay['days']) for date in data['dates'] for stay in date['stays'])
    expect(page.locator('.offline-view[data-day]')).to_have_count(expected_days)
    expect(page.locator('.offline-view:not([data-day])')).to_have_count(len(data['dates']))
    legacy_urls = []
    for i, date in enumerate(data['dates'], 1):
        date_id = date['start'] if code == 'oka' else date['id']
        date_link = app.locator(f'#date-{date_id}')
        date_link.click()
        expect(date_link).to_be_focused()
        comparison_content(app, data, code, date, date_id)
        no_overflow(page)
        for j, stay in enumerate(date['stays'], 1):
            app.locator(f'#open-{stay["id"]}').click()
            expect(app.locator('.day-nav a')).to_have_count(len(stay['days']))
            for k, day in enumerate(stay['days'], 1):
                if k > 1:
                    app.locator(f'#nav-{k}').click()
                day_content(app, data, code, day, k)
                if k in (1, len(stay['days'])):
                    expect(app.locator('.leaflet-pane')).to_have_count(0)
                    app.locator('#airport-route summary').click()
                expected_pins = len(set(day['stops'])) if code == 'oka' else len(day['pins'])
                expect(app.locator('.map-pin')).to_have_count(expected_pins)
                for marker, pin in zip(app.locator('.map-pin').all(), day.get('pins', [])):
                    assert [float(marker.get_attribute(f'data-{key}')) for key in ('lat', 'lng')] == [
                        pin['lat'], pin['lng']
                    ]
                expect(app.locator('.leaflet-overlay-pane path')).to_have_count(
                    len(day['legs']) if code == 'oka' else 0
                )
                expect(app.locator('#map-status')).to_contain_text('지도 배경을 불러오지 못했어요')
                no_overflow(page)
                legacy_urls.append((day_anchor(code, stay, i, j, k), k, date_id, stay['id']))
            app.get_by_role('link', name='숙박 비교로 돌아가기').click()
            expect(date_link).to_have_attribute('aria-current', 'date')
        if code != 'oka':
            go(page, base, f'{code}.html#date-{i}')
            expect(date_link).to_have_attribute('aria-current', 'date')
    # Exercise all previously published day hashes in an already-running tab.
    for anchor, k, date_id, stay_id in legacy_urls:
        page.evaluate('(anchor) => location.hash = anchor', anchor)
        expect(app.locator(f'#nav-{k}')).to_have_attribute('aria-current', 'step')
        assert app.locator('.day-nav a[aria-current]').get_attribute('href') == '?' + urlencode(
            {'date': date_id, 'stay': stay_id, 'day': k}
        )
    anchor, k, date_id, stay_id = legacy_urls[-1]
    page.reload(wait_until='domcontentloaded')
    expect(app.locator(f'#nav-{k}')).to_have_attribute('aria-current', 'step')
    app.locator('.back-link').click()
    page.go_back()
    expect(app.locator(f'#nav-{k}')).to_have_attribute('aria-current', 'step')
    page.go_forward()
    expect(app.locator(f'#date-{date_id}')).to_have_attribute('aria-current', 'date')
    return len(data['dates']), sum(len(date['stays']) for date in data['dates']), expected_days


def offline_checks(page, base, code, data, *, data_failure=False):
    date = data['dates'][0]
    stay = date['stays'][0]
    route = f'{code}.html'
    anchor = day_anchor(code, stay, 1, 1, 2)
    first_day = stay['days'][0]
    second_day = stay['days'][1]
    go(page, base, route + '#' + anchor)
    fallback = page.locator('#travel-fallback')
    expect(fallback.locator(f'#{anchor}')).to_be_visible()
    expect(fallback.locator('.offline-view:visible')).to_have_count(1)
    visible = fallback.locator('.offline-view:visible')
    components(visible, DAY_COMPONENTS)
    expect(visible.locator('.google-leg')).to_have_count(len(second_day['legs']))
    visible.locator('.back-link').click()
    components(visible, COMPARE_COMPONENTS[:-2] + COMPARE_COMPONENTS[-1:])
    visible.locator('.date-option').last.click()
    expect(visible.locator('.date-option').last).to_have_attribute('aria-current', 'date')
    visible.locator('.date-option').first.click()
    visible.locator('.stay-action').first.click()
    expect(visible.locator('.day-nav a[aria-current]')).to_contain_text('1일차')
    expect(visible.locator('.google-leg')).to_have_count(len(first_day['legs']))
    no_overflow(page)
    if data_failure:
        query = urlencode({'date': date.get('start', date.get('id')), 'stay': stay['id'], 'day': 2})
        go(page, base, route + '?' + query)
        expect(page.locator('#travel-error')).to_be_visible()
        expect(page.locator(f'#{anchor}')).to_be_visible()


def degraded_checks(page, base):
    raw = json.loads((ROOT / source_path('pqc')).read_text())
    day = raw['dates'][0]['stays'][0]['days'][1]
    day['legs'][0]['time'] = None
    day['timeline'][0]['time'] = None
    day['pins'] = []
    # Only the browser response is changed, so this also tests the live adapter.
    handler = lambda route: route.fulfill(json=raw)
    page.route('**/guides/pqc.json', handler)
    go(page, base, 'pqc.html?date=jan07&stay=town&day=2')
    app = page.locator('#travel-app')
    expect(app.locator('.timeline li').first).to_contain_text('시간 미확인')
    expect(app.locator('.leg-meta').first).to_contain_text('소요 시간 미확인')
    expect(app.locator('#map-status')).to_contain_text('좌표 미확인')
    assert app.locator('.departure-card a').get_attribute('href') == day['legs'][0]['url']
    page.unroute('**/guides/pqc.json', handler)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('base', nargs='?', default=LOCAL)
    parser.add_argument('--channel', default=os.environ.get('TRAVEL_TEST_CHANNEL', 'chrome'))
    parser.add_argument('--single-process', action='store_true')
    args = parser.parse_args()
    base = args.base.rstrip('/')
    with sync_playwright() as w:
        flags = ['--single-process', '--no-zygote', '--disable-gpu'] if args.single_process else []
        browser = w.chromium.launch(channel=args.channel or None, args=flags)
        page = browser_page(browser, base)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        go(page, base, 'index.html')
        assert hrefs(page.locator('.entry')) == [code + '.html' for code in DESTINATIONS]
        records = {}
        for code in DESTINATIONS:
            data = json.loads((ROOT / source_path(code)).read_text())
            records[code] = guide_checks(page, base, code, data)
            print(f'{code}: {records[code]}', flush=True)
        degraded_checks(page, base)
        for code in DESTINATIONS:
            page.route('**/' + source_path(code), lambda route: route.abort())
            offline_checks(page, base, code, json.loads((ROOT / source_path(code)).read_text()), data_failure=True)
        assert not errors, errors
        browser.close()

        browser = w.chromium.launch(channel=args.channel or None, args=flags)
        no_js = browser_page(browser, base, java_script_enabled=False)
        for code in DESTINATIONS:
            offline_checks(no_js, base, code, json.loads((ROOT / source_path(code)).read_text()))
        browser.close()
    print('PASS: all destinations, dates, stays, days, source evidence, legacy routes, mobile and offline fallback.')


if __name__ == '__main__':
    main()
