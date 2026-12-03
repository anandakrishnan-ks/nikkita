#!/usr/bin/env python3
"""Inventory every HTML/dynamic form and check the server's required/choice rules.

Use --write-rules deliberately after changing fields. Browser checks live in
audit-form-browser.py; SMTP/validation checks live in audit-enquiry-delivery.py.
"""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / 'assets/mail/form-rules.json'


class Forms(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.forms, self.current, self.select, self.option = [], None, None, None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'form':
            self.current = {'attrs': attrs, 'fields': []}
            self.forms.append(self.current)
        if self.current is not None and tag in ('input', 'select', 'textarea'):
            self.current['fields'].append({'tag': tag, **attrs})
            if tag == 'select':
                self.select = self.current['fields'][-1]
                self.select['choices'] = []
        if tag == 'option' and self.select is not None:
            self.option = {'attrs': attrs, 'text': ''}

    def handle_data(self, data):
        if self.option is not None:
            self.option['text'] += data

    def handle_endtag(self, tag):
        if tag == 'option' and self.option is not None:
            self.select['choices'].append(self.option['attrs'].get('value', self.option['text'].strip()))
            self.option = None
        if tag == 'select':
            self.select = None
        if tag == 'form':
            self.current = None


def inventory():
    entries = []
    paths = sorted(ROOT.glob('*.html')) + sorted((ROOT / 'blog').glob('*.html'))
    paths += [ROOT / 'assets/js/visitor-components.js']
    for path in paths:
        scan = Forms()
        source = path.read_text()
        scan.feed(source)
        if path.suffix == '.html':
            assert source.count('/email-validation.js?') == 1, path
            assert source.index('/email-validation.js?') < source.index('/enquiry-forms.js?'), path
            assert source.count('/assets/css/enquiry-forms.css?') == 1, path
            assert source.count('/assets/js/visitor-components.js?') == 1, path
        for form in scan.forms:
            attrs = form['attrs']
            assert 'data-enquiry-form' in attrs, f'Unmanaged form: {path}'
            assert attrs.get('action') == '/assets/mail/send-enquiry.php', path
            assert attrs.get('method', '').lower() == 'post', path
            entries.append({'page': str(path.relative_to(ROOT)), 'form_id': attrs.get('data-lead-form') or attrs['data-enquiry-form'],
                            'fields': form['fields']})
    return entries


def rules_for(entries):
    rules = {}
    for entry in entries:
        fields = entry['fields']
        choices = {f['name']: f['choices'] for f in fields if f.get('name') and 'choices' in f}
        choices.update({f['name']: [f['value']] for f in fields if f.get('name') and 'readonly' in f and f.get('value')})
        required = [f['name'] for f in fields if 'required' in f]
        rule = {'required': required, 'choices': choices}
        # Seasonal copies can reuse a form ID, but must enforce identical rules.
        if entry['form_id'] in rules:
            assert rules[entry['form_id']] == rule, f"Conflicting rules for {entry['form_id']} on {entry['page']}"
        rules[entry['form_id']] = rule
    return rules


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-rules', action='store_true')
    parser.add_argument('--json', type=Path)
    args = parser.parse_args()
    entries = inventory()
    expected = rules_for(entries)
    if args.write_rules:
        RULES.write_text(json.dumps(expected, indent=2, ensure_ascii=False) + '\n')
    assert json.loads(RULES.read_text()) == expected, 'Server field rules differ from the forms; review then use --write-rules.'
    if args.json:
        args.json.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + '\n')
    print(f'PASS: {len(entries)} form definitions; one endpoint; server required/choice rules match; shared form assets present on every HTML page.')


if __name__ == '__main__':
    main()
