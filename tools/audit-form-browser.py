#!/usr/bin/env python3
"""Exercise every enquiry form on desktop/mobile with CAPTCHA and mail mocked."""
import argparse
import importlib.util
import json
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('form_inventory', ROOT / 'tools/audit-forms.py')
catalog = importlib.util.module_from_spec(spec)
spec.loader.exec_module(catalog)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8765')
    parser.add_argument('--browser', default='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    parser.add_argument('--output', type=Path, default=Path('/tmp/nikki-form-audit'))
    parser.add_argument('--popup-only', action='store_true', help='Focused follow-up after page forms have already passed.')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    entries = catalog.inventory()
    errors, results, submissions = [], [], []
    state = {'fail': False, 'server_email_error': False}
    base = args.base_url.rstrip('/')

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.browser, headless=True)

        def route_request(route):
            url = route.request.url
            if '/assets/mail/send-enquiry.php' in url:
                submissions.append(route.request.post_data_buffer.decode())
                if state['server_email_error']:
                    route.fulfill(status=422, content_type='application/json', body=json.dumps({'success': False, 'message': 'Did you mean visitor@gmail.com?', 'suggestion': 'visitor@gmail.com', 'errors': {'email': 'Did you mean visitor@gmail.com?'}}))
                elif state['fail']:
                    route.fulfill(status=502, content_type='application/json', body='{"success":false,"message":"Delivery failed. Please try again."}')
                else:
                    route.fulfill(content_type='application/json', body='{"success":true,"message":"Enquiry delivered."}')
            elif '/recaptcha/api.js' in url:
                route.fulfill(content_type='application/javascript', body='window.grecaptcha={ready:cb=>cb(),execute:()=>new Promise(resolve=>setTimeout(()=>resolve("fixture-token"),100))};')
            elif url.startswith(base + '/'):
                route.continue_()
            else:
                route.fulfill(body='')

        def context(width, height=None):
            ctx = browser.new_context(viewport={'width': width, 'height': height or (960 if width > 767 else 844)}, reduced_motion='reduce')
            ctx.route('**/*', route_request)
            # Opaque about:blank documents cannot access storage; this guard is
            # only for fixture setup, leaving application exceptions observable.
            ctx.add_init_script("try {localStorage.setItem('nikki_cookie_consent',JSON.stringify({version:1,necessary:true,analytics:false,marketing:false,savedAt:Date.now()}));sessionStorage.setItem('nikki_lead_shown','true');} catch (_) {}")
            ctx.on('page', lambda pg: pg.on('pageerror', lambda error: errors.append(str(error))))
            return ctx

        def populate(form):
            for field in form.locator('[required]').all():
                name = field.get_attribute('name')
                if field.get_attribute('readonly') is not None:
                    continue
                tag = field.evaluate('(el)=>el.tagName')
                if field.get_attribute('type') == 'checkbox':
                    field.check()
                elif tag == 'SELECT':
                    value = field.locator('option').evaluate_all('(options)=>options.find(o=>o.value).value')
                    field.select_option(value)
                else:
                    field.fill({'name': 'Form Audit', 'phone': '501234567', 'email': 'visitor@gamil.com'}.get(name, 'Consulting'))

        def exercise(pg, form, name, width):
            before = len(submissions)
            form.evaluate('(form)=>form.requestSubmit()')
            assert form.locator('[aria-invalid="true"]').count() > 0, name
            assert len(submissions) == before
            populate(form)
            form.locator('[name="phone"]').fill('123456789012345')
            form.evaluate('(form)=>form.requestSubmit()')
            expect(form.locator('[name="phone"]')).to_have_attribute('aria-invalid', 'true')
            form.locator('[name="phone"]').fill('501234567')
            form.evaluate('(form)=>form.requestSubmit()')
            expect(form.locator('[name="email"]')).to_have_attribute('aria-invalid', 'true')
            expect(form.locator('.enquiry-email-suggestion')).to_have_text('visitor@gmail.com')
            assert form.locator('[name="email"]').input_value() == 'visitor@gamil.com'
            assert len(submissions) == before
            if name == 'consultation-popup':
                assert pg.locator('.nv-lead').evaluate('(el)=>el.scrollWidth <= el.clientWidth'), (width, 'popup error overflow')
                pg.screenshot(path=str(args.output / f'popup-email-suggestion-{width}.png'))
            form.locator('.enquiry-email-suggestion').click()
            expect(form.locator('[name="email"]')).to_have_value('visitor@gmail.com')
            if name == 'consultation-popup':
                company = form.locator('[name="company_name"]')
                expect(company).to_have_attribute('required', '')
                for value in ('', '   '):
                    company.fill(value)
                    form.evaluate('(form)=>form.requestSubmit()')
                    expect(company).to_have_attribute('aria-invalid', 'true')
                    expect(form.locator('#nv-company-error')).to_be_visible()
                    assert len(submissions) == before, 'Missing company must never trigger submission'
                company.fill('Audit Company')
            if width < 768:
                assert form.locator('[name="email"]').evaluate('(el)=>parseFloat(getComputedStyle(el).fontSize)') >= 16
                assert form.locator('[name="phone"]').evaluate('(el)=>parseFloat(getComputedStyle(el).fontSize)') >= 16
            state['fail'] = True
            form.evaluate('(form)=>form.requestSubmit()')
            expect(form.locator('[data-state="error"]')).to_contain_text('Delivery failed')
            expect(form.locator('[type="submit"]')).to_be_enabled()
            expect(form.locator('[name="name"]')).to_have_value('Form Audit')
            state['fail'] = False
            requests_expected = 2
            if name == 'consultation-popup' and width == 1440:
                state['server_email_error'] = True
                form.evaluate('(form)=>form.requestSubmit()')
                expect(form.locator('.enquiry-email-suggestion')).to_have_text('visitor@gmail.com')
                expect(form.locator('[type="submit"]')).to_be_enabled()
                form.locator('.enquiry-email-suggestion').click()
                state['server_email_error'] = False
                requests_expected += 1
            form.evaluate('(form)=>{form.requestSubmit();form.requestSubmit();form.requestSubmit();}')
            expect(form.locator('[data-state="success"]')).to_contain_text('Enquiry delivered')
            assert len(submissions) == before + requests_expected, (name, len(submissions) - before)
            expect(form.locator('[type="submit"]')).to_be_disabled()
            form.evaluate('(form)=>form.requestSubmit()')
            assert len(submissions) == before + requests_expected
            expect(form.locator('[name="email"]')).to_have_value('')
            assert form.locator('[aria-invalid="true"]').count() == 0
            assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth'), (name, width, 'horizontal overflow')
            results.append({'form': name, 'width': width, 'status': 'pass'})

        for width in (() if args.popup_only else (1440, 390)):
            ctx = context(width)
            pg = ctx.new_page()
            for entry in entries:
                if not entry['page'].endswith('.html'):
                    continue
                pg.goto(base + '/' + entry['page'])
                form = pg.locator('form[data-enquiry-form]').first
                exercise(pg, form, entry['form_id'], width)
            ctx.close()
            print(f'PASS: all 40 page forms at {width}px: validation, suggestions, failed delivery, retry, repeated clicks, success/reset.', flush=True)

        for width in (1440, 768, 390, 320):
            ctx = context(width, 568 if width == 320 else None); pg = ctx.new_page(); pg.goto(base + '/')
            # Mobile has no floating launcher, but uses the same dialog open path.
            pg.locator('[data-open-lead]').evaluate('(button)=>button.click()')
            expect(pg.locator('#nv-lead-dialog')).to_be_visible()
            form = pg.locator('.nv-form')
            photo = pg.locator('.nv-lead-photo')
            assert photo.get_attribute('src') == '/assets/images/locations/uae/dubai-mainland/museum-of-the-future-640.webp'
            assert photo.evaluate('(img)=>img.decode().then(()=>img.naturalWidth>0)')
            assert 'chapter' not in pg.locator('.nv-lead').inner_text().lower()
            pg.screenshot(path=str(args.output / f'popup-{width}.png'), full_page=False)
            footer_beige = 'rgb(248, 236, 221)'  # #f8ecdd from footer-v2.css
            assert pg.locator('.nv-lead-story').evaluate('(el)=>getComputedStyle(el).backgroundColor') == 'rgb(216, 194, 166)'
            assert pg.locator('.nv-lead').evaluate('(el)=>getComputedStyle(el).backgroundColor') == footer_beige
            assert 'Marcellus' in pg.locator('#nv-lead-title').evaluate('(el)=>getComputedStyle(el).fontFamily')
            assert 'Montserrat' in form.evaluate('(el)=>getComputedStyle(el).fontFamily')
            exercise(pg, form, 'consultation-popup', width)
            expect(pg.locator('.nv-success')).to_be_visible()
            pg.screenshot(path=str(args.output / f'popup-success-{width}.png'))
            ctx.close()
        assert not errors, errors
        browser.close()
    report = {'status': 'pass', 'external_delivery': False, 'checks': results, 'javascript_errors': errors}
    (args.output / 'report.json').write_text(json.dumps(report, indent=2))
    print(f'PASS: {len(results)} responsive form runs; screenshots and report in {args.output}.')


if __name__ == '__main__':
    main()
