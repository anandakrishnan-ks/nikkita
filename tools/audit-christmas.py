#!/usr/bin/env python3
"""Check the Christmas homepage in local Chrome; mock all external traffic.

Requires Playwright. Run against a static server with --base-url; screenshots and
the JSON report stay in /tmp/nikki-xmas-audit. No real enquiries are delivered.
"""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def verify_source(expected_hash):
    seasonal = (ROOT / 'index.html').read_text()
    original = (ROOT / 'index-old.html').read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    if expected_hash:
        assert digest == expected_hash, 'The archived homepage differs from the original index.html'
        plain = re.sub(r'    <!-- Christmas preview assets:.*?    <!-- End Christmas preview assets\. -->\n', '', seasonal, flags=re.S)
        plain = re.sub(r'\n    <!-- Christmas experience:.*?    <!-- End Christmas experience\. -->\n', '', plain, flags=re.S)
        assert plain.encode() == original, 'The Christmas homepage differs from the original beyond the seasonal effects'
    ids = re.findall(r'\bid="([^"]+)"', seasonal)
    assert len(ids) == len(set(ids)), 'Duplicate HTML IDs'
    for extension in ('css', 'js'):
        asset = ROOT / f'assets/christmas/christmas-effects.{extension}'
        version = hashlib.sha256(asset.read_bytes()).hexdigest()[:12]
        assert f'christmas-effects.{extension}?v={version}' in seasonal
    for path in re.findall(r'(?:src|href)="(/assets/christmas/[^\"]+)"', seasonal):
        assert (ROOT / urlsplit(path).path.lstrip('/')).is_file(), path
    payload = sum(len(gzip.compress((ROOT / path).read_bytes())) for path in (
        'assets/christmas/christmas-effects.css', 'assets/christmas/christmas-effects.js',
        'assets/christmas/evergreen.svg', 'assets/christmas/ornaments.svg',
        'assets/christmas/snowflake.svg', 'assets/christmas/great-vibes-christmas.woff2'))
    assert payload < 15000, f'Seasonal assets exceed the 15 KB compressed budget: {payload}'
    return digest, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8766')
    parser.add_argument('--browser', default=CHROME)
    parser.add_argument('--output', type=Path, default=Path('/tmp/nikki-xmas-audit'))
    parser.add_argument('--original-sha256')
    parser.add_argument('--preview-only', action='store_true')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    digest, payload = verify_source(args.original_sha256)
    base = args.base_url.rstrip('/')
    homepage_url = base + '/'
    checks, errors, submissions, timings, frame_samples = [], [], [], [], []

    def record(message):
        checks.append(message)
        print('PASS: ' + message, flush=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.browser, headless=True, timeout=20000)

        def context(width=1440, height=None, reduced=False, consent=True, javascript=True, blocked=False):
            ctx = browser.new_context(viewport={'width': width, 'height': height or (960 if width >= 768 else 844)},
                                      device_scale_factor=1, has_touch=width < 768, java_script_enabled=javascript,
                                      reduced_motion='reduce' if reduced else 'no-preference')

            def route_request(route):
                url = route.request.url
                if '/assets/mail/send-enquiry.php' in url:
                    submissions.append(route.request.post_data)
                    route.fulfill(content_type='application/json', body='{"success":true,"message":"Enquiry delivered."}')
                elif '/recaptcha/api.js' in url:
                    route.fulfill(content_type='application/javascript', body='window.grecaptcha={ready:cb=>cb(),execute:()=>Promise.resolve("fixture-token")};')
                elif url.startswith(base + '/'):
                    path = urlsplit(url).path
                    html = ROOT / (path.lstrip('/') + '.html')
                    if not Path(path).suffix and html.is_file():
                        route.fulfill(path=html, content_type='text/html')
                    else:
                        route.continue_()
                else:
                    route.fulfill(body='')

            ctx.route('**/*', route_request)
            fixture = "try{sessionStorage.setItem('nikki_lead_shown','true');"
            if consent:
                fixture += "localStorage.setItem('nikki_cookie_consent',JSON.stringify({version:1,necessary:true,analytics:false,marketing:false,savedAt:Date.now()}));"
            fixture += '}catch(_){}'
            if blocked:
                fixture += "Storage.prototype.getItem=function(){throw new DOMException('Blocked','SecurityError')};Storage.prototype.setItem=function(){throw new DOMException('Blocked','SecurityError')};"
            ctx.add_init_script(fixture)
            def observe_page(pg):
                pg.on('pageerror', lambda error: errors.append(str(error)))
                pg.on('console', lambda message: errors.append(message.text) if message.type == 'error' else None)
            ctx.on('page', observe_page)
            return ctx

        def opening(pg):
            pg.goto(homepage_url, wait_until='domcontentloaded')
            expect(pg.locator('#nk-xmas-loader')).to_be_visible()

        def finished(pg):
            expect(pg.locator('#nk-xmas-loader')).to_have_count(0, timeout=6500)
            assert not pg.evaluate('document.documentElement.classList.contains("nk-xmas-intro")')
            assert pg.locator('main.home-page').is_visible()
            assert not pg.locator('main.home-page').evaluate('(el)=>el.inert')
            assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth')

        if args.original_sha256:
            record('Archived homepage matches the original; only Christmas effects were added to the active page')
        record(f'Christmas assets resolve with matching version hashes; {payload:,} bytes gzipped')
        sizes = [(1440, 960), (390, 844)] if args.preview_only else [(1440, 960), (390, 844), (768, 1024), (320, 568), (844, 390)]
        for width, height in sizes:
            ctx = context(width, height); pg = ctx.new_page(); opening(pg)
            pg.wait_for_timeout(350)
            pg.screenshot(path=str(args.output / f'loader-{width}x{height}.png'))
            expected = 4 if width <= 767 else 10
            assert pg.locator('.nk-xmas-gift').count() == expected
            assert pg.locator('.nk-xmas-gifts--left .nk-xmas-gift').count() == expected // 2
            assert pg.locator('.nk-xmas-gifts--right .nk-xmas-gift').count() == expected // 2
            assert pg.locator('.nk-xmas-loader .nk-xmas-flake').count() == (24 if width <= 767 else 48)
            assert pg.evaluate('''()=>{
                const flakes=[...document.querySelectorAll('.nk-xmas-loader .nk-xmas-flake')];
                const value=(el,name)=>el.style.getPropertyValue('--'+name);
                return flakes.some(el=>parseFloat(value(el,'size'))<10)
                    && flakes.some(el=>parseFloat(value(el,'size'))>=14)
                    && new Set(flakes.map(el=>value(el,'x'))).size>flakes.length*.8
                    && new Set(flakes.map(el=>value(el,'duration'))).size>flakes.length*.8
                    && flakes.some(el=>el.classList.contains('nk-xmas-flake--crystal'));
            }'''), 'Snow needs a mix of large crystals and small flakes with independent positions and speeds'
            assert pg.evaluate('document.fonts.load(\'400 64px "NK Christmas Script"\', "Merry Christmas").then(faces=>faces.length===1)'), 'Christmas calligraphy failed to load'
            assert 'NK Christmas Script' in pg.locator('.nk-xmas-title').evaluate('(el)=>getComputedStyle(el).fontFamily')
            assert pg.locator('.nk-xmas-logo').evaluate('(img)=>img.complete && img.naturalWidth>0')
            assert pg.evaluate('''()=>{
                const c=document.querySelector('.nk-xmas-copy').getBoundingClientRect();
                return [...document.querySelectorAll('.nk-xmas-gift')].every(el=>{
                    const r=el.getBoundingClientRect();
                    return r.right<=c.left || r.left>=c.right;
                });
            }'''), 'Gift rails overlap the greeting'
            assert pg.locator('.nk-xmas-christmas').evaluate('(el)=>el.scrollWidth<=el.clientWidth'), 'Greeting text overflows'
            finished(pg)
            elapsed = pg.evaluate('performance.now()')
            timings.append({'width': width, 'intro_removed_at_ms': round(elapsed)})
            assert elapsed < 5600, elapsed
            assert pg.locator('.nk-xmas-effects .nk-xmas-flake').count() == (8 if width <= 767 else 18)
            assert pg.locator('.nk-xmas-effects').evaluate('(el)=>getComputedStyle(el).pointerEvents') == 'none'
            assert pg.locator('.nk-xmas-page-edge').evaluate_all('(els)=>els.every(el=>el.getBoundingClientRect().width<=36)')
            pg.screenshot(path=str(args.output / f'homepage-{width}x{height}.png'))
            record(f'{width}×{height}: loader, independent gift rails, snow, clean fade, readable greeting and no horizontal overflow')
            ctx.close()

        if not args.preview_only:
            for width in (1440, 390):
                ctx = context(width); pg = ctx.new_page(); opening(pg)
                pg.locator('[data-nk-xmas-skip]').click(); finished(pg)
                expect(pg.locator('header .logo')).to_be_focused()
                button = pg.locator('#nk-xmas-motion-toggle')
                button.click(); expect(button).to_have_attribute('aria-pressed', 'true')
                pg.wait_for_timeout(60)
                assert pg.locator('.nk-xmas-effects .nk-xmas-flake').first.evaluate('(el)=>getComputedStyle(el,"::before").animationPlayState') == 'paused'
                before = pg.locator('.nk-xmas-effects .nk-xmas-flake').first.evaluate('(el)=>getComputedStyle(el).transform')
                pg.wait_for_timeout(180)
                assert before == pg.locator('.nk-xmas-effects .nk-xmas-flake').first.evaluate('(el)=>getComputedStyle(el).transform')
                button.click(); expect(button).to_have_attribute('aria-pressed', 'false')
                pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'))")
                assert pg.locator('.nk-xmas-effects .nk-xmas-flake').first.evaluate('(el)=>getComputedStyle(el).animationPlayState') == 'paused'
                pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,value:false});document.dispatchEvent(new Event('visibilitychange'))")
                if width == 1440:
                    frame_samples = pg.evaluate('''async()=>{
                        const times=[];
                        await new Promise(resolve=>{
                            function sample(t){times.push(t); if(times.length<45)requestAnimationFrame(sample);else resolve();}
                            requestAnimationFrame(sample);
                        });
                        return times.slice(1).map((t,i)=>t-times[i]);
                    }''')
                    assert sum(frame_samples)/len(frame_samples) < 100, 'Animation frames are stalled'
                if width == 1440:
                    trigger = pg.locator('#nikki-setup-trigger')
                    trigger.click(); expect(trigger).to_have_attribute('aria-expanded', 'true')
                    pg.locator('#nikki-setup-tab-freezone').click()
                    expect(pg.locator('#nikki-setup-panel-freezone')).to_be_visible()
                    pg.keyboard.press('Escape'); expect(trigger).to_have_attribute('aria-expanded', 'false')
                    pg.locator('#nikki-services-trigger').click()
                    expect(pg.locator('#nikki-services-trigger')).to_have_attribute('aria-expanded', 'true')
                    pg.keyboard.press('Escape')
                else:
                    pg.locator('.sidebar-icon a').click()
                    expect(pg.locator('.responsive-menu')).to_have_class(re.compile(r'\bactive\b'))
                    pg.locator('.responsive-menu .menu-toggle-icon').first.click()
                    expect(pg.locator('.responsive-menu .dropdown').first).to_be_visible()
                    pg.locator('.sidebar-icon a').click()
                # Submit through the existing validation/CAPTCHA/fetch path; mail is mocked.
                form = pg.locator('form[data-enquiry-form="home"]')
                form.scroll_into_view_if_needed()
                form.evaluate('(form)=>form.requestSubmit()')
                assert form.locator('[aria-invalid="true"]').count() > 0
                form.locator('[name="name"]').fill('Christmas QA')
                form.locator('[name="email"]').fill('visitor@gmail.com')
                form.locator('[name="phone"]').fill('501234567')
                form.locator('[name="interest"]').select_option('UAE')
                form.evaluate('(form)=>form.requestSubmit()')
                expect(form.locator('[data-state="success"]')).to_contain_text('Enquiry delivered')
                pg.locator('[data-cookie-preferences]').click()
                expect(pg.locator('#nv-preferences-dialog')).to_be_visible()
                pg.locator('#nv-preferences-dialog [data-close]').click()
                expect(pg.locator('#nv-preferences-dialog')).to_be_hidden()
                pg.locator('[data-open-lead]').evaluate('(el)=>el.click()')
                expect(pg.locator('#nv-lead-dialog')).to_be_visible()
                pg.locator('#nv-lead-dialog .nv-close[data-close]').click()
                expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
                assert not button.evaluate('(el)=>el.inert')
                pg.screenshot(path=str(args.output / f'footer-{width}.png'))
                # Changing the system preference stops existing animations immediately.
                pg.emulate_media(reduced_motion='reduce')
                expect(pg.locator('#nk-xmas-motion-toggle')).to_be_hidden()
                expect(pg.locator('.nk-xmas-flake')).to_have_count(0)
                pg.emulate_media(reduced_motion='no-preference')
                expect(pg.locator('.nk-xmas-effects .nk-xmas-flake')).to_have_count(8 if width <= 767 else 18)
                record(f'{width}px: pause/resume, background suspension, navigation, form validation/submission, consent and lead dialogs work')
                ctx.close()

            ctx = context(reduced=True); pg = ctx.new_page(); pg.goto(homepage_url)
            expect(pg.locator('#nk-xmas-loader')).to_have_count(0)
            assert pg.locator('.nk-xmas-flake, .nk-xmas-gift').count() == 0
            expect(pg.locator('#nk-xmas-motion-toggle')).to_be_hidden()
            ctx.close(); record('Reduced motion skips the intro and all animated particles')

            for key in ('Escape', 'Tab'):
                ctx = context(); pg = ctx.new_page(); opening(pg); pg.keyboard.press(key); finished(pg); ctx.close()
            record('Escape and Tab dismiss the intro immediately; keyboard focus remains usable')

            ctx = context(consent=False); pg = ctx.new_page(); opening(pg)
            cookie = pg.locator('.nv-cookie'); expect(cookie).to_be_visible()
            cookie.locator('[data-consent="none"]').click(); finished(pg)
            expect(cookie).to_be_hidden(); ctx.close()
            record('First-visit cookie controls stay above the intro and dismiss it on interaction')

            ctx = context(blocked=True); pg = ctx.new_page(); opening(pg)
            pg.locator('[data-nk-xmas-skip]').click(); finished(pg); ctx.close()
            record('Christmas effects work when browser storage is blocked')

            ctx = context(javascript=False); pg = ctx.new_page(); pg.goto(homepage_url)
            expect(pg.locator('#nk-xmas-loader')).to_be_hidden()
            expect(pg.locator('.hero-slide-container h1').first).to_be_visible(); ctx.close()
            record('JavaScript-disabled visitors can read the original homepage immediately')

            ctx = context(); pending_script = []
            ctx.route('**/assets/christmas/christmas-effects.js*', lambda route: pending_script.append(route))
            pg = ctx.new_page(); pg.goto(homepage_url, wait_until='domcontentloaded')
            expect(pg.locator('#nk-xmas-loader')).to_be_visible()
            pg.wait_for_function("document.querySelector('.hero-slide-container').swiper && document.querySelector('.nv-cookie')")
            expect(pg.locator('#nk-xmas-loader')).to_be_hidden(timeout=7000)
            assert not pg.evaluate('document.documentElement.classList.contains("nk-xmas-intro")')
            pg.locator('#nikki-setup-trigger').click()
            expect(pg.locator('#nikki-setup-trigger')).to_have_attribute('aria-expanded', 'true')
            for route in pending_script:
                route.fulfill(content_type='application/javascript', body='')
            ctx.close()
            record('A stalled seasonal script cannot delay shared scripts; the six-second failsafe reveals a working homepage')

            ctx = context(); pending_images = []
            ctx.route('https://example.test/slow.gif', lambda route: pending_images.append(route))
            ctx.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const img=new Image();img.hidden=true;img.src='https://example.test/slow.gif';document.body.appendChild(img)},{once:true})")
            pg = ctx.new_page(); opening(pg); finished(pg)
            assert pg.evaluate('document.readyState') != 'complete'
            for route in pending_images:
                route.fulfill(content_type='image/gif', body=base64.b64decode('R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'))
            ctx.close()
            record('A stalled third-party resource cannot hold the intro open')

        browser.close()

    assert not errors, errors
    verify_source(args.original_sha256)
    report = {'checks': checks, 'javascript_errors': errors, 'mocked_enquiries': len(submissions),
              'asset_gzip_bytes': payload, 'original_sha256': digest, 'intro_timings': timings,
              'mean_frame_interval_ms': round(sum(frame_samples)/len(frame_samples), 2) if frame_samples else None}
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f'PASS: {len(checks)} checks; no JavaScript exceptions. Report: {args.output / "report.json"}', flush=True)


if __name__ == '__main__':
    main()
