"""Chromium regression checks and reference captures for the Okinawa redesign."""
import argparse
import json
import mimetypes
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import parse_qs, urlparse

from PIL import Image, ImageDraw
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / 'oka-assets/travel-data.json').read_text())
SEGMENTS = json.loads((ROOT / 'oka-assets/segments.json').read_text())
BASELINE = 'f56a4e8a8da7036193028698e56a2fd801817e23'
DAY3 = '/oka.html?date=2027-02-25&stay=motobu&day=3'
TILES = 'https://tile.openstreetmap.org/**'


def local_files(context, base):
    """Serve checked-in files to Chromium without binding a local socket."""
    baseline = subprocess.check_output(
        ['git', 'show', f'{BASELINE}:oka.html'], cwd=ROOT
    )

    def serve(route):
        resource = urlparse(route.request.url).path
        if resource == '/oka-before.html':
            route.fulfill(status=200, content_type='text/html; charset=utf-8', body=baseline)
            return
        path = (ROOT / resource.lstrip('/')).resolve()
        if path.is_relative_to(ROOT) and path.is_file():
            kind = mimetypes.guess_type(path)[0] or 'application/octet-stream'
            route.fulfill(status=200, content_type=kind, path=path)
        else:
            route.fulfill(status=404, body='Not found')

    context.route(base + '/**', serve)


def new_page(browser, base, **options):
    context = browser.new_context(**options)
    local_files(context, base)
    return context.new_page()


def go(page, base, path):
    page.goto(base + path, wait_until='domcontentloaded')
    expect(page.locator('#travel-app')).to_be_visible()


def no_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth === innerWidth'), page.viewport_size


def source_preservation(page, base):
    original = subprocess.check_output(['git', 'show', f'{BASELINE}:oka-assets/segments.json'], cwd=ROOT)
    assert original == (ROOT / 'oka-assets/segments.json').read_bytes()
    page.goto(base + '/oka-before.html', wait_until='domcontentloaded')
    assert page.evaluate('stops') == DATA['stops']
    old_days = page.evaluate('days')
    for date, flight in zip(DATA['dates'], page.locator('.flight').all()):
        assert int(flight.get_attribute('data-p')) == date['flight']['fare']
        assert flight.locator('a').get_attribute('href') == date['flight']['url']
        assert re.findall(r'\d\d:\d\d', flight.locator('p').inner_text()) == date['flight']['out'] + date['flight']['back']
        for stay in date['stays']:
            legacy = page.locator(f'#{stay["legacy"]}')
            cost_rows = legacy.locator('details p').all_text_contents()[1:]
            assert len(cost_rows) == len(stay['costs'])
            for row, part in zip(cost_rows, stay['costs']):
                assert row == f'{part["label"]}: {part["range"][0]:,}~{part["range"][1]:,}원'
            for i, day in enumerate(stay['days'], 1):
                key = f'{stay["legacy"]}-d{i}'
                assert old_days[key] == {k: day[k] for k in ('stops', 'legs')}
                assert page.locator(f'#{key} ol a').evaluate_all('(links) => links.map(link => link.href)') == day['google']
    preserved = page.locator('.research a, footer a').evaluate_all('(links) => links.map(link => link.getAttribute("href"))')
    sources = [source['url'] for source in DATA['sources']]
    assert preserved == sources[:len(preserved)]
    assert 'https://www.makishi-public-market.jp/about/guide/' in sources[len(preserved):]


