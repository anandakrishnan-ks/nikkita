#!/usr/bin/env python3
"""Retain the site's original Line Awesome glyphs in smaller WOFF2 files.

Requires fonttools[woff]. Original fonts and CSS remain the source of truth.
Scan every public HTML page, application script and custom CSS content escape;
do not build a homepage-only subset.
"""
import hashlib
import json
from pathlib import Path
import re

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]


def main():
    pages = sorted(ROOT.glob('*.html')) + sorted((ROOT / 'blog').glob('*.html'))
    scripts = [p for p in (ROOT / 'assets/js').rglob('*.js') if 'vendor' not in p.parts]
    text = '\n'.join(p.read_text() for p in pages + scripts)
    classes = set(re.findall(r'\bla-[\w-]+', text))
    css = (ROOT / 'assets/css/vendor/line-awesome.min.css').read_text()
    unicodes = set()
    for selectors, codepoint in re.findall(r'([^{}]+)\{\s*content:\s*["\']\\([0-9a-fA-F]+)["\']\s*;?\s*\}', css):
        if classes.intersection(re.findall(r'\.([\w-]+)', selectors)):
            unicodes.add(int(codepoint, 16))
    for path in (ROOT / 'assets/css').rglob('*.css'):
        if 'vendor' not in path.parts and 'optimized' not in path.parts:
            unicodes.update(int(c, 16) for c in re.findall(r'content:\s*["\']\\([fF][0-9a-fA-F]{3})', path.read_text()))
    assert unicodes, 'No icon codepoints found; refusing an empty subset.'
    result = {'classes': sorted(classes), 'codepoints': sorted(unicodes), 'fonts': {}}
    for filename in ['la-solid-900.woff2', 'la-regular-400.woff2', 'la-brands-400.woff2']:
        source = ROOT / 'assets/fonts' / filename
        font = TTFont(source, recalcTimestamp=False)
        retained = unicodes.intersection(font.getBestCmap())
        options = subset.Options()
        options.flavor = 'woff2'
        options.recalc_timestamp = False
        options.name_IDs = ['*']
        options.name_legacy = True
        options.name_languages = ['*']
        subsetter = subset.Subsetter(options=options)
        subsetter.populate(unicodes=retained)
        subsetter.subset(font)
        temporary = ROOT / 'assets/fonts' / (source.stem + '-site.woff2')
        font.save(temporary)
        data = temporary.read_bytes()
        target = temporary.with_name(source.stem + '-site-' + hashlib.sha256(data).hexdigest()[:12] + '.woff2')
        temporary.replace(target)
        # Confirm every retained glyph keeps the original advance and contours.
        original = TTFont(source)
        output = TTFont(target)
        for codepoint in retained:
            old = original.getBestCmap()[codepoint]
            new = output.getBestCmap()[codepoint]
            assert original['hmtx'][old] == output['hmtx'][new], hex(codepoint)
            assert original['glyf'][old].getCoordinates(original['glyf'])[0] == output['glyf'][new].getCoordinates(output['glyf'])[0], hex(codepoint)
        result['fonts'][filename] = {
            'source': source.relative_to(ROOT).as_posix(),
            'output': target.relative_to(ROOT).as_posix(),
            'source_bytes': source.stat().st_size,
            'output_bytes': len(data),
            'glyph_codepoints': sorted(retained),
        }
    (ROOT / 'tools/icon-subsets.json').write_text(json.dumps(result, indent=2) + '\n')
    print('Preserved', len(unicodes), 'icon codepoints from', len(classes), 'class names.')
    for name, item in result['fonts'].items():
        print(name, item['source_bytes'], '->', item['output_bytes'], 'bytes')


if __name__ == '__main__':
    main()
