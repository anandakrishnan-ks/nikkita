/** Build committed, smaller CSS bundles without changing source stylesheets.
 * Run `npm --prefix tools/performance ci`, then `node tools/build-performance.mjs`.
 * Public pages, application scripts and explicit dynamic classes are all scanned.
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import {createRequire} from 'node:module';

const require = createRequire(new URL('./performance/package.json', import.meta.url));
const {PurgeCSS} = require('purgecss');
const {transform, Features} = require('lightningcss');
const root = path.resolve(import.meta.dirname, '..');
const read = relative => fs.readFileSync(path.join(root, relative), 'utf8');
const config = JSON.parse(read('tools/performance-config.json'));
const fontSources = JSON.parse(read('tools/font-sources.json'));
const icons = JSON.parse(read('tools/icon-subsets.json'));
const digest = value => crypto.createHash('sha256').update(value).digest('hex').slice(0, 12);
const write = (relative, data) => {
  fs.mkdirSync(path.dirname(path.join(root, relative)), {recursive:true});
  fs.writeFileSync(path.join(root, relative), data);
};
const walk = directory => fs.readdirSync(path.join(root, directory), {withFileTypes:true})
  .flatMap(entry => entry.isDirectory() ? walk(`${directory}/${entry.name}`) : [`${directory}/${entry.name}`]);
const pages = Object.keys(config.pages);
// Internal-only HTML (homepage backups/previews and email signatures), matching the
// noindex FilesMatch rule in .htaccess; none of these is a public page with a bundle.
const privateCopies = new Set(['index-copy.html', 'index-old.html', 'index-diwali.html', 'index-xmas.html',
  'signature.html', 'signature-paste.html', 'signature-nikita.html', 'signature-nikita-paste.html']);
const actualPages = [...fs.readdirSync(root).filter(name=>name.endsWith('.html')),
  ...fs.readdirSync(path.join(root, 'blog')).filter(name=>name.endsWith('.html')).map(name=>`blog/${name}`)]
  .filter(name=>!privateCopies.has(name));
if (actualPages.some(name=>!config.pages[name])) throw new Error('Add new pages to tools/performance-config.json before building.');
const content = [...pages, ...walk('assets/js').filter(name=>name.endsWith('.js') && !name.includes('/vendor/'))];
const safelist = [...config.safelist, /^swiper-/, /^nikki-/, /^is-/, /^services-menu-/, /^menu-toggle-/];
const sharedNames = new Set(['bootstrap.min.css','swiper.min.css','style.css',
  'responsive.css','line-awesome.min.css','footer-v2.css','site.css']);
const output = 'assets/css/optimized';
const stats = {sources:{}, bundles:{}, pages:{}};
const cache = new Map();

function rebase(css, source) {
  return css.replace(/url\(\s*(?:(["'])(.*?)\1|([^\s"'][^)]*))\s*\)/g, (full, quote, quoted, unquoted) => {
    const url = (quoted ?? unquoted).trim();
    if (/^(?:data:|https?:|\/\/|#)/i.test(url)) return full;
    const absolute = url.startsWith('/') ? url.slice(1) : path.posix.normalize(path.posix.join(path.posix.dirname(source),url));
    const subset = icons.fonts[path.posix.basename(absolute.split('?')[0])];
    return `url("/${subset ? subset.output : absolute}")`;
  });
}

async function optimized(source) {
  if (cache.has(source)) return cache.get(source);
  let css = read(source);
  // Imports must be inlined before concatenation. An @import after another
  // source's declarations is otherwise ignored by the browser.
  const imports=[...css.matchAll(/@import\s+(?:url\(\s*["']?([^"')]+)["']?\s*\)|["']([^"']+)["'])\s*;/g)];
  for (const match of imports) {
    const url=(match[1]||match[2]).trim();
    if (/^(?:https?:|\/\/)/.test(url)) throw new Error('Unexpected external CSS import: '+url);
    const imported=path.posix.normalize(path.posix.join(path.posix.dirname(source),url.split('?')[0]));
    css=css.replace(match[0],await optimized(imported));
  }
  css = rebase(css, source);
  // Keep all font declarations, variables and keyframes. Only remove unmatched
  // selectors from the generic theme/vendor CSS, never page-specific rules.
  if (['bootstrap.min.css','line-awesome.min.css','style.css','responsive.css'].includes(path.posix.basename(source))) {
    const result = await new PurgeCSS().purge({
      content:content.map(name=>path.join(root,name)), css:[{raw:css}],
      safelist, fontFace:false, keyframes:false, variables:false,
    });
    css = result[0].css;
  }
  // Disable rule merging across files: source order remains explicit and stable.
  const result = transform({filename:source, code:Buffer.from(css), minify:true,
    // Retain traditional media-query support and avoid quantizing decimal
    // opacity values into eight-digit hexadecimal colors.
    include:Features.HexAlphaColors | Features.MediaRangeSyntax | Features.MediaIntervalSyntax});
  css = result.code.toString();
  stats.sources[source] = {original_bytes:Buffer.byteLength(read(source)), optimized_bytes:Buffer.byteLength(css)};
  cache.set(source, css);
  return css;
}

function criticalFonts(variant) {
  const css = read(fontSources.stylesheets[variant].source);
  const faces = [...css.matchAll(/\/\* latin \*\/\s*(@font-face\s*\{[^}]+\})/g)].map(match=>match[1]);
  return ['Montserrat','Marcellus'].map(family=>{
    const face=faces.find(text=>text.includes(`'${family}'`) && /font-style:\s*normal/.test(text) && /font-weight:\s*400\s*;/.test(text));
    if (!face) throw new Error(`Missing ${family} 400 face for ${variant}`);
    return /url\(([^)]+)\)/.exec(face)[1];
  });
}

const bundleCache = new Map();
async function bundle(label, sources) {
  const key=JSON.stringify(sources);
  if (bundleCache.has(key)) return bundleCache.get(key);
  const pieces=[];
  for (const source of sources) pieces.push(await optimized(source));
  const css='/* Generated by tools/build-performance.mjs; edit the recorded source styles. */\n'+pieces.join('\n')+'\n';
  const file=`${output}/${label}.css`;
  write(file,css);
  const link=`/${file}?v=${digest(css)}`;
  stats.bundles[file]={sources,bytes:Buffer.byteLength(css)};
  bundleCache.set(key,link);
  return link;
}