def interactions(page, base):
    app = page.locator('#travel-app')
    go(page, base, '/oka.html')
    expect(page.get_by_role('link', name=re.compile('2월 25~28일')).first).to_have_attribute('aria-current', 'date')
    expect(app.locator('.recommendation')).to_contain_text('약 4~6만 원')
    expect(app.locator('.recommendation')).to_contain_text('94분')
    expect(app.locator('.recommendation')).to_contain_text('2번')
    expect(app.locator('.stay-card')).to_have_count(2)
    expect(app.locator('.cost').first).to_contain_text('193~282')
    expect(app.locator('.cost').last).to_contain_text('197~288')
    expect(app.locator('#conditions')).not_to_have_attribute('open', '')
    expect(app.locator('#route-map')).to_have_count(0)

    page.keyboard.press('Tab')
    expect(page.get_by_role('link', name='겨울 여행 비교')).to_be_focused()
    assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle === 'solid'")
    page.keyboard.press('Tab')
    expect(app.locator('#date-2027-02-25')).to_be_focused()
    page.keyboard.press('Tab')
    page.keyboard.press('Enter')
    expect(app.locator('#date-2027-01-20')).to_have_attribute('aria-current', 'date')
    expect(app.locator('.recommendation')).to_contain_text('91분')
    app.get_by_text('정확한 2인 예산과 산식').click()
    expect(app.get_by_text('2,282,386~3,375,995원', exact=True)).to_be_visible()
    app.get_by_text('월간 달력과 연차 날짜').click()
    expect(app.locator('.calendar .in-trip')).to_have_count(5)

    app.locator('#conditions-summary').click()
    app.locator('#leave').select_option('2')
    expect(app.locator('#date-2027-01-20')).to_have_count(0)
    expect(app.locator('.condition-count')).to_contain_text('2개')
    expect(app.locator('#leave')).to_be_focused()
    app.locator('#stay').select_option('motobu')
    expect(app.locator('.stay-card')).to_have_count(1)
    page.get_by_role('button', name='연차 2일 이하 조건 해제').click()
    expect(app.locator('#date-2027-01-20')).to_be_visible()
    page.get_by_role('button', name='조건 초기화', exact=True).click()
    expect(app.locator('.stay-card')).to_have_count(2)
    app.locator('#fare').select_option('900000')
    expect(page.get_by_role('heading', name='조건에 맞는 여행이 없어요')).to_be_visible()
    page.get_by_role('button', name='모든 조건 초기화').click()
    app.locator('#open-motobu').click()
    expect(page.get_by_role('heading', name='나하 도착', exact=True)).to_be_visible()
    expect(app.locator('#nav-1')).to_have_attribute('aria-current', 'step')
    expect(app.locator('.leaflet-pane')).to_have_count(0)
    app.locator('#airport-route summary').click()
    expect(app.locator('.map-pin')).to_have_count(2)
    app.locator('#nav-3').click()
    expect(app.locator('#nav-3')).to_have_attribute('aria-current', 'step')
    expect(app.locator('.day-context')).to_contain_text('1월 20~24일 / 모토부 2박')
    page.reload(wait_until='domcontentloaded')
    expect(app.locator('#nav-3')).to_have_attribute('aria-current', 'step')
    page.get_by_role('link', name='숙박 비교로 돌아가기').click()
    expect(app.locator('#date-2027-01-20')).to_have_attribute('aria-current', 'date')
    expect(app.locator('.stay-card.north header')).to_contain_text('선택됨')
    page.go_back()
    expect(app.locator('#nav-3')).to_have_attribute('aria-current', 'step')
    page.go_forward()
    expect(app.locator('#date-2027-01-20')).to_have_attribute('aria-current', 'date')

    go(page, base, '/oka.html#F1-2-d3')
    expect(page).to_have_url(base + DAY3)
    expect(page.get_by_role('heading', name='비세에서 수족관으로')).to_be_visible()
    expect(app.locator('.departure-card')).to_contain_text('09:00 숙소 출발 목표')
    expect(app.locator('.departure-card')).to_contain_text('비세 후쿠기 가로수길 입구 권역 / 차량 6분')
    expect(app.locator('.departure-card a')).to_be_in_viewport()
    page.get_by_role('button', name='비세 가로수길 확대').click()
    expect(app.locator('.leaflet-popup')).to_contain_text('2번 비세')
    page.get_by_role('button', name='전체 경로').click()
    expect(app.locator('.leaflet-popup')).to_have_count(0)
    go(page, base, '/oka.html#F1-2')
    expect(app.locator('#nav-1')).to_have_attribute('aria-current', 'step')
    go(page, base, '/oka.html?date=2099-01-01&stay=oops&day=99')
    expect(app.locator('#date-2027-02-25')).to_have_attribute('aria-current', 'date')


