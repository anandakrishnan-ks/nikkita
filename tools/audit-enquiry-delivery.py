#!/usr/bin/env python3
"""Exercise the PHP enquiry endpoint against a loopback-only TLS SMTP capture.

Uses the real bundled PHPMailer. CAPTCHA and PHP's response-finishing hook are
test doubles in an isolated temporary copy. No production configuration is read,
no external requests are made, and no email leaves the local capture server.
"""
import argparse
from email import message_from_bytes
import json
import os
from pathlib import Path
import shutil
import socketserver
import ssl
import subprocess
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]


class Capture(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, certificate, key):
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.load_cert_chain(certificate, key)
        self.connections = 0
        self.messages = []
        self.reject_staff = False
        self.reject_ack = False
        self.stall = False
        self.hold_staff = None
        super().__init__(('127.0.0.1', 0), Session)

    def get_request(self):
        stream, address = super().get_request()
        return self.context.wrap_socket(stream, server_side=True), address


class Session(socketserver.StreamRequestHandler):
    def handle(self):
        self.server.connections += 1
        connection = self.server.connections
        recipients = []

        def send(line):
            self.wfile.write(line.encode() + b'\r\n')
            self.wfile.flush()

        try:
            if self.server.stall:
                time.sleep(12)
                return
            send('220 localhost QA SMTP')
            while line := self.rfile.readline():
                command = line.decode().strip()
                verb = command.split(' ', 1)[0].upper()
                if verb in ('EHLO', 'HELO'):
                    send('250-localhost')
                    send('250 AUTH LOGIN')
                elif verb == 'AUTH':
                    send('334 VXNlcm5hbWU6')
                    self.rfile.readline()
                    send('334 UGFzc3dvcmQ6')
                    self.rfile.readline()
                    time.sleep(.1)  # Make repeated authentication measurable.
                    send('235 Authentication successful')
                elif verb == 'MAIL':
                    recipients = []
                    send('250 Sender accepted')
                elif verb == 'RCPT':
                    recipients.append(command.split(':', 1)[1].strip().strip('<>'))
                    send('250 Recipient accepted')
                elif verb == 'DATA':
                    send('354 End with a single dot')
                    body = bytearray()
                    while (part := self.rfile.readline()) not in (b'.\r\n', b''):
                        body.extend(part)
                    is_staff = recipients == ['staff@example.test']
                    message = {'connection': connection, 'recipients': recipients[:],
                               'body': message_from_bytes(bytes(body)), 'started': time.time()}
                    self.server.messages.append(message)
                    staff_gate = self.server.hold_staff
                    if is_staff and staff_gate is not None:
                        staff_gate.wait(10)
                    if not is_staff:
                        time.sleep(.8)  # A slow optional acknowledgement.
                    rejected = self.server.reject_staff if is_staff else self.server.reject_ack
                    message['accepted'] = not rejected
                    message['finished'] = time.time()
                    send('550 Rejected by QA' if rejected else '250 Message accepted')
                elif verb in ('RSET', 'NOOP'):
                    recipients = []
                    send('250 OK')
                elif verb == 'QUIT':
                    send('221 Goodbye')
                    return
                else:
                    send('502 Unsupported command')
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError):
            pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--php', type=Path, required=True, help='PHP 8+ CLI with cURL and OpenSSL.')
    args = parser.parse_args()
    results = []
    with tempfile.TemporaryDirectory(prefix='nikki-delivery-qa-') as temporary:
        directory = Path(temporary)
        certificate, key = directory / 'certificate.pem', directory / 'key.pem'
        configuration = directory / 'openssl.cnf'
        configuration.write_text('[req]\ndistinguished_name=dn\n[dn]\n[v3]\nsubjectAltName=IP:127.0.0.1\nbasicConstraints=critical,CA:TRUE\n')
        subprocess.run(['openssl', 'req', '-x509', '-nodes', '-newkey', 'rsa:2048', '-days', '1',
                        '-subj', '/CN=127.0.0.1', '-config', str(configuration), '-extensions', 'v3',
                        '-keyout', str(key), '-out', str(certificate)], check=True, capture_output=True)
        capture = Capture(certificate, key)
        thread = threading.Thread(target=capture.serve_forever, daemon=True)
        thread.start()
        try:
            root = directory / 'site'
            mail = root / 'assets/mail'
            mail.mkdir(parents=True)
            (mail / 'vendor').symlink_to(ROOT / 'assets/mail/vendor', target_is_directory=True)
            shutil.copyfile(ROOT / 'assets/mail/email-templates.php', mail / 'email-templates.php')
            for filename in ('email-validation.php', 'form-rules.json'):
                shutil.copyfile(ROOT / 'assets/mail' / filename, mail / filename)
            config = {'smtp_host': '127.0.0.1', 'smtp_port': capture.server_address[1],
                      'smtp_encryption': 'ssl', 'smtp_user': 'staff@example.test',
                      'smtp_password': 'local-fixture-only', 'mail_to': 'staff@example.test',
                      'recaptcha_secret': 'local-fixture-only', 'recaptcha_min_score': .5,
                      'allowed_host': 'nikkiadvisory.com'}
            (root / 'config.php').write_text("<?php return json_decode('" + json.dumps(config) + "', true);")
            events = directory / 'events.json'
            bootstrap = directory / 'bootstrap.php'
            bootstrap.write_text('''<?php
$_SERVER['REQUEST_METHOD'] = 'POST';
$_SERVER['HTTP_ORIGIN'] = 'https://nikkiadvisory.com';
$_POST = json_decode(getenv('QA_POST'), true);
if (getenv('QA_FINISH') === 'fpm') {
    function fastcgi_finish_request(): bool {
        file_put_contents(getenv('QA_EVENTS'), json_encode(['at' => microtime(true), 'hook' => 'fpm']));
        return true;
    }
} elseif (getenv('QA_FINISH') === 'litespeed') {
    function litespeed_finish_request(): bool {
        file_put_contents(getenv('QA_EVENTS'), json_encode(['at' => microtime(true), 'hook' => 'litespeed']));
        return true;
    }
}
''')
            # Namespace only the temporary endpoint so its unqualified cURL calls
            # use fixtures. PHPMailer still uses real TLS sockets to the capture.
            fixture = '''
namespace NikkiDeliveryQA;
use \\Throwable;
function curl_init($url) { return new \\stdClass(); }
function curl_setopt_array($handle, $options) { return true; }
function curl_exec($handle) {
    return json_encode(['success' => getenv('QA_VERIFY') !== 'reject',
        'action' => 'enquiry', 'hostname' => 'nikkiadvisory.com', 'score' => .9]);
}
function curl_getinfo($handle, $option) { return 200; }
function curl_close($handle) {}
'''
            source = (ROOT / 'assets/mail/send-enquiry.php').read_text()
            endpoint = mail / 'send-enquiry.php'
            endpoint.write_text(source.replace('declare(strict_types=1);', 'declare(strict_types=1);\n' + fixture, 1))
            post = {'name': 'Delivery QA', 'email': 'visitor@example.test', 'phone': '501234567',
                    'dial_code': '+971', 'form_id': 'consultation-popup', 'service_required': 'Business Support',
                    'company_name': 'Fixture Company', 'message': 'Local capture only.', 'g-recaptcha-response': 'fixture-token'}

            run_number = 0

            def run(hook='fpm', verify='allow', repeat=False):
                nonlocal run_number
                if not repeat:
                    run_number += 1
                    post['message'] = 'Local capture only. Case ' + str(run_number)
                events.unlink(missing_ok=True)
                capture.connections = 0
                capture.messages.clear()
                started = time.time()
                # Explicit environment prevents loading the real private config.
                completed = subprocess.run([str(args.php), '-d', 'openssl.cafile=' + str(certificate),
                                            '-d', 'auto_prepend_file=' + str(bootstrap), str(endpoint)],
                                           env={**os.environ, 'QA_POST': json.dumps(post), 'QA_FINISH': hook,
                                                'QA_EVENTS': str(events), 'QA_VERIFY': verify},
                                           capture_output=True, text=True, timeout=25)
                assert completed.returncode == 0, completed.stderr + completed.stdout
                response = json.loads(completed.stdout)
                event = json.loads(events.read_text()) if events.exists() else None
                return response, event, time.time() - started

            for hook in ('fpm', 'litespeed', 'unsupported'):
                response, event, duration = run(hook)
                assert response['success'] is True
                assert capture.connections == 1, capture.connections
                assert len(capture.messages) == 2
                staff, ack = capture.messages
                assert staff['recipients'] == ['staff@example.test']
                assert ack['recipients'] == ['visitor@example.test']
                assert ack['body']['Reply-To'] == 'Nikki Advisory <staff@example.test>'
                assert 'Fixture Company' in str(staff['body'])
                if hook == 'unsupported':
                    assert event is None
                else:
                    assert event['hook'] == hook
                    assert event['at'] >= staff['finished']
                    assert ack['finished'] - event['at'] >= .7
                results.append({'case': hook, 'smtp_connections': capture.connections,
                                'acknowledgement_after_success': event is not None,
                                'total_process_ms': round(duration * 1000),
                                'response_hook_before_ack_finished_ms': round((ack['finished'] - event['at']) * 1000) if event else None})

            capture.reject_ack = True
            response, event, _ = run()
            assert response['success'] and event is not None
            capture.reject_ack = False
            results.append({'case': 'acknowledgement failure preserves confirmed lead', 'status': 'pass'})

            capture.reject_staff = True
            response, event, _ = run()
            assert not response['success'] and event is None and len(capture.messages) == 1
            capture.reject_staff = False
            results.append({'case': 'staff delivery failure never reports success', 'status': 'pass'})

            response, event, _ = run(verify='reject')
            assert not response['success'] and event is None and capture.connections == 0
            results.append({'case': 'failed verification never reaches SMTP', 'status': 'pass'})

            # Every typo and malformed email must stop before any SMTP connection.
            original = post.copy()
            for email in ('test@gamil.com', 'test@gmial.com', 'test@gmai.com', 'test@outlok.com',
                          'test@hotmial.com', 'test@yaho.com', 'test@icoud.com', 'a..b@example.com',
                          'a@-example.com', 'a@example..com', 'a@example.com\r\nBcc: victim@example.com',
                          'not-an-email', 'a@localhost', ['a@example.com']):
                post['email'] = email
                response, event, _ = run()
                assert not response['success'] and event is None and capture.connections == 0, email
            post.clear(); post.update(original)
            results.append({'case': 'malformed/provider-typo/array/header-injection emails cannot reach SMTP', 'status': 'pass'})

            # Mirror every page form's required controls, not just the popup.
            rules = json.loads((mail / 'form-rules.json').read_text())

            def form_post(form_id, rule):
                fixture_post = {key: next((value for value in choices if value), '') for key, choices in rule['choices'].items()}
                for key in rule['required']:
                    fixture_post.setdefault(key, 'Fixture value')
                fixture_post.update({'name': 'QA', 'email': 'visitor@example.test', 'phone': '501234567',
                                     'dial_code': '+971', 'form_id': form_id, 'consent': 'yes', 'g-recaptcha-response': 'fixture'})
                return fixture_post

            for form_id, rule in rules.items():
                for missing in rule['required']:
                    fixture_post = form_post(form_id, rule)
                    fixture_post.pop(missing, None)
                    post.clear(); post.update(fixture_post)
                    response, event, _ = run()
                    assert not response['success'] and capture.connections == 0, (form_id, missing)
            post.clear(); post.update(original)
            results.append({'case': 'required fields enforced for all 41 form definitions', 'status': 'pass'})

            for form_id, rule in rules.items():
                post.clear(); post.update(form_post(form_id, rule))
                response, _, _ = run()
                assert response['success'] and len(capture.messages) == 2, (form_id, response)
            post.clear(); post.update(original)
            results.append({'case': 'valid submissions from all 41 form definitions reach staff and customer via real PHPMailer', 'status': 'pass'})

            for changes in ({'form_id': 'made-up-form'}, {'phone': '123456789012345'},
                            {'service_required': 'Unrecognised service'}, {'company_site': 'spam.example'},
                            {'company_name': ''}, {'company_name': '   '}, {'company_name': ['Array']}):
                post.update(changes)
                response, event, _ = run()
                assert not response['success'] and capture.connections == 0, changes
                post.clear(); post.update(original)
            results.append({'case': 'unknown form, invalid phone/choice, honeypot and empty/whitespace/array company names never reach SMTP', 'status': 'pass'})

            response, event, _ = run()
            assert response['success'] and len(capture.messages) == 2
            response, event, _ = run(repeat=True)
            assert response['success'] and response['duplicate'] and capture.connections == 0
            results.append({'case': 'retry after accepted delivery returns success without either notification', 'status': 'pass'})

            # A second PHP process overlaps the first request's SMTP handshake.
            post['message'] = 'Concurrent identical requests'
            command = [str(args.php), '-d', 'openssl.cafile=' + str(certificate), '-d', 'auto_prepend_file=' + str(bootstrap), str(endpoint)]
            env = {**os.environ, 'QA_POST': json.dumps(post), 'QA_FINISH': 'unsupported', 'QA_EVENTS': str(events), 'QA_VERIFY': 'allow'}
            capture.connections = 0; capture.messages.clear()
            # Keep the first delivery in flight while a slower PHP CLI starts
            # the second request; process startup must not decide the outcome.
            capture.hold_staff = threading.Event()
            first = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            deadline = time.time() + 5
            while capture.connections == 0 and time.time() < deadline:
                time.sleep(.01)
            try:
                second = subprocess.run(command, env=env, capture_output=True, text=True, timeout=25)
            finally:
                capture.hold_staff.set()
                capture.hold_staff = None
            stdout, stderr = first.communicate(timeout=25)
            assert first.returncode == 0, stderr
            assert json.loads(stdout)['success'] and not json.loads(second.stdout)['success'], second.stdout
            assert capture.connections == 1 and len(capture.messages) == 2
            results.append({'case': 'concurrent requests generate one staff notification and one acknowledgement', 'status': 'pass'})

            # A definite rejection releases the lock and allows a successful retry.
            capture.reject_staff = True
            response, _, _ = run()
            assert not response['success']
            capture.reject_staff = False
            response, _, _ = run(repeat=True)
            assert response['success'] and len(capture.messages) == 2
            results.append({'case': 'failed staff delivery can be retried with unchanged details', 'status': 'pass'})

            post['email'] = '  Visitor+Test@EXAMPLE.TEST  '
            response, _, _ = run()
            assert response['success'] and capture.messages[1]['recipients'] == ['Visitor+Test@example.test']
            results.append({'case': 'custom domains and plus tags accepted; domain normalized; local part preserved', 'status': 'pass'})

            capture.stall = True
            response, event, duration = run()
            assert not response['success'] and event is None and duration < 14, duration
            results.append({'case': 'stalled SMTP fails within bounded wait', 'seconds': round(duration, 2)})
        finally:
            # Receipt files contain only hashes but should not outlive this fixture.
            import hashlib
            receipt_dir = Path(tempfile.gettempdir()) / ('nikki-enquiries-' + hashlib.sha256(str(root).encode()).hexdigest()[:16])
            shutil.rmtree(receipt_dir, ignore_errors=True)
            capture.shutdown()
            capture.server_close()
    print(json.dumps({'status': 'pass', 'external_delivery': False, 'cases': results}, indent=2))


if __name__ == '__main__':
    main()
