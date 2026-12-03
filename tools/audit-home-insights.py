#!/usr/bin/env python3
"""Check homepage article freshness, dates and carousel interactions in Chrome.

External requests are mocked. Screenshots and the report default to
/tmp/nikki-home-insights-audit. Requires the development Playwright dependency.
"""
import argparse
from datetime import date, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import tempfile

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('home_insights', ROOT / 'tools/update-home-insights.py')
generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generator)


def source_checks():
    stories = generator.read_stories()
    for story in stories:
        article = (ROOT / (story['href'].lstrip('/') + '.html')).read_text()
        published = re.search(r'<meta property="article:published_time" content="([^"]+)"', article)[1][:10]
        assert published == story['date'], f'Catalog date differs from publication metadata: {story["href"]}'
        assert (ROOT / story['image']['src'].lstrip('/')).is_file()
    for filename in ('index.html', 'index-xmas.html'):
        source = (ROOT / filename).read_text()
        for path in ('assets/css/optimized/page-index.css', 'assets/js/pages/home.js'):
            version = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()[:12]
            assert path + '?v=' + version in source
    # A new catalog entry must appear first without manually editing either homepage.
    with tempfile.TemporaryDirectory(prefix='nikki-insights-', dir='/tmp') as directory:
        folder = Path(directory)
        catalog = (ROOT / 'blogs.html').read_text()
        fixture_date = date.fromisoformat(stories[0]['date']) + timedelta(days=1)
        fixture = f'''<article class="bc-story-card"><a class="bc-story-image" href="blog/new-fixture"><img src="/fixture.webp" alt="Fixture" width="640" height="360"></a><div><a class="bc-story-category" href="blogs-uae">United Arab Emirates</a><time datetime="{fixture_date}">{fixture_date:%d %B %Y}</time><h2><a href="blog/new-fixture">Newly added fixture article</a></h2><p>A new article for the publishing check.</p></div></article>'''
        (folder / 'blogs.html').write_text(catalog.replace('<div class="bc-story-grid">', '<div class="bc-story-grid">' + fixture))
        for name in ('index.html', 'index-xmas.html'):
            (folder / name).write_text((ROOT / name).read_text())
        original_root = generator.ROOT
        try:
            generator.ROOT = folder
            generator.main()
            for name in ('index.html', 'index-xmas.html'):
                source = (folder / name).read_text()
                cards = source.split(generator.START)[1].split(generator.END)[0]
                assert cards.index('blog/new-fixture') < cards.index(stories[0]['href'])
                fixture_label = fixture_date.strftime('%d %b %Y').lstrip('0')
                assert f'<time datetime="{fixture_date}">{fixture_label}</time>' in cards
                assert cards.count('class="home-insight-card"') == generator.MAX_HOME_STORIES
            before = (folder / 'index.html').read_text()
            generator.main()
            assert before == (folder / 'index.html').read_text(), 'Repeated sync should not change the page'
        finally:
            generator.ROOT = original_root
    return stories[:generator.MAX_HOME_STORIES]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8766')
    parser.add_argument('--output', type=Path, default=Path('/tmp/nikki-home-insights-audit'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    stories = source_checks()
    base = args.base_url.rstrip('/')
    errors, checks = [], []

    def record(message):
        checks.append(message)
        print('PASS: ' + message, flush=True)

    record('Publication dates match the articles; new catalog entries sync to both homepages in newest-first order')
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless=True)

        def context(width, reduced=False, javascript=True):
            ctx = browser.new_context(viewport={'width': width, 'height': 1000 if width > 760 else 844},
                                      has_touch=width <= 760, java_script_enabled=javascript,
                                      reduced_motion='reduce' if reduced else 'no-preference')
            ctx.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.fulfill(body=''))
            ctx.add_init_script("try{localStorage.setItem('nikki_cookie_consent',JSON.stringify({version:1,necessary:true,analytics:false,marketing:false,savedAt:Date.now()}));sessionStorage.setItem('nikki_lead_shown','true');}catch(_){}")
            ctx.on('page', lambda pg: pg.on('pageerror', lambda error: errors.append(str(error))))
            return ctx

        for width in (1440, 900, 768, 390, 320):
            ctx = context(width); pg = ctx.new_page(); pg.goto(base + '/index.html')
            section = pg.locator('[data-home-insights]')
            section.scroll_into_view_if_needed()
            pg.evaluate('document.fonts.ready')
            track = pg.locator('#home-insights-track')
            previous, next_button = pg.locator('[data-insights-previous]'), pg.locator('[data-insights-next]')
            assert section.locator('.home-insight-card').count() == len(stories)
            dates = section.locator('time').evaluate_all('(els)=>els.map(el=>el.dateTime)')
            assert dates == sorted(dates, reverse=True)
            assert dates == [story['date'] for story in stories]
            assert section.locator('.home-insight-content h3 a').first.get_attribute('href') == stories[0]['href']
            expect(previous).to_be_disabled(); expect(next_button).to_be_enabled()
            assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
            visible = track.evaluate('''el=>{const b=el.getBoundingClientRect();return [...el.children].filter(c=>{const r=c.getBoundingClientRect();return r.left>=b.left-2&&r.right<=b.right+2}).length}''')
            assert visible == (3 if width > 1100 else 2 if width > 760 else 1), visible
            section.screenshot(path=str(args.output / f'carousel-{width}.png'))
            next_button.click()
            pg.wait_for_function('''()=>{const el=document.querySelector('#home-insights-track');const stride=el.children[1].offsetLeft-el.children[0].offsetLeft;return Math.abs(el.scrollLeft-stride)<2}''')
            expect(previous).to_be_enabled()
            previous.click(); expect(previous).to_be_disabled()
            track.focus(); pg.keyboard.press('ArrowRight')
            pg.wait_for_function('''()=>{const el=document.querySelector('#home-insights-track');const stride=el.children[1].offsetLeft-el.children[0].offsetLeft;return Math.abs(el.scrollLeft-stride)<2}''')
            pg.keyboard.press('End'); expect(next_button).to_be_disabled()
            assert track.evaluate('(el)=>Math.abs(el.scrollWidth-el.clientWidth-el.scrollLeft)<3')
            pg.keyboard.press('Home'); expect(previous).to_be_disabled()
            if width == 390:
                rect = track.bounding_box()
                cdp = ctx.new_cdp_session(pg)
                start, end, y = rect['x'] + rect['width'] * .85, rect['x'] + rect['width'] * .15, rect['y'] + 90
                cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': start, 'y': y}]})
                for i in range(1, 11):
                    cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': start + (end-start)*i/10, 'y': y}]})
                cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
                pg.wait_for_function('document.querySelector("#home-insights-track").scrollLeft>100')
                record('Mobile touch swipe moves the native carousel')
            record(f'{width}px: dates, latest post, responsive card count, arrows, keyboard and scroll limits work')
            ctx.close()

        for page in ('index.html', 'index-xmas.html'):
            ctx = context(390, reduced=True); pg = ctx.new_page(); pg.goto(base + '/' + page)
            pg.locator('[data-home-insights]').scroll_into_view_if_needed()
            pg.locator('[data-insights-next]').click()
            pg.wait_for_function('document.querySelector("#home-insights-track").scrollLeft>100')
            expect(pg.locator('[data-insights-status]')).to_have_text(f'Showing blog posts 2 of {len(stories)}.')
            ctx.close()
        record('Reduced motion preserves carousel controls on the standard and Christmas homepages')

        ctx = context(390, javascript=False); pg = ctx.new_page(); pg.goto(base + '/index.html')
        section = pg.locator('[data-home-insights]'); section.scroll_into_view_if_needed()
        expect(section.locator('.home-insights-nav')).to_be_hidden()
        assert section.locator('time').count() == len(stories)
        track = section.locator('#home-insights-track')
        track.evaluate('(el)=>el.scrollLeft=el.scrollWidth')
        assert track.evaluate('(el)=>el.scrollLeft>0')
        ctx.close(); record('Without JavaScript, all dated article links remain readable in the scrollable list')
        browser.close()

    assert not errors, errors
    (args.output / 'report.json').write_text(json.dumps({'checks': checks, 'javascript_errors': errors}, indent=2) + '\n')
    print(f'PASS: {len(checks)} checks; no JavaScript exceptions.', flush=True)


if __name__ == '__main__':
    main()