def route_checks(page, base):
    app = page.locator('#travel-app')
    for date in DATA['dates']:
        for stay in date['stays']:
            for i, day in enumerate(stay['days'], 1):
                go(page, base, f'/oka.html?date={date["start"]}&stay={stay["id"]}&day={i}')
                expect(app.locator('.day-view')).to_have_count(1)
                expect(app.locator('.leg')).to_have_count(len(day['legs']))
                if i in (1, len(stay['days'])):
                    app.locator('#airport-route summary').click()
                expect(app.locator('.map-pin')).to_have_count(len(set(day['stops'])))
                expect(app.locator('.leaflet-overlay-pane path')).to_have_count(len(day['legs']))
                first = app.locator('.departure-card a').get_attribute('href')
                assert first == day['google'][0]
                for n, index in enumerate(day['stops'], 1):
                    ref = DATA['stops'][index]
                    marker = app.locator(f'.map-pin[data-stop="{index}"]')
                    assert marker.get_attribute('data-order') == '/'.join(
                        str(p) for p, stop in enumerate(day['stops'], 1) if stop == index)
                    assert [float(marker.get_attribute(f'data-{key}')) for key in ('lat', 'lng')] == ref[1:]
                    expect(app.locator('.route-key li').nth(n - 1)).to_have_text(f'{n}{DATA["stopLabels"][index]}')
                for n, key in enumerate(day['legs']):
                    origin, destination = day['stops'][n:n+2]
                    assert key == f'{origin}-{destination}'
                    href = app.locator('.google-leg').nth(n).get_attribute('href')
                    assert href == day['google'][n]
                    params = parse_qs(urlparse(href).query)
                    assert params['travelmode'] == ['driving']
                    for label, coord in [('origin', origin), ('destination', destination)]:
                        assert list(map(float, params[label][0].split(','))) == DATA['stops'][coord][1:]
                    assert app.locator('.osrm-source').nth(n).get_attribute('href') == SEGMENTS[key]['source']
                    expect(app.locator('.leg-meta').nth(n)).to_have_text(
                        f'차량 {SEGMENTS[key]["min"]}분 / {SEGMENTS[key]["km"]:.1f}km')


def failures(page, base):
    app = page.locator('#travel-app')
    go(page, base, DAY3)
    expect(app.locator('#map-status')).to_contain_text('지도 배경을 불러오지 못했어요')
    expect(app.locator('.google-leg')).to_have_count(3)
    expect(app.locator('.leaflet-overlay-pane path')).to_have_count(3)
    no_overflow(page)
    page.route('**/oka-assets/segments.json', lambda route: route.abort())
    go(page, base, DAY3)
    expect(app.locator('#map-status')).to_contain_text('지도를 불러오지 못했어요')
    expect(app.locator('.route-key li')).to_have_count(4)
    page.route('**/oka-assets/travel-data.json', lambda route: route.abort())
    page.goto(base + '/oka.html')
    expect(page.locator('#travel-error')).to_be_visible()
    expect(page.locator('#F1-2-d3 .google-leg')).to_have_count(3)
    page.unroute('**/oka-assets/segments.json')
    page.unroute('**/oka-assets/travel-data.json')

    page.route('**/travel-ui.js', lambda route: route.abort())
    page.goto(base + '/oka.html#F1-2-d3', wait_until='domcontentloaded')
    expect(page.locator('#F1-2-d3')).to_be_in_viewport()
    expect(page.locator('#F1-2-d3 .google-leg')).to_have_count(3)
    page.unroute('**/travel-ui.js')


def demo(page, base, evidence):
    app = page.locator('#travel-app')
    go(page, base, '/travel-demo.html')
    expect(app.locator('h1')).to_contain_text('가오슝 항구와 치진')
    expect(app.locator('.date-option')).to_have_count(1)
    expect(app.locator('.date-option')).to_have_attribute('aria-current', 'date')
    expect(app.locator('.metric')).to_contain_text('1,170,400원')
    app.locator('.date-option').focus()
    page.keyboard.press('Shift+Tab')
    page.keyboard.press('Tab')
    assert page.evaluate("document.activeElement.matches(':focus-visible')")
    page.screenshot(path=evidence / 'demo-selected-focus-390.png')
    go(page, base, '/travel-demo.html?empty')
    expect(page.get_by_role('heading', name='조건에 맞는 여행이 없어요')).to_be_visible()
    page.screenshot(path=evidence / 'demo-empty-390.png')
    page.get_by_role('button', name='모든 조건 초기화').click()
    expect(app.locator('.date-option')).to_have_count(1)
    page.goto(base + '/travel-demo.html?failure')
    expect(page.locator('#travel-error')).to_be_visible()
    page.screenshot(path=evidence / 'demo-failure-390.png')


