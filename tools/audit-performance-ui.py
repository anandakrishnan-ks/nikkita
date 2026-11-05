#!/usr/bin/env python3
"""Compare the optimized site with an unchanged local copy in the same Chrome.

Requires Pillow and Playwright. Serve both copies with the Apache routing rules.
Google Fonts in the original are fulfilled with their identical retained files
for stable visual comparisons. This is not a performance measurement. All mail
and CAPTCHA requests are mocked; no enquiry is delivered.
"""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlsplit

from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', required=True)
    parser.add_argument('--after', required=True)
    parser.add_argument('--output', type=Path, default=Path('/tmp/nikki-performance-ui-audit'))
    parser.add_argument('--browser', default=CHROME)
    parser.add_argument('--quick', action='store_true', help='Compare the homepage and representative templates only.')
    parser.add_argument('--retry-report', type=Path, help='Rerun failed page/viewport pairs and merge them into a previous report.')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    fonts = json.loads((ROOT / 'tools/font-sources.json').read_text())
    font_css = {}
    for item in fonts['stylesheets'].values():
        text = (ROOT / item['source']).read_text()
        for url, font in fonts['fonts'].items():
            text = text.replace('/' + font['path'], url)
        font_css[tuple(parse_qsl(urlsplit(item['google_stylesheet']).query))] = text
    files = sorted(ROOT.glob('*.html')) + sorted((ROOT / 'blog').glob('*.html'))
    representatives = {'index.html', 'about-us.html', 'contact-us.html',
        'accounting-bookkeeping.html', 'pricing.html', 'business-setup-uae.html',
        'saudi-arabia.html', 'bahrain.html', 'dmcc.html', 'blogs.html',
        'blog/saudi-ai-market-entry.html'}
    cases = [(p, width) for p in files for width in (390, 1440)
             if not args.quick or p.relative_to(ROOT).as_posix() in representatives]
    if not args.quick:
        cases += [(p, width) for p in files if p.relative_to(ROOT).as_posix() in representatives
                  for width in (360, 412, 768, 1024)]
    previous = json.loads(args.retry_report.read_text()) if args.retry_report else None
    if previous:
        cases = [(p,width) for p,width in cases if any(
            item['case'].startswith(p.relative_to(ROOT).as_posix().replace('/','__')+'-'+str(width)+'-')
            for item in previous['failures'])]
    results, failures = [], []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.browser, headless=True)
        for number, (source, width) in enumerate(cases, 1):
            relative = source.relative_to(ROOT).as_posix()
            canonical = re.search(r'<link[^>]+rel="canonical"[^>]+href="([^"]+)"', source.read_text())
            public_path = urlsplit(canonical[1]).path if canonical else '/' + relative
            if relative == '404.html':
                public_path = '/404.html'
            captures = {}
            page_errors = []
            for mode, base in [('before', args.before.rstrip('/')), ('after', args.after.rstrip('/'))]:
                context = browser.new_context(viewport={'width': width, 'height': 1000 if width >= 1024 else 844},
                    device_scale_factor=1, reduced_motion='reduce', has_touch=True, ignore_https_errors=True)

                def route_request(route):
                    url = route.request.url
                    if '/recaptcha/api.js' in url:
                        route.fulfill(content_type='application/javascript', body='window.grecaptcha={ready:cb=>cb(),execute:()=>Promise.resolve("visual-audit-token")};')
                    elif '/assets/mail/send-enquiry.php' in url:
                        route.fulfill(content_type='application/json', body='{"success":true,"message":"Test only."}')
                    elif url.startswith(base + '/'):
                        route.continue_()
                    elif 'fonts.googleapis.com/' in url:
                        route.fulfill(content_type='text/css', body=font_css[tuple(parse_qsl(urlsplit(url).query))])
                    elif url in fonts['fonts']:
                        route.fulfill(content_type='font/woff2', path=str(ROOT / fonts['fonts'][url]['path']))
                    else:
                        route.abort()

                context.route('https://**/*', route_request)
                page = context.new_page()
                page.on('pageerror', lambda error: page_errors.append(str(error)))
                page.goto(base + public_path, wait_until='load')
                page.add_style_tag(content='*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}html{scroll-behavior:auto!important}')
                page.evaluate('''async () => {
                    const slider=document.querySelector('.hero-slide-container')?.swiper;
                    if(slider){slider.autoplay.stop();slider.slideToLoop(0,0);}
                    document.querySelectorAll('img').forEach(image=>image.loading='eager');
                    document.querySelectorAll('[data-home-reveal]').forEach(element=>element.classList.add('is-visible'));
                    await Promise.all([...document.images].map(image=>image.decode().catch(()=>{})));
                    await document.fonts.ready;
                    window.scrollTo(0,document.documentElement.scrollHeight);
                }''')
                page.wait_for_timeout(2200 if relative == 'index.html' else 80)
                if relative == 'index.html':
                    expected=re.findall(r'<span class="counter">([^<]+)</span>',source.read_text())
                    page.wait_for_function("expected=>[...document.querySelectorAll('.counter')].every((e,i)=>e.textContent.trim()===expected[i])",arg=expected)
                page.evaluate('window.scrollTo(0,0)')

                def capture(name):
                    page.wait_for_timeout(40)
                    state = page.evaluate('''() => ({
                        width:document.documentElement.scrollWidth,height:document.documentElement.scrollHeight,
                        h1:document.querySelectorAll('h1').length,
                        brokenImages:[...document.images].filter(e=>!e.complete||!e.naturalWidth).map(e=>e.alt),
                        forms:[...document.forms].map(f=>[...f.elements].map(e=>[e.name,e.type,e.required])),
                        elements:[...document.querySelectorAll('h1,h2,h3,h4,p,a,button,img,i,li,input,select,textarea,summary')]
                            .filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height})
                            .map(e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return {
                                tag:e.tagName,text:e.tagName==='IMG'?e.alt:e.innerText,
                                x:Math.round(r.x*100)/100,y:Math.round(r.y*100)/100,
                                w:Math.round(r.width*100)/100,h:Math.round(r.height*100)/100,
                                font:s.font,color:s.color,background:s.backgroundColor,objectFit:s.objectFit,objectPosition:s.objectPosition
                            }})
                    })''')
                    png = page.screenshot(full_page=True, animations='disabled')
                    return {'state': state, 'png': png, 'name': name}

                captures[mode] = [capture('page')]
                if relative == 'index.html' and width in (390, 1440):
                    for index in (1, 2):
                        page.evaluate('(index)=>document.querySelector(".hero-slide-container").swiper.slideToLoop(index,0)', index)
                        captures[mode].append(capture('slide-' + str(index + 1)))
                    page.evaluate('document.querySelector(".hero-slide-container").swiper.slideToLoop(0,0)')
                if relative in {'index.html','contact-us.html'} and width in (390, 1440):
                    page.locator('.sidebar-icon a').first.click()
                    captures[mode].append(capture('open-menu'))
                context.close()

            for old, new in zip(captures['before'], captures['after']):
                key = relative.replace('/', '__') + '-' + str(width) + '-' + old['name']
                a = Image.open(BytesIO(old['png'])).convert('RGB')
                b = Image.open(BytesIO(new['png'])).convert('RGB')
                def same_layout(a, b, key=''):
                    if isinstance(a, dict) and isinstance(b, dict):
                        return a.keys() == b.keys() and all(same_layout(value,b[name],name) for name,value in a.items())
                    if isinstance(a, list) and isinstance(b, list):
                        return len(a) == len(b) and all(same_layout(x,y,key) for x,y in zip(a,b))
                    if type(a) in (int,float) and type(b) in (int,float):
                        # Intrinsic auto-size rounding can differ by 1/64 CSS
                        # pixel from an explicit reserved size. Allow 0.1 px;
                        # the document's rounded integer height may differ by 1.
                        return abs(a-b) <= (1 if key == 'height' else 0.1)
                    return a == b

                geometry_matches = same_layout(old['state'],new['state'])
                if a.width == b.width and abs(a.height-b.height) <= 1:
                    # The browser rounds the full-page screenshot height to an
                    # integer. Compare the shared area when that rounding adds
                    # one bottom-edge row; measured element geometry still gates.
                    bounds=(0,0,a.width,min(a.height,b.height))
                    difference=ImageChops.difference(a.crop(bounds),b.crop(bounds))
                else:
                    difference=None
                mean = max(ImageStat.Stat(difference).mean) if difference else None
                # Small rasterization differences after minifying CSS/subsetting
                # fonts are acceptable; every measured layout/style must agree.
                passed = geometry_matches and mean is not None and mean <= 0.75 and not page_errors
                record = {'case': key, 'passed': passed, 'geometry_matches': geometry_matches,
                          'mean_channel_difference_0_255': mean, 'page_errors': page_errors}
                results.append(record)
                if not passed:
                    failures.append(record)
                    (args.output / (key + '-before.png')).write_bytes(old['png'])
                    (args.output / (key + '-after.png')).write_bytes(new['png'])
                    (args.output / (key + '-states.json')).write_text(json.dumps({'before':old['state'],'after':new['state']},indent=2))
                    print('Mismatch:', key, 'geometry', geometry_matches, 'pixel mean', mean, flush=True)
                elif relative == 'index.html' and old['name'] == 'page' and width in (390,1440):
                    (args.output / (key + '-after.png')).write_bytes(new['png'])
            if number % 10 == 0 or number == len(cases):
                print('Compared', number, '/', len(cases), 'page/viewport pairs;', len(failures), 'mismatches.', flush=True)
        browser.close()

    if previous:
        combined={item['case']:item for item in previous['results']}
        combined.update({item['case']:item for item in results})
        results=list(combined.values())
        failures=[item for item in results if not item['passed']]
    report = {'comparisons': len(results), 'page_viewport_pairs': previous['page_viewport_pairs'] if previous else len(cases),
              'tolerances': {'element_geometry_css_px':0.1,'document_height_rounding_px':1,'mean_channel_difference_0_255':0.75},
              'failures': failures, 'results': results}
    (args.output / 'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Compared',len(results),'rendered page/interaction states; failures:',len(failures),flush=True)
    if failures:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
