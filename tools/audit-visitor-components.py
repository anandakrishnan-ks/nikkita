#!/usr/bin/env python3
"""Browser checks for privacy/consultation UI. All mail and tracking are mocked.

Serve the site locally, then run with the Playwright dependency from
tools/requirements-performance.txt. No enquiry or analytics event is delivered.
"""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
DENIED = """localStorage.setItem('nikki_cookie_consent', JSON.stringify({
  version:1,necessary:true,analytics:false,marketing:false,savedAt:Date.now()}));"""
CLOCK = 'window.__qaOffset=0;const realNow=Date.now;Date.now=()=>realNow()+window.__qaOffset;'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8765')
    parser.add_argument('--browser', default=CHROME)
    parser.add_argument('--output', type=Path, default=Path('/tmp/nikki-visitor-audit'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    base = args.base_url.rstrip('/')
    checks, errors, requests, submissions = [], [], [], []
    mail_result = {'success': True, 'hang': False}
    stalled_routes = []

    def record(check):
        checks.append(check)
        print('Passed: ' + check, flush=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.browser, headless=True)

        def route_request(route):
            url = route.request.url
            if '/assets/mail/send-enquiry.php' in url:
                submissions.append(route.request.post_data_buffer.decode())
                if mail_result['hang']:
                    stalled_routes.append(route)
                    return  # The browser must time out; no message is delivered.
                if mail_result['success']:
                    route.fulfill(content_type='application/json', body='{"success":true,"message":"Test enquiry received."}')
                else:
                    route.fulfill(status=502, content_type='application/json', body='{"success":false,"message":"Please try again shortly."}')
            elif url.startswith(base + '/'):
                route.continue_()
            elif '/recaptcha/api.js' in url:
                requests.append(url)
                route.fulfill(content_type='application/javascript', body='window.grecaptcha={ready:cb=>cb(),execute:()=>{window.__qaCaptchaExecutions=(window.__qaCaptchaExecutions||0)+1;return new Promise(resolve=>setTimeout(()=>resolve("test-token"),400));}};')
            else:
                requests.append(url)
                route.fulfill(content_type='application/javascript', body='')

        def context(width=1440, height=1000, init='', motion='reduce'):
            ctx = browser.new_context(viewport={'width': width, 'height': height}, reduced_motion=motion, ignore_https_errors=True)
            ctx.route('**/*', route_request)
            # A new page's opaque about:blank document has no storage origin.
            # Catch only fixture setup errors, leaving application errors visible.
            ctx.add_init_script(CLOCK + 'try {' + init + '} catch (_) {}')
            ctx.on('page', lambda pg: pg.on('pageerror', lambda error: errors.append(str(error))))
            return ctx

        def scroll(pg, depth, elapsed=31000):
            pg.evaluate('(o)=>{window.__qaOffset=o.elapsed;window.scrollTo({top:(document.documentElement.scrollHeight-innerHeight)*o.depth,behavior:"instant"});}', {'depth': depth, 'elapsed': elapsed})
            pg.wait_for_timeout(100)

        def reject(pg):
            pg.locator('.nv-cookie [data-consent="none"]').click()
            expect(pg.locator('.nv-cookie')).to_be_hidden()

        # First visit, category controls, focus boundary, persistence and revocation.
        ctx = context(); pg = ctx.new_page(); pg.goto(base + '/')
        expect(pg.locator('.nv-cookie')).to_be_visible()
        expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
        assert not requests, requests
        pg.screenshot(path=str(args.output / 'cookie-desktop.png'))
        pg.locator('[data-preferences]').click()
        expect(pg.locator('#nv-preferences-title')).to_be_focused()
        expect(pg.locator('#nv-necessary')).to_be_checked()
        expect(pg.locator('#nv-necessary')).to_be_disabled()
        expect(pg.locator('#nv-analytics')).not_to_be_checked()
        pg.keyboard.press('Shift+Tab')
        expect(pg.locator('#nv-preferences-dialog [data-consent="all"]')).to_be_focused()
        pg.keyboard.press('Tab')
        expect(pg.locator('#nv-preferences-dialog [data-close]')).to_be_focused()
        pg.keyboard.press('Escape')
        expect(pg.locator('#nv-preferences-dialog')).to_be_hidden()
        expect(pg.locator('[data-preferences]')).to_be_focused()
        reject(pg); pg.reload()
        expect(pg.locator('.nv-cookie')).to_be_hidden()
        assert not requests
        pg.locator('[data-cookie-preferences]').click()
        pg.locator('#nv-analytics').check()
        pg.locator('[data-consent="custom"]').click()
        pg.wait_for_timeout(80)
        assert any('/gtag/js?' in url for url in requests)
        assert not any('/gtm.js?' in url for url in requests)
        assert pg.evaluate('NikkiConsent.allows("analytics") && !NikkiConsent.allows("marketing")')
        pg.locator('[data-cookie-preferences]').click()
        pg.locator('#nv-marketing').check()
        pg.locator('[data-consent="custom"]').click(); pg.wait_for_timeout(80)
        assert any('/gtm.js?' in url for url in requests)
        # A second tab observes revocation, including teardown of loaded tags.
        other = ctx.new_page(); other.goto(base + '/about-us')
        pg.evaluate('document.cookie="_ga=qa;path=/";document.cookie="_fbp=qa;path=/"')
        pg.evaluate('NikkiConsent.save({analytics:false,marketing:false})')
        pg.wait_for_function('window.NikkiConsent && !NikkiConsent.allows("analytics")')
        other.wait_for_function('window.NikkiConsent && !NikkiConsent.allows("analytics")')
        pg.wait_for_load_state('load'); other.wait_for_load_state('load')
        assert '_ga=' not in pg.evaluate('document.cookie') and '_fbp=' not in pg.evaluate('document.cookie')
        assert not pg.locator('script[src*="googletagmanager"]').count()
        ctx.close(); record('Consent categories, no pre-consent requests, persistence, keyboard focus and cross-tab revocation')

        # Cookie-only fallback when storage is blocked, and invalid/expired data.
        ctx = context(init="Storage.prototype.setItem=function(){throw new DOMException('Blocked','SecurityError')};")
        pg = ctx.new_page(); pg.goto(base + '/'); reject(pg); pg.reload()
        expect(pg.locator('.nv-cookie')).to_be_hidden(); ctx.close()
        for raw in ['broken-json', json.dumps({'version': 1, 'analytics': True, 'marketing': True, 'savedAt': 1})]:
            ctx = context(init=f'localStorage.setItem("nikki_cookie_consent",{json.dumps(raw)});')
            pg = ctx.new_page(); pg.goto(base + '/'); expect(pg.locator('.nv-cookie')).to_be_visible(); ctx.close()
        record('Blocked-storage cookie fallback and malformed/expired consent')

        for width, height in [(1440, 1000), (1024, 768), (768, 1024), (390, 844), (320, 740), (390, 480)]:
            ctx = context(width, height); pg = ctx.new_page(); pg.goto(base + '/')
            scroll(pg, .8, elapsed=1000)
            expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
            # The banner and lead invitation must never compete.
            scroll(pg, .81)
            expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
            reject(pg)
            threshold = .6 if width <= 1024 else .5
            scroll(pg, threshold - .01, elapsed=62000)
            expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
            scroll(pg, threshold + .01, elapsed=62000)
            expect(pg.locator('#nv-lead-dialog')).to_be_visible()
            expect(pg.locator('#nv-lead-title')).to_be_focused()
            pg.locator('.nv-lead-photo').evaluate('(img)=>img.decode()')
            pg.evaluate('document.fonts.ready')
            rect = pg.locator('.nv-lead').bounding_box()
            assert rect['x'] >= 0 and rect['x'] + rect['width'] <= width
            assert rect['y'] >= 0 and rect['y'] + rect['height'] <= height + 1
            assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert pg.locator('.nv-lead').evaluate('(e)=>e.scrollWidth<=e.clientWidth')
            pg.screenshot(path=str(args.output / f'lead-{width}-{height}.png'))
            form = pg.locator('.nv-form')
            trigger = form.locator('.nikki-dial-trigger')
            picker = pg.locator('#nv-lead-dialog .nikki-country-picker')
            search = picker.locator('[role="combobox"]')
            native = form.locator('[name="dial_code"]')
            for query in ['India', '+91']:
                trigger.click()
                expect(search).to_be_focused()
                assert not search.evaluate('(e)=>!!e.closest("[inert]")')
                search.fill(query)
                expect(picker.locator('[role="option"]').first).to_contain_text('India')
                search.press('Enter')
                expect(native).to_have_value('+91')
                expect(trigger).to_be_focused()
                expect(picker).to_be_hidden()
            assert form.evaluate('(e)=>new FormData(e).get("dial_code")') == '+91'
            trigger.click(); search.fill('+1')
            assert picker.locator('[role="option"]').count() > 1
            picker.get_by_role('option', name='Canada', exact=False).click()
            expect(native).to_have_value('+1')
            expect(trigger).to_have_attribute('aria-label', 'Country calling code: 🇨🇦 Canada (+1)')
            trigger.click(); search.fill('zz-no-such-country')
            expect(picker.locator('[role="option"]')).to_have_count(0)
            expect(picker.get_by_role('status')).to_contain_text('No countries found')
            search.press('Escape')
            expect(pg.locator('#nv-lead-dialog')).to_be_visible()
            expect(trigger).to_be_focused()
            trigger.click(); search.press('Tab')
            expect(pg.locator('#nv-phone')).to_be_focused()
            trigger.click(); search.press('Shift+Tab')
            expect(trigger).to_be_focused()
            trigger.click()
            bounds = picker.bounding_box()
            assert 0 <= bounds['x'] and bounds['x'] + bounds['width'] <= width, bounds
            assert 0 <= bounds['y'] and bounds['y'] + bounds['height'] <= height + 1, bounds
            pg.screenshot(path=str(args.output / f'country-search-{width}-{height}.png'))
            if width < 768:
                # Model a keyboard shrinking/panning the visual viewport while
                # the form's layout viewport keeps its original dimensions.
                for offset in [0, 80]:
                    pg.evaluate('''offset=>{
                        Object.defineProperty(visualViewport,'height',{configurable:true,value:280});
                        Object.defineProperty(visualViewport,'offsetTop',{configurable:true,value:offset});
                        visualViewport.dispatchEvent(new Event('resize'));
                    }''', offset)
                    expect(search).to_be_focused()
                    bounds = picker.bounding_box()
                    assert offset <= bounds['y'] and bounds['y'] + bounds['height'] <= offset + 280, bounds
                pg.evaluate('''()=>{
                    delete visualViewport.height; delete visualViewport.offsetTop;
                    visualViewport.dispatchEvent(new Event('resize'));
                }''')
            form.evaluate('(e)=>e.reset()')
            expect(native).to_have_value('+971')
            expect(trigger).to_contain_text('+971')
            expect(picker).to_be_hidden()
            # Close remains available even after a short viewport scrolls.
            pg.locator('.nv-lead').evaluate('(e)=>e.scrollTop=e.scrollHeight')
            pg.locator('#nv-lead-dialog [data-close]').first.click()
            expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
            assert pg.evaluate('window.scrollY > 0 && !document.documentElement.classList.contains("nv-modal-open")')
            scroll(pg, .9); expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
            pg.reload(); scroll(pg, .9); expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
            # Clear the session marker to simulate a returning browsing session.
            pg.evaluate('sessionStorage.clear()'); pg.reload(); scroll(pg, .9)
            expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
            ctx.close()
        record('Desktop/tablet/mobile timing and thresholds, viewport fit, searchable modal country codes, keyboard focus, reset, close, scroll restoration, session limit and seven-day cooldown')

        # Desktop access is always available, including during automatic cooldown.
        ctx = context(init=DENIED); pg = ctx.new_page(); pg.goto(base + '/')
        launcher = pg.locator('[data-open-lead]')
        expect(launcher).to_be_visible()
        floating = launcher.bounding_box(); whatsapp = pg.locator('#nikki-whatsapp').bounding_box()
        assert floating['y'] + floating['height'] < whatsapp['y']
        assert abs(floating['x'] + floating['width'] / 2 - whatsapp['x'] - whatsapp['width'] / 2) < 1
        launcher.click(); expect(pg.locator('#nv-lead-dialog')).to_be_visible()
        expect(launcher).to_be_hidden()
        rect = pg.locator('.nv-lead').bounding_box()
        assert rect['width'] <= 820 and rect['height'] < 640, rect
        pg.locator('#nv-name').fill('Keep my enquiry')
        pg.locator('#nv-email').fill('saved@example.com')
        pg.locator('#nv-service').select_option(label='Business Support')
        pg.locator('#nv-message').fill('Preserve these requirements when minimized.')
        pg.locator('[data-minimize]').click()
        expect(pg.locator('#nv-lead-dialog')).to_be_hidden(); expect(launcher).to_be_focused()
        assert not pg.evaluate('document.documentElement.classList.contains("nv-modal-open")')
        pg.screenshot(path=str(args.output / 'minimized-desktop.png'))
        scroll(pg, .9); expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
        launcher.click(); expect(pg.locator('#nv-name')).to_have_value('Keep my enquiry')
        expect(pg.locator('#nv-email')).to_have_value('saved@example.com')
        expect(pg.locator('#nv-service')).to_have_value('Business Support')
        expect(pg.locator('#nv-message')).to_have_value('Preserve these requirements when minimized.')
        pg.keyboard.press('Escape'); expect(launcher).to_be_focused()
        pg.reload(); expect(launcher).to_be_visible()
        scroll(pg, .9); expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
        launcher.click(); expect(pg.locator('#nv-lead-dialog')).to_be_visible()
        pg.mouse.click(5, 5); expect(launcher).to_be_focused()
        pg.goto(base + '/privacy-policy'); expect(launcher).to_be_visible()
        launcher.click(); expect(pg.locator('#nv-lead-dialog')).to_be_visible()
        pg.set_viewport_size({'width': 768, 'height': 1024})
        expect(pg.locator('[data-minimize]')).to_be_hidden()
        pg.keyboard.press('Escape'); expect(launcher).to_be_hidden()
        pg.set_viewport_size({'width': 1440, 'height': 1000}); expect(launcher).to_be_visible()
        ctx.close(); record('Compact desktop dialog, floating placement, minimize/reopen, preserved entries, cooldown access and responsive controls')

        # Backend contract, useful validation, pending lock, retries and success.
        requests.clear(); submissions.clear()
        ctx = context(init=DENIED); pg = ctx.new_page(); pg.goto(base + '/'); scroll(pg, .7)
        form = pg.locator('.nv-form'); button = form.locator('[type="submit"]')
        button.click()
        expect(pg.locator('#nv-name')).to_be_focused()
        assert form.locator('[aria-invalid="true"]').count() == 4
        assert not submissions and not requests
        pg.locator('#nv-name').fill('Visitor QA'); pg.locator('#nv-email').fill('bad-email')
        pg.locator('#nv-phone').fill('abcdefg'); button.click()
        expect(pg.locator('#nv-email-error')).to_be_visible(); expect(pg.locator('#nv-phone-error')).to_be_visible()
        pg.locator('#nv-email').fill('qa@example.com')
        form.locator('.nikki-dial-trigger').click()
        search = pg.locator('#nv-lead-dialog .nikki-country-search')
        search.fill('India'); search.press('Enter')
        pg.locator('#nv-phone').fill('9876543210'); pg.locator('#nv-company').fill('QA Company')
        pg.locator('#nv-service').select_option(label='Corporate Compliance')
        pg.locator('#nv-message').fill('Test only. Do not deliver.')
        pg.wait_for_function('window.grecaptcha && !window.__qaCaptchaExecutions')
        mail_result['success'] = False; button.click()
        expect(button).to_be_disabled(); expect(button).to_have_attribute('aria-busy', 'true')
        form.evaluate('(e)=>{e.requestSubmit();e.requestSubmit();}')
        expect(form.locator('.enquiry-status')).to_have_attribute('data-state', 'error')
        expect(button).to_be_enabled(); expect(pg.locator('#nv-name')).to_have_value('Visitor QA')
        assert len(submissions) == 1
        assert pg.evaluate('localStorage.getItem("nikki_lead_submitted")') is None
        mail_result['success'] = True; button.click()
        expect(pg.locator('.nv-success')).to_be_visible(); expect(pg.locator('.nv-success')).to_be_focused()
        assert len(submissions) == 2
        for value in ['consultation-popup', 'QA Company', 'Corporate Compliance', '+91', '9876543210', 'test-token']:
            assert value in submissions[-1], value
        assert not pg.evaluate('dataLayer.some(e=>e.event==="generate_lead")')
        assert pg.evaluate('localStorage.getItem("nikki_lead_submitted")') == 'true'
        pg.screenshot(path=str(args.output / 'success.png'))
        pg.get_by_role('button', name='Continue Exploring').click()
        pg.evaluate('sessionStorage.clear();localStorage.removeItem("nikki_lead_last_shown")'); pg.reload(); scroll(pg, .9)
        expect(pg.locator('#nv-lead-dialog')).to_be_hidden(); ctx.close()
        record('Validation, country codes, multipart endpoint contract, loading lock, duplicate prevention, retry, success and permanent suppression')

        # Shorten only deadline timers; token acquisition and delivery remain
        # controlled fixtures so a stalled service cannot leave the form busy.
        deadlines = '''const nativeTimeout=window.setTimeout;
window.setTimeout=(callback,delay,...args)=>nativeTimeout(callback,delay===10000?800:delay===45000?900:delay,...args);'''
        ctx = context(init=DENIED + deadlines); pg = ctx.new_page(); pg.goto(base + '/')
        pg.locator('[data-open-lead]').click()
        pg.locator('#nv-name').fill('Timeout QA'); pg.locator('#nv-email').fill('qa@example.com')
        pg.locator('#nv-phone').fill('501234567'); pg.locator('#nv-service').select_option(index=1)
        pg.wait_for_function('window.grecaptcha && !window.__qaCaptchaExecutions')
        pg.evaluate('() => { grecaptcha.execute=()=>new Promise(()=>{}); }')
        before_timeout = len(submissions)
        form = pg.locator('.nv-form'); button = form.locator('[type="submit"]')
        button.click(); expect(form.locator('.enquiry-status')).to_contain_text('Verification is taking too long')
        expect(button).to_be_enabled(); expect(pg.locator('#nv-name')).to_have_value('Timeout QA')
        assert len(submissions) == before_timeout
        pg.evaluate('() => { grecaptcha.execute=()=>Promise.resolve("test-token"); }')
        mail_result['hang'] = True
        button.click(); expect(form.locator('.enquiry-status')).to_contain_text('Delivery has not been confirmed')
        expect(button).to_be_enabled(); expect(button).not_to_have_attribute('aria-busy', 'true')
        expect(pg.locator('#nv-name')).to_have_value('Timeout QA')
        assert pg.evaluate('localStorage.getItem("nikki_lead_submitted")') is None
        for route in stalled_routes:
            route.abort()
        stalled_routes.clear()
        ctx.close(); mail_result['hang'] = False
        record('CAPTCHA warms while typing without minting a token; verification and request deadlines retain entries and never show false success')

        # Every public template mounts once; existing form pickers stay intact.
        ctx = context(init=DENIED); pg = ctx.new_page()
        pages = sorted(ROOT.glob('*.html')) + sorted((ROOT / 'blog').glob('*.html'))
        for path in pages:
            pg.goto(base + '/' + path.relative_to(ROOT).as_posix())
            expect(pg.locator('#nikki-visitors')).to_have_count(1)
            expect(pg.locator('[data-cookie-preferences]')).to_have_count(1)
            assert pg.locator('form[data-enquiry-form]').count() == pg.locator('.nikki-phone').count()
        for path in ['contact-us', 'privacy-policy', 'terms-and-conditions', 'refund-cancellation-policy', '404.html']:
            pg.goto(base + '/' + path); scroll(pg, .9)
            expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
            pg.locator('[data-cookie-preferences]').click(); expect(pg.locator('#nv-preferences-dialog')).to_be_visible()
            pg.keyboard.press('Escape')
        ctx.close(); record(f'All {len(pages)} HTML pages and excluded-page behavior')

        # The original contact form retains its searchable picker and delivery.
        ctx = context(init=DENIED); pg = ctx.new_page(); pg.goto(base + '/contact-us')
        original = pg.locator('form[data-enquiry-form="contact-us"]')
        original.locator('.nikki-dial-trigger').click()
        picker = pg.locator('.nikki-country-picker:not([hidden])')
        picker.locator('[role="combobox"]').fill('India')
        picker.locator('[role="combobox"]').press('Enter')
        expect(original.locator('[name="dial_code"]')).to_have_value('+91')
        original.locator('[name="name"]').fill('Existing Form QA')
        original.locator('[name="phone"]').fill('9876543210')
        original.locator('[name="email"]').fill('qa@example.com')
        original.locator('[name="interest"]').select_option('UAE')
        original.locator('[type="submit"]').click()
        expect(original.locator('#result')).to_have_attribute('data-state', 'success')
        expect(original.locator('[name="dial_code"]')).to_have_value('+971')
        assert pg.evaluate('localStorage.getItem("nikki_lead_submitted")') == 'true'
        ctx.close(); record('Original contact form search, submission, reset and shared suppression')

        # Animated opening, focus trap, and click-outside close with wheel input.
        ctx = context(init=DENIED, motion='no-preference'); pg = ctx.new_page(); pg.goto(base + '/')
        scroll(pg, .7); expect(pg.locator('#nv-lead-dialog')).to_be_visible()
        pg.keyboard.press('Tab'); expect(pg.locator('#nv-lead-dialog [data-minimize]')).to_be_focused()
        pg.mouse.move(10, 10); pg.mouse.wheel(0, 300); pg.wait_for_timeout(350)
        assert pg.evaluate('window.scrollY') == 0
        pg.mouse.click(5, 5); expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
        assert pg.evaluate('window.scrollY > 0')
        pg.evaluate('sessionStorage.clear();localStorage.setItem("nikki_lead_last_shown",String(Date.now()-8*86400000))')
        pg.reload(); scroll(pg, .8); expect(pg.locator('#nv-lead-dialog')).to_be_visible()
        pg.keyboard.press('Escape'); expect(pg.locator('#nv-lead-dialog')).to_be_hidden()
        ctx.close(); record('Animated dialogs, focus trap, backdrop close, wheel lock and cooldown expiry')
        assert not errors, errors
        browser.close()

    report = {'status': 'pass', 'checks': checks, 'page_errors': errors, 'mail': 'mocked; no messages sent', 'tracking': 'mocked; no events delivered'}
    (args.output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
