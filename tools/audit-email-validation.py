#!/usr/bin/env python3

"""Compare browser/server email policies with malformed, custom and typo cases."""

import argparse
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--php', required=True)
    args = parser.parse_args()
    good = ['user@gmail.com', 'User+Tag@OUTLOOK.COM', '  Sales.Team+gcc@Example.Agency  ',
            "o'brien@business.ae", 'a@custom-gmail.com', 'a@gmial-business.com', 'a@yahoo.co.uk',
            'a@icloud-business.ae', 'a@subdomain.example.travel', 'a@xn--bcher-kva.de', 'x' * 64 + '@example.com']
    bad = ['', 'user', '@gmail.com', 'user@', 'a@b', 'a@b.c', 'a..b@example.com', '.a@example.com',
           'a.@example.com', 'a b@example.com', 'a@-example.com', 'a@example-.com', 'a@example..com',
           'a@example.com.', 'a@example.c0m', 'a@example_com', 'a@@example.com', 'a@例子.com',
           'é@example.com', 'a\n@example.com', 'a@example.com\r\nBcc: victim@example.com',
           '\nuser@example.com', '"user"@example.com', 'x' * 65 + '@example.com',
           'a@' + 'x' * 64 + '.com', 'a@' + '.'.join(['x' * 63] * 4) + '.com']
    source = (ROOT / 'assets/js/email-validation.js').read_text()
    provider_block = source.split('var providers = {')[1].split('\n  };')[0]
    domains = re.findall(r"'([^']+)'", provider_block)
    canonical = {'gmail.com', 'outlook.com', 'hotmail.com', 'yahoo.com', 'icloud.com'}
    typos = ['Visitor+Tag@' + domain for domain in domains if domain not in canonical]
    cases = good + bad + typos
    data = json.dumps(cases)
    js = "require('./assets/js/email-validation.js');let data='';process.stdin.on('data',x=>data+=x);process.stdin.on('end',()=>process.stdout.write(JSON.stringify(JSON.parse(data).map(NikkiEmail.validate))));"
    php = "require 'assets/mail/email-validation.php'; echo json_encode(array_map('validateEnquiryEmail', json_decode(stream_get_contents(STDIN), true)));"
    frontend = json.loads(subprocess.run(['node', '-e', js], cwd=ROOT, input=data, text=True, check=True, capture_output=True).stdout)
    backend = json.loads(subprocess.run([args.php, '-r', php], cwd=ROOT, input=data, text=True, check=True, capture_output=True).stdout)
    for index, email in enumerate(cases):
        assert frontend[index] == backend[index], (email, frontend[index], backend[index])
        assert frontend[index]['valid'] == (index < len(good)), (email, frontend[index])
        if index >= len(good) + len(bad):
            assert frontend[index]['suggestion'], email
    print(f'PASS: {len(cases)} matching browser/server cases: {len(good)} valid, {len(bad)} malformed, {len(typos)} provider typos.')


if __name__ == '__main__':
    main()
