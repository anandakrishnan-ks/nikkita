#!/usr/bin/env python3
"""Verify the Diwali homepage and preview in Chrome, with external requests blocked.

No shared files are changed. Report and screenshots default to /tmp/nikki-diwali-audit.
Requires the existing development Playwright and Pillow dependencies.
"""
import argparse
import gzip
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
INSTRUMENT = r"""
window.__diwaliFrames=0;window.__diwaliPending=new Set();window.__diwaliListeners=[];
window.__diwaliCosts={total:0,max:0};window.__diwaliShifts=[];window.__qaHidden=false;
Object.defineProperty(document,'hidden',{configurable:true,get:()=>window.__qaHidden});
const realRaf=window.requestAnimationFrame.bind(window),realCancel=window.cancelAnimationFrame.bind(window);
window.requestAnimationFrame=function(cb){let id;id=realRaf(t=>{
  window.__diwaliPending.delete(id);
  if(cb.name==='draw'){
    const before=performance.now();window.__diwaliFrames++;cb(t);
    const cost=performance.now()-before;window.__diwaliCosts.total+=cost;
    window.__diwaliCosts.max=Math.max(window.__diwaliCosts.max,cost);
  }else cb(t);
});if(cb.name==='draw')window.__diwaliPending.add(id);return id;};
window.cancelAnimationFrame=function(id){window.__diwaliPending.delete(id);return realCancel(id);};
const add=EventTarget.prototype.addEventListener,remove=EventTarget.prototype.removeEventListener;
EventTarget.prototype.addEventListener=function(type,fn,opts){
  if(new Error().stack.includes('/assets/js/diwali.js')&&!(opts&&opts.once))
    window.__diwaliListeners.push({target:this,type,fn});
  return add.call(this,type,fn,opts);
};
EventTarget.prototype.removeEventListener=function(type,fn,opts){
  window.__diwaliListeners=window.__diwaliListeners.filter(x=>!(x.target===this&&x.type===type&&x.fn===fn));
  return remove.call(this,type,fn,opts);
};
new PerformanceObserver(list=>{for(const e of list.getEntries()){
  if(!e.hadRecentInput)window.__diwaliShifts.push({at:e.startTime,value:e.value});
}}).observe({type:'layout-shift',buffered:true});
window.addEventListener('load',()=>{
  const first=[...document.querySelectorAll('header a[href]')].find(el=>el.getClientRects().length&&el.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}));
  if(first){first.dataset.diwaliTestFocus='true';first.focus({preventScroll:true});}
  // Layout metrics exclude the homepage's existing 24px reveal transforms.
  window.__beforeAccentRects=['header.header-wrap','.hero-slide-container','.home-services .home-eyebrow','.home-services h2','.home-founder-copy .home-eyebrow','.home-founder-copy h2'].map(selector=>{const el=document.querySelector(selector);return {selector,rect:{x:el.offsetLeft,y:el.offsetTop,width:el.offsetWidth,height:el.offsetHeight}};});
},{once:true});
"""