for (const [page,settings] of Object.entries(config.pages)) {
  const shared=settings.stylesheets.filter(source=>sharedNames.has(path.posix.basename(source)));
  const extras=settings.stylesheets.filter(source=>!sharedNames.has(path.posix.basename(source)));
  const fontCSS=fontSources.stylesheets[settings.font_variant].source;
  const home=shared.some(source=>source.endsWith('/swiper.min.css'));
  const base=await bundle(`theme-${home?'home':settings.font_variant}`,[fontCSS,...shared]);
  const detail=extras.length ? await bundle('page-'+page.replace(/^blog\//,'blog-').replace(/\.html$/,''),extras) : null;
  let html=read(page);
  const headEnd=html.toLowerCase().indexOf('</head>');
  let head=html.slice(0,headEnd), body=html.slice(headEnd);
  let baseAdded=false, detailAdded=false;
  const heroHints=[];
  const attributes=tag=>Object.fromEntries([...tag.matchAll(/([\w-]+)\s*=\s*(["'])(.*?)\2/gs)].map(m=>[m[1],m[3].replaceAll('&amp;','&')]));
  head=head.replace(/<link\b[^>]*>\s*/gi,tag=>{
    const a=attributes(tag), href=a.href||'';
    if (a['data-performance-font']!==undefined) return '';
    if (a.rel==='preload' && a.as==='image' && href.includes('hero-dubai-')) {
      heroHints.push(tag.trim());
      return '';
    }
    if (a.rel==='preconnect' && /fonts\.(?:googleapis|gstatic)\.com/.test(href)) return '';
    if (a.rel==='preload' && (a.as==='style' || href.includes('star-shape.svg') || href.includes('/brand/logo-600.webp'))) return '';
    if (a.rel!=='stylesheet') return tag;
    // Keep shared runtime forms/popups and seasonal effects outside page bundles.
    if (href.includes('/visitor-components.css') || href.includes('/enquiry-forms.css') || href.includes('/diwali.css')) return tag;
    const name=path.posix.basename(href.split('?')[0]);
    if (href.includes('fonts.googleapis.com') || sharedNames.has(name) || /\/optimized\/theme-/.test(href)) {
      // Remove the earlier duplicate footer link; the bundle contains its final
      // cascade position after the icon/theme rules.
      if (name==='footer-v2.css' && !baseAdded) return '';
      if (baseAdded) return '';
      baseAdded=true;
      return `<link rel="stylesheet" href="${base}" />\n    `;
    }
    if (href.includes('assets/css/')) {
      if (detailAdded || !detail) return '';
      detailAdded=true;
      return `<link rel="stylesheet" href="${detail}" />\n    `;
    }
    return tag;
  });
  if (!baseAdded || (detail && !detailAdded)) throw new Error('Stylesheet replacement failed for '+page);
  const fontFiles=[...criticalFonts(settings.font_variant), '/'+icons.fonts['la-solid-900.woff2'].output, '/'+icons.fonts['la-brands-400.woff2'].output];
  const hints=fontFiles.map(href=>`    <link rel="preload" as="font" type="font/woff2" href="${href}" crossorigin="anonymous" data-performance-font="true" />`).join('\n');
  head=head.replace(/(<meta\b[^>]*name=["']viewport["'][^>]*>)/i,`$1\n${heroHints.map(tag=>'    '+tag).join('\n')}\n${hints}`);
  head=head.replace(/\n(?:[ \t]*\n)+/g,'\n');
  write(page,head+body);
  stats.pages[page]={theme:base,detail,font_preloads:fontFiles};
}

// Remove superseded generated bundles only. Maintained source CSS is untouched.
for (const file of walk(output)) if (!stats.bundles[file]) fs.unlinkSync(path.join(root,file));
write('tools/performance-assets.json',JSON.stringify(stats,null,2)+'\n');
console.log(`Generated ${Object.keys(stats.bundles).length} CSS bundles for ${pages.length} pages.`);
for (const [source,result] of Object.entries(stats.sources)) {
  if (sharedNames.has(path.posix.basename(source))) console.log(`${source}: ${result.original_bytes} -> ${result.optimized_bytes} bytes`);
}