def captures(page, base, evidence):
    page.unroute(TILES)
    for width in (390, 1440):
        page.set_viewport_size({'width': width, 'height': 900 if width == 1440 else 844})
        for mode, before, after in (
            ('compare', '/oka-before.html', '/oka.html'),
            ('day3', '/oka-before.html#F1-2-d3', DAY3),
        ):
            page.goto(base + before, wait_until='domcontentloaded')
            if mode == 'day3':
                page.locator('#F1-2-d3').evaluate('(el) => el.scrollIntoView()')
                expect(page.locator('#F1-2-d3 .leaflet-pane').first).to_be_attached()
            page.screenshot(path=evidence / f'before-{mode}-{width}.png', timeout=15000)
            go(page, base, after)
            if mode == 'day3':
                expect(page.locator('.map-pin')).to_have_count(4)
                page.wait_for_function("""() => Array.from(document.querySelectorAll('.leaflet-tile'))
                    .every(tile => tile.complete)""", timeout=15000)
            page.screenshot(path=evidence / f'after-{mode}-{width}.png', timeout=15000)
            if mode == 'day3':
                page.screenshot(path=evidence / f'after-{mode}-{width}-full.png', full_page=True, timeout=15000)
    sheet = Image.new('RGB', (1500, 2320), '#eef0ea')
    draw = ImageDraw.Draw(sheet)
    draw.text((32, 20), 'Okinawa redesign | reference snapshots pending user approval', fill='#192c25', font_size=24)
    for row, (mode, width) in enumerate((('compare', 390), ('day3', 390), ('compare', 1440), ('day3', 1440))):
        top = 63 + row * 557
        for col, version in enumerate(('before', 'after')):
            left = 32 + col * 741
            with Image.open(evidence / f'{version}-{mode}-{width}.png') as pic:
                pic.thumbnail((700, 517))
                draw.text((left, top), f'{version.title()} / {mode} / {width}px', fill='#192c25', font_size=19)
                sheet.paste(pic, (left, top + 32))
    sheet.save(evidence / 'contact-sheet.png')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', type=Path, default=ROOT / 'qa-evidence')
    parser.add_argument('--channel', default=os.environ.get('TRAVEL_TEST_CHANNEL', 'chrome'))
    parser.add_argument('--single-process', action='store_true', help='Use one Chromium process for restricted macOS runners')
    args = parser.parse_args()
    args.evidence.mkdir(parents=True, exist_ok=True)
    base = 'https://travel.test'
    with sync_playwright() as playwright:
        browser_args = ['--single-process', '--no-zygote', '--disable-gpu'] if args.single_process else []
        browser = playwright.chromium.launch(channel=args.channel or None, args=browser_args)
        page = new_page(browser, base, viewport={'width': 390, 'height': 844})
        errors = []
        source_preservation(page, base)
        page.on('pageerror', lambda error: errors.append(str(error)))
        interactions(page, base)
        page.route(TILES, lambda route: route.abort())
        route_checks(page, base)
        for width in (360, 390, 768, 1440):
            page.set_viewport_size({'width': width, 'height': 900})
            go(page, base, '/oka.html')
            no_overflow(page)
            for evidence in page.locator('#travel-app .evidence summary').all():
                evidence.click()
            no_overflow(page)
            go(page, base, DAY3)
            no_overflow(page)
        page.set_viewport_size({'width': 390, 'height': 844})
        demo(page, base, args.evidence)
        failures(page, base)
        assert not errors, errors
        captures(page, base, args.evidence)
        browser.close()
    print('PASS: compare, keyboard, filters, history, all 18 days, fallback, and screenshots.')


if __name__ == '__main__':
    main()