def verify_copy():
    def normalize_brand_images(source):
        # Sharing artwork can change while the archived homepage stays exact.
        source = re.sub(r'nikki-advisory-(?:og|x)(?:-beige-gold-\d{8})?\.jpg', 'NIKKI_WIDE_IMAGE', source)
        return re.sub(r'nikki-advisory-square(?:-beige-gold-\d{8})?\.jpg', 'NIKKI_SQUARE_IMAGE', source)

    original = (ROOT / 'index-copy.html').read_text()
    homepage = (ROOT / 'index.html').read_text()
    preview = (ROOT / 'index-diwali.html').read_text()
    assert preview.count('name="robots" content="noindex, nofollow"') == 1
    assert '<link rel="canonical" href="https://nikkiadvisory.com/" />' in preview
    robots = re.search(r'<meta name="robots"[^>]+>', original).group()
    assert re.search(r'<meta name="robots"[^>]+>', homepage).group() == robots
    for source in (homepage, preview):
        assert source.count('/assets/css/diwali.css?') == source.count('/assets/js/diwali.js?') == 1
        base = re.sub(r'    <!-- Diwali[^\n]+-->\n    <link[^\n]+/diwali\.css[^\n]+\n', '', source)
        base = re.sub(r'    <script defer src="/assets/js/diwali\.js[^\n]+\n', '', base)
        base = re.sub(r'<meta name="robots"[^>]+>', robots, base)
        assert normalize_brand_images(base) == normalize_brand_images(original), 'Seasonal homepage base has drifted from the standard backup.'
    sitemap = (ROOT / 'sitemap.xml').read_text()
    assert 'index-diwali' not in sitemap and 'index-copy' not in sitemap
    total = sum(len(gzip.compress((ROOT / p).read_bytes())) for p in ('assets/css/diwali.css', 'assets/js/diwali.js'))
    assert total < 15 * 1024, total
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://127.0.0.1:8765')
    parser.add_argument('--page', choices=('index.html', 'index-diwali.html'), default='index.html')
    parser.add_argument('--browser', default=CHROME)
    parser.add_argument('--output', type=Path, default=Path('/tmp/nikki-diwali-audit'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    total = verify_copy()
    base = args.base_url.rstrip('/')
    page_path = '/' + args.page
    checks, errors, costs = [], [], []

    def record(message):
        checks.append(message)
        print('PASS: ' + message, flush=True)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=args.browser, headless=True)

        def context(width=1440, reduced=False, consent=True, date='2026-11-05T12:00:00Z', enabled=True, blocked=False, dpr=3, seen=False, defer_cookie=True, touches=True, preferences_first=False):
            ctx = browser.new_context(viewport={'width': width, 'height': 960 if width == 1440 else 850},
                                      reduced_motion='reduce' if reduced else 'no-preference',
                                      device_scale_factor=dpr, has_touch=width <= 767, ignore_https_errors=True)
            def route_request(route):
                url = route.request.url
                if urlsplit(url).path == '/assets/js/diwali.js' and (not enabled or not defer_cookie or not touches):
                    source = (ROOT / 'assets/js/diwali.js').read_text()
                    if not enabled: source = source.replace('var ENABLE_DIWALI_THEME = true;', 'var ENABLE_DIWALI_THEME = false;')
                    if not defer_cookie: source = source.replace('var DEFER_COOKIE_BANNER = true;', 'var DEFER_COOKIE_BANNER = false;')
                    if not touches: source = source.replace('pageEdition: true, heroLights: true, headerHairline: true, ctaGlow: true', 'pageEdition: false, heroLights: false, headerHairline: false, ctaGlow: false')
                    route.fulfill(content_type='application/javascript', body=source)
                elif url.startswith(base + '/'):
                    route.continue_()
                else:
                    route.fulfill(body='')
            ctx.route('**/*', route_request)
            fixture = "const NativeDate=Date;const fixed=NativeDate.parse(" + json.dumps(date) + ");window.Date=class extends NativeDate{constructor(...a){super(...(a.length?a:[fixed]));}static now(){return fixed;}};"
            if consent:
                fixture += "try{localStorage.setItem('nikki_cookie_consent',JSON.stringify({version:1,necessary:true,analytics:false,marketing:false,savedAt:Date.now()}));}catch(_){}"
            fixture += "try{sessionStorage.setItem('nikki_lead_shown','true');}catch(_){}"
            if seen: fixture += "try{sessionStorage.setItem('nk_diwali_seen_2026','true');}catch(_){}"
            if blocked:
                fixture += "Storage.prototype.getItem=function(){throw new DOMException('Blocked','SecurityError')};Storage.prototype.setItem=function(){throw new DOMException('Blocked','SecurityError')};"
            if preferences_first:
                fixture += "window.addEventListener('load',()=>document.dispatchEvent(new CustomEvent('nikki:open-preferences')),{once:true});"
            ctx.add_init_script(fixture + INSTRUMENT)
            ctx.on('page', lambda pg: pg.on('pageerror', lambda error: errors.append(str(error))))
            return ctx

        def opening(pg):
            pg.goto(base + page_path)
            expect(pg.locator('.nk-diwali-overlay')).to_be_visible()
            expect(pg.locator('.nk-diwali-skip')).to_be_focused()
            assert pg.locator('.nk-diwali-overlay').get_attribute('role') == 'dialog'
            assert pg.locator('.nk-diwali-overlay').get_attribute('aria-label') == 'Diwali greeting'

        def cleaned(pg):
            expect(pg.locator('.nk-diwali-overlay')).to_have_count(0)
            assert pg.locator('.nk-diwali-canvas').count() == 0
            assert not pg.evaluate('document.documentElement.classList.contains("nk-diwali-scroll-locked")')
            assert not pg.evaluate('document.documentElement.classList.contains("nk-diwali-cookie-deferred")')
            assert pg.evaluate('window.__diwaliPending.size') == 0
            assert pg.evaluate('window.__diwaliListeners.length') == 0
            before = pg.evaluate('window.__diwaliFrames')
            pg.wait_for_timeout(120)
            assert before == pg.evaluate('window.__diwaliFrames')

        # Disabled preview must be visually identical to the original, with no
        # layout/content changes left behind by the seasonal CSS.
        ctx = context(reduced=True, enabled=False, dpr=1); images = []
        for name in ('index-copy.html', 'index.html', 'index-diwali.html'):
            pg = ctx.new_page(); pg.goto(base + '/' + name); pg.evaluate('document.fonts.ready')
            pg.locator('header img').evaluate_all('(images)=>Promise.all(images.map(img=>img.decode().catch(()=>{})))')
            pg.evaluate('document.querySelectorAll(".swiper-container").forEach(el=>el.swiper&&el.swiper.autoplay.stop())')
            pg.wait_for_timeout(250)
            pg.screenshot(path=str(args.output / (name + '-plain.png')), animations='disabled')
            images.append(Image.open(args.output / (name + '-plain.png')).convert('RGB'))
            assert pg.locator('.nk-diwali-overlay, .nk-diwali-hero-lights').count() == 0
            pg.close()
        assert all(ImageChops.difference(images[0], img).getbbox() is None for img in images[1:])
        ctx.close(); record('Standard backup and disabled seasonal pages are pixel-identical; production/preview SEO, payload and source isolation verified')

        for width in (360, 768, 1440):
            ctx = context(width); pg = ctx.new_page(); opening(pg)
            assert pg.locator('canvas.nk-diwali-canvas').count() == 1
            canvas = pg.locator('.nk-diwali-canvas')
            assert canvas.get_attribute('aria-hidden') == 'true'
            assert canvas.evaluate('(el)=>el.width/innerWidth') <= 2
            assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert pg.locator('.nk-diwali-overlay').evaluate('(el)=>getComputedStyle(el).backgroundColor') == 'rgb(248, 236, 221)'
            assert pg.evaluate('document.fonts.load(\'400 64px "NK Diwali Script"\', "Happy Diwali").then(fonts=>fonts.length===1)')
            assert 'NK Diwali Script' in pg.locator('.nk-diwali-heading').evaluate('(el)=>getComputedStyle(el).fontFamily')
            assert pg.locator('.nk-diwali-logo').get_attribute('src').endswith('/logo-600.webp')
            logo = pg.locator('.nk-diwali-logo').bounding_box()
            assert logo['width'] >= 210 and logo['height'] >= 70, logo
            onset = pg.evaluate('performance.now()')
            expect(pg.locator('.nk-diwali-overlay')).to_have_class(re.compile(r'\bnk-diwali-burst\b'), timeout=1600)
            assert pg.evaluate('performance.now()') - onset < 1600, 'Large burst should lead the opening'
            assert pg.locator('.nk-diwali-greeting').evaluate('(el)=>Number(getComputedStyle(el).opacity)') < .05, 'Large burst must precede the greeting'
            pg.wait_for_timeout(650)
            pg.screenshot(path=str(args.output / f'opening-burst-{width}.png'), scale='css')
            assert canvas.evaluate('''(el)=>{const a=el.getContext('2d').getImageData(0,0,el.width,el.height).data;let warm=0,cool=0;for(let i=0;i<a.length;i+=4){if(a[i+3]<15)continue;const r=a[i],g=a[i+1],b=a[i+2];if(r>g*1.2&&r>b*1.2)warm++;if(b>r*1.3||g>r*1.3)cool++;}return warm>10&&cool>10;}'''), 'Opening firework must render both warm and cool colours'
            if width == 1440:
                pg.evaluate('window.__qaHidden=true;document.dispatchEvent(new Event("visibilitychange"))')
                frames = pg.evaluate('window.__diwaliFrames')
                pg.wait_for_timeout(700)
                assert frames == pg.evaluate('window.__diwaliFrames')
                pg.evaluate('window.__qaHidden=false;document.dispatchEvent(new Event("visibilitychange"))')
            pg.wait_for_timeout(2100)
            pg.screenshot(path=str(args.output / f'diwali-{width}.png'), scale='css')
            assert canvas.evaluate('(el)=>{const a=el.getContext("2d").getImageData(0,0,el.width,el.height).data;for(let i=3;i<a.length;i+=4)if(a[i])return true;return false;}')
            pg.wait_for_timeout(1700)
            assert pg.locator('.nk-diwali-greeting').evaluate('(el)=>Number(getComputedStyle(el).opacity)') > .99, 'Greeting must stay visible through the end'
            expect(pg.locator('.nk-diwali-overlay')).to_have_count(0, timeout=5000)
            lifetime = pg.evaluate('performance.now()') - onset
            assert 6500 < lifetime < 9000, lifetime
            cleaned(pg)
            assert pg.locator('.nk-diwali-light').count() == 7
            assert pg.locator('.nk-diwali-light:visible').count() == (3 if width < 768 else 7)
            assert pg.locator('.nk-diwali-section-diya,.nk-diwali-heading-mark,.nk-diwali-banner-mark').count() == 0
            assert pg.locator('.nk-diwali-header-line').count() == 1
            expect(pg.locator('.nk-diwali-page-greeting')).to_be_visible()
            expect(pg.locator('.nk-diwali-edition-wordmark')).to_have_count(0)
            assert pg.locator('.home-signature').evaluate('(el)=>getComputedStyle(el).color') == 'rgb(29, 42, 38)'
            assert pg.evaluate('window.__beforeAccentRects.every(({selector,rect})=>{const el=document.querySelector(selector);const next={x:el.offsetLeft,y:el.offsetTop,width:el.offsetWidth,height:el.offsetHeight};return ["x","y","width","height"].every(k=>next[k]===rect[k]);})'), 'Decorations changed page layout'
            expect(pg.locator('[data-diwali-test-focus]')).to_be_focused()
            shifts = pg.evaluate('(start)=>window.__diwaliShifts.filter(x=>x.at>=start)', onset)
            assert not shifts, shifts
            costs.append({'width': width, 'draw': pg.evaluate('window.__diwaliCosts'), 'frames': pg.evaluate('window.__diwaliFrames')})
            pg.reload(); pg.wait_for_timeout(650)
            assert pg.locator('.nk-diwali-overlay').count() == 0
            assert pg.locator('.nk-diwali-light').count() == 7
            pg.evaluate('document.querySelectorAll(".swiper-container").forEach(el=>el.swiper&&el.swiper.autoplay.stop())')
            assert pg.evaluate('(()=>{const el=document.querySelector(".nk-diwali-page-greeting"),a=el.getBoundingClientRect(),b=document.querySelector(".swiper-slide-active .hero-slide-content").getBoundingClientRect(),s=getComputedStyle(el);return Math.abs(a.left-b.left)<1&&a.bottom+20<=b.top&&s.backgroundColor==="rgba(0, 0, 0, 0)"&&parseFloat(s.borderWidth)===0;})()'), 'Greeting must be transparent, left-aligned and above business copy'
            assert pg.locator('.nk-diwali-page-emblem').evaluate('(el)=>el.getBoundingClientRect().width') == (44 if width < 768 else 60)
            assert pg.locator('.nk-diwali-page-emblem').get_attribute('viewBox') == '0 0 240 200'
            assert pg.evaluate('(()=>{const a=document.querySelector(".nk-diwali-page-emblem").getBoundingClientRect(),b=document.querySelector(".nk-diwali-page-message").getBoundingClientRect();return a.right<b.left;})()'), 'Original diya artwork belongs on the left of the message'
            assert 'NK Diwali Script' in pg.locator('.nk-diwali-page-title').evaluate('(el)=>getComputedStyle(el).fontFamily')
            pg.screenshot(path=str(args.output / f'page-accents-{width}.png'), scale='css')
            expect(pg.locator('.nk-diwali-page-greeting')).to_have_count(0, timeout=10000)
            assert pg.evaluate('window.__beforeAccentRects.every(({selector,rect})=>{const el=document.querySelector(selector);return el.offsetWidth===rect.width&&el.offsetHeight===rect.height;})'), 'Greeting expiry changed page geometry'
            pg.locator('.home-services .home-section-head').evaluate('(el)=>{el.scrollIntoView({block:"start",behavior:"instant"});window.scrollBy({top:-80,behavior:"instant"});}'); pg.wait_for_timeout(850)
            pg.screenshot(path=str(args.output / f'services-accent-{width}.png'), scale='css')
            pg.locator('.home-founder-copy .home-eyebrow').evaluate('(el)=>{el.scrollIntoView({block:"start",behavior:"instant"});window.scrollBy({top:-80,behavior:"instant"});}'); pg.wait_for_timeout(850)
            pg.screenshot(path=str(args.output / f'founder-accent-{width}.png'), scale='css')
            ctx.close(); record(f'{width}px: large multicolour opening burst before greeting, enlarged logo, greeting stays visible until reveal, responsive banner expiry, no layout shift/overflow, session/focus/animation cleanup')

        for mode in ('Skip', 'Escape', 'tap'):
            ctx = context(360 if mode == 'tap' else 1440); pg = ctx.new_page(); opening(pg)
            if mode == 'Skip': pg.locator('.nk-diwali-skip').click()
            elif mode == 'Escape': pg.keyboard.press('Escape')
            else: pg.locator('.nk-diwali-overlay').tap(position={'x': 12, 'y': 140})
            cleaned(pg)
            expect(pg.locator('[data-diwali-test-focus]')).to_be_focused()
            ctx.close()
        record('Skip, Escape and touch dismissal restore focus and remove animation listeners/frames')

        ctx = context(360, reduced=True); pg = ctx.new_page(); opening(pg)
        assert pg.locator('canvas.nk-diwali-canvas, .nk-diwali-hero-lights').count() == 0
        assert pg.locator('.nk-diwali-page-greeting,.nk-diwali-edition-wordmark').count() == 0
        assert pg.locator('.nk-diwali-section-diya,.nk-diwali-heading-mark').count() == 0
        expect(pg.locator('.nk-diwali-header-line')).to_be_hidden()
        pg.wait_for_timeout(500); pg.screenshot(path=str(args.output / 'diwali-reduced-motion.png'), scale='css')
        expect(pg.locator('.nk-diwali-overlay')).to_have_count(0, timeout=3300)
        cleaned(pg); assert pg.evaluate('window.__diwaliFrames') == 0
        ctx.close(); record('Reduced motion: three-second static beige greeting, clean headings, no fireworks/banner decoration/header line/glow')

        # Preferred flow: all four consent/session combinations. CSS defers only
        # presentation; no hidden attributes, consent records or shared handlers change.
        for consent in (False, True):
            for seen in (False, True):
                ctx = context(consent=consent, seen=seen); pg = ctx.new_page()
                pg.goto(base + page_path)
                if not seen:
                    expect(pg.locator('.nk-diwali-skip')).to_be_focused()
                    expect(pg.locator('.nv-cookie')).to_be_hidden()
                    assert pg.evaluate('NikkiConsent.get().decided') == consent
                    if not consent:
                        assert not pg.locator('.nv-cookie').evaluate('(el)=>el.hidden'), 'Must not change shared hidden state'
                    pg.locator('.nk-diwali-skip').click(); cleaned(pg)
                else:
                    pg.wait_for_timeout(600)
                    assert pg.locator('.nk-diwali-overlay').count() == 0
                if consent: expect(pg.locator('.nv-cookie')).to_be_hidden()
                else:
                    expect(pg.locator('.nv-cookie')).to_be_visible()
                    assert pg.evaluate('NikkiConsent.get().decided') is False
                    pg.locator('.nv-cookie [data-consent="none"]').click()
                    expect(pg.locator('.nv-cookie')).to_be_hidden()
                    assert pg.evaluate('NikkiConsent.get().decided && !NikkiConsent.allows("analytics")')
                ctx.close()
        record('All four cookie/overlay combinations: banner waits only for a new greeting; skipping never changes consent')

        ctx = context(consent=False, reduced=True); pg = ctx.new_page(); opening(pg)
        expect(pg.locator('.nv-cookie')).to_be_hidden()
        expect(pg.locator('.nk-diwali-overlay')).to_have_count(0, timeout=4000); cleaned(pg)
        expect(pg.locator('.nv-cookie')).to_be_visible()
        assert pg.evaluate('NikkiConsent.get().decided') is False
        ctx.close(); record('A fresh visitor gets the banner after automatic dismissal, with consent still undecided')

        # Fallback coexistence: cookie actions, clicks, Escape and Tab never
        # dismiss/restart/pause the underlying greeting or stop its animation.
        for choice in ('all', 'none'):
            ctx = context(360 if choice == 'none' else 1440, consent=False, defer_cookie=False); pg = ctx.new_page(); opening(pg)
            expect(pg.locator('.nv-cookie')).to_be_visible()
            assert pg.locator('.nv-cookie').evaluate('(el)=>Number(getComputedStyle(el).zIndex)') > 10020
            pg.evaluate('window.__greeting=document.querySelector(".nk-diwali-overlay")')
            pg.locator('.nv-cookie [data-consent="all"]').focus()
            pg.keyboard.press('Escape'); pg.keyboard.press('Tab')
            assert pg.evaluate('!!document.activeElement.closest(".nv-cookie")')
            choice_button = pg.locator('.nv-cookie [data-consent="' + choice + '"]')
            if choice == 'none': choice_button.tap()
            else: choice_button.click()
            before = pg.evaluate('window.__diwaliFrames'); pg.wait_for_timeout(150)
            assert pg.evaluate('window.__greeting===document.querySelector(".nk-diwali-overlay") && !window.__greeting.classList.contains("nk-diwali-closing") && !window.__greeting.classList.contains("nk-diwali-paused")')
            assert pg.evaluate('window.__diwaliFrames') > before
            assert pg.evaluate('NikkiConsent.allows("analytics")') == (choice == 'all')
            pg.locator('.nk-diwali-skip').click(); cleaned(pg)
            expect(pg.locator('.nv-cookie')).to_be_hidden()
            ctx.close()
        ctx = context(consent=False, defer_cookie=False); pg = ctx.new_page(); opening(pg)
        pg.locator('.nk-diwali-skip').click(); cleaned(pg)
        expect(pg.locator('.nv-cookie')).to_be_visible()
        assert pg.evaluate('NikkiConsent.get().decided') is False
        ctx.close(); record('Visible coexistence fallback: Accept/Reject, Escape and Tab are isolated; Skip never hides the banner')

        # Preferences can take focus/scroll ownership while the greeting keeps
        # playing. Its timer may finish behind that dialog without closing it.
        ctx = context(consent=False, defer_cookie=False); pg = ctx.new_page(); opening(pg)
        pg.locator('.nv-cookie [data-preferences]').click()
        expect(pg.locator('#nv-preferences-dialog')).to_be_visible()
        pg.locator('#nv-analytics').focus(); pg.keyboard.press('Tab')
        assert pg.evaluate('!!document.activeElement.closest("#nv-preferences-dialog")')
        before = pg.evaluate('window.__diwaliFrames'); pg.wait_for_timeout(150)
        assert pg.evaluate('window.__diwaliFrames') > before
        assert pg.locator('.nk-diwali-overlay').count() == 1
        pg.keyboard.press('Escape')
        expect(pg.locator('#nv-preferences-dialog')).to_be_hidden()
        assert pg.locator('.nk-diwali-overlay').count() == 1
        assert pg.evaluate('NikkiConsent.get().decided') is False
        pg.locator('.nv-cookie [data-preferences]').click()
        expect(pg.locator('.nk-diwali-overlay')).to_have_count(0, timeout=7000)
        cleaned(pg)
        expect(pg.locator('#nv-preferences-dialog')).to_be_visible()
        assert pg.evaluate('document.documentElement.classList.contains("nv-modal-open")')
        assert pg.evaluate('!!document.activeElement.closest("#nv-preferences-dialog")')
        pg.locator('#nv-analytics').check(); pg.locator('[data-consent="custom"]').click()
        expect(pg.locator('#nv-preferences-dialog')).to_be_hidden()
        assert pg.evaluate('NikkiConsent.allows("analytics")')
        ctx.close(); record('Cookie preferences own keyboard/focus/scroll while the overlay continues and auto-dismisses independently')

        ctx = context(consent=False, preferences_first=True); pg = ctx.new_page(); pg.goto(base + page_path)
        expect(pg.locator('#nv-preferences-dialog')).to_be_visible()
        expect(pg.locator('.nk-diwali-overlay')).to_have_count(1)
        assert pg.evaluate('!!document.activeElement.closest("#nv-preferences-dialog")')
        pg.keyboard.press('Escape')
        expect(pg.locator('#nv-preferences-dialog')).to_be_hidden()
        assert pg.locator('.nk-diwali-overlay').count() == 1
        pg.locator('.nk-diwali-skip').click(); cleaned(pg)
        expect(pg.locator('.nv-cookie')).to_be_visible()
        ctx.close(); record('Opening preferences before the idle-start callback does not cancel the greeting or steal cookie focus')

        ctx = context(touches=False); pg = ctx.new_page(); opening(pg)
        assert pg.locator('.nk-diwali-page-greeting,.nk-diwali-edition-wordmark,.nk-diwali-hero-lights,.nk-diwali-section-diya,.nk-diwali-header-line,.nk-diwali-cta').count() == 0
        pg.locator('.nk-diwali-skip').click(); cleaned(pg); ctx.close()
        record('Persistent-touch toggles disable decoration independently of the greeting')

        for date in ('2026-11-04T12:00:00Z', '2026-11-13T12:00:00Z'):
            ctx = context(date=date); pg = ctx.new_page(); pg.goto(base + page_path); pg.wait_for_timeout(600)
            assert pg.locator('.nk-diwali-overlay,.nk-diwali-page-greeting,.nk-diwali-edition-wordmark,.nk-diwali-hero-lights,.nk-diwali-section-diya,.nk-diwali-header-line,.nk-diwali-cta').count() == 0
            assert not pg.evaluate('document.documentElement.classList.contains("nk-diwali-cookie-deferred")')
            ctx.close()
        ctx = context(blocked=True); pg = ctx.new_page(); opening(pg); pg.keyboard.press('Escape'); cleaned(pg); ctx.close()
        record('Date window disables all effects outside 5–12 November IST; blocked storage fails gracefully')
        browser.close()
    assert not errors, errors
    report = {'status': 'pass', 'external_requests': 'blocked', 'gzip_bytes': total, 'checks': checks, 'draw_measurements_ms': costs, 'javascript_errors': errors}
    (args.output / 'report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
