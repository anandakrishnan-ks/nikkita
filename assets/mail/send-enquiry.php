<?php
declare(strict_types=1);

use PHPMailer\PHPMailer\PHPMailer;

header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: no-store');
header('X-Content-Type-Options: nosniff');

function respond(int $status, string $message, array $extra = []): void
{
    http_response_code($status);
    echo json_encode(array_merge(['success' => $status === 200, 'message' => $message], $extra));
    exit;
}

function field(string $key, int $max = 500): string
{
    $value = $_POST[$key] ?? '';
    if (!is_string($value)) {
        respond(400, 'Please check your form details and try again.');
    }
    $value = trim(preg_replace('/[\x00-\x1F\x7F]/u', ' ', $value) ?? '');
    if (strlen($value) > $max) {
        respond(400, 'Please shorten your response and try again.');
    }
    return $value;
}

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    header('Allow: POST');
    respond(405, 'This endpoint accepts form submissions only.');
}
if ((int) ($_SERVER['CONTENT_LENGTH'] ?? 0) > 20000) {
    respond(413, 'Your enquiry is too long. Please shorten it and try again.');
}

$config = require dirname(__DIR__, 2) . '/config.php';
if (!$config['smtp_password'] || !$config['recaptcha_secret']) {
    error_log('Nikki enquiry mailer is missing its private configuration.');
    respond(503, 'The enquiry service is temporarily unavailable. Please email us directly.');
}

$origin = $_SERVER['HTTP_ORIGIN'] ?? '';
if ($origin !== '' && !in_array(parse_url($origin, PHP_URL_HOST), [$config['allowed_host'], 'www.' . $config['allowed_host']], true)) {
    respond(403, 'This submission could not be verified.');
}

// Never deliver or qualify a filled honeypot as a successful lead.
if (field('company_site', 200) !== '' || field('website', 200) !== '') {
    respond(400, 'This submission could not be verified.');
}

$name = field('name', 120);
require __DIR__ . '/email-validation.php';
$rawEmail = $_POST['email'] ?? '';
if (!is_string($rawEmail)) {
    respond(400, 'Please enter a valid email address.', ['errors' => ['email' => 'Please enter a valid email address.']]);
}
$emailCheck = validateEnquiryEmail($rawEmail);
if (!$emailCheck['valid']) {
    $message = $emailCheck['suggestion'] !== '' ? 'Did you mean ' . $emailCheck['suggestion'] . '?' : 'Enter a valid email, such as you@company.com.';
    respond(422, $message, ['errors' => ['email' => $message], 'suggestion' => $emailCheck['suggestion']]);
}
$email = $emailCheck['email'];
$phone = field('phone', 32);
$dialCode = field('dial_code', 8);
$formId = field('form_id', 80);
$token = field('g-recaptcha-response', 3000);
if ($name === '' || $phone === '' || !preg_match('/^[a-z0-9-]{2,80}$/', $formId) || $token === '') {
    respond(400, 'Please complete the required fields and try again.');
}
$rules = json_decode(file_get_contents(__DIR__ . '/form-rules.json'), true);
if (!is_array($rules)) {
    error_log('Nikki enquiry form rules are unavailable.');
    respond(503, 'The enquiry service is temporarily unavailable. Please email us directly.');
}
if (!isset($rules[$formId])) {
    respond(400, 'Please refresh the page and submit a website enquiry form.');
}
$errors = [];
foreach ($rules[$formId]['required'] as $required) {
    $value = field($required, in_array($required, ['message', 'requirement'], true) ? 4000 : 500);
    if ($value === '' || ($required === 'consent' && $value !== 'yes')) {
        $errors[$required] = $required === 'consent' ? 'Please agree before submitting your enquiry.' : 'Please complete this field.';
    }
}
foreach ($rules[$formId]['choices'] as $key => $choices) {
    $value = field($key);
    if ($value !== '' && !in_array($value, $choices, true)) {
        $errors[$key] = 'Please choose one of the available options.';
    }
}
if ($errors !== []) {
    respond(422, 'Please check the highlighted fields.', ['errors' => $errors]);
}
if (!preg_match('/^\+[1-9][0-9]{0,5}$/', $dialCode)) {
    respond(400, 'Please choose a valid country code.');
}
$normalizedPhone = preg_replace('/[\s().-]+/', '', $phone);
if ($dialCode !== '' && str_starts_with($normalizedPhone, $dialCode)) {
    $normalizedPhone = substr($normalizedPhone, strlen($dialCode));
}
if (!preg_match('/^[0-9]{6,15}$/', $normalizedPhone) || strlen(ltrim($dialCode, '+') . $normalizedPhone) > 15) {
    respond(422, 'Please enter a valid phone number.', ['errors' => ['phone' => 'Choose your country code and enter a valid phone number (6–15 digits in total).']]);
}
$fullPhone = trim(($dialCode ?: '') . ' ' . $normalizedPhone);

$labels = [
    'company_name' => 'Company name',
    'interest' => 'Market of interest', 'message' => 'Message', 'jurisdiction' => 'Jurisdiction',
    'country' => 'Country', 'business_activity' => 'Business activity',
    'proposed_activity' => 'Proposed activity', 'business_interest' => 'Business interest',
    'service_required' => 'Service required', 'requirement' => 'Requirement',
    'preferred_licence' => 'Preferred licence', 'facility_requirement' => 'Facility requirement',
    'activity_type' => 'Activity type', 'route' => 'Route', 'lead_source' => 'Traffic source',
    'utm_medium' => 'Campaign medium', 'utm_campaign' => 'Campaign',
    'landing_page' => 'Landing page', 'form_page' => 'Form page', 'consent' => 'Consent',
];
$sourceKeys = ['lead_source', 'utm_medium', 'utm_campaign', 'landing_page', 'form_page'];
$formTitle = ucwords(str_replace('-', ' ', $formId));
$contact = ['Name' => $name, 'Email' => $email, 'Phone' => $fullPhone];
$details = [];
$source = ['Form' => $formTitle];
foreach ($labels as $key => $label) {
    $value = field($key, $key === 'requirement' || $key === 'message' ? 4000 : 500);
    if ($value !== '') {
        if (in_array($key, $sourceKeys, true)) {
            $source[$label] = $value;
        } else {
            $details[$label] = $value;
        }
    }
}

// All field checks complete before CAPTCHA or SMTP can run.
$verifyRequest = http_build_query([
    'secret' => $config['recaptcha_secret'],
    'response' => $token,
    'remoteip' => $_SERVER['REMOTE_ADDR'] ?? '',
]);
if (!function_exists('curl_init')) {
    error_log('Nikki enquiry mailer requires the PHP cURL extension.');
    respond(503, 'Verification is temporarily unavailable. Please try again.');
}
$curl = curl_init('https://www.google.com/recaptcha/api/siteverify');
if ($curl === false) {
    respond(503, 'Verification is temporarily unavailable. Please try again.');
}
curl_setopt_array($curl, [
    CURLOPT_POST => true,
    CURLOPT_POSTFIELDS => $verifyRequest,
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_TIMEOUT => 10,
    CURLOPT_CONNECTTIMEOUT => 5,
    CURLOPT_SSL_VERIFYPEER => true,
]);
$verifyStarted = microtime(true);
$verifyBody = curl_exec($curl);
$verifyCode = curl_getinfo($curl, CURLINFO_RESPONSE_CODE);
curl_close($curl);
$verification = is_string($verifyBody) ? json_decode($verifyBody, true) : null;
$verifyMilliseconds = (microtime(true) - $verifyStarted) * 1000;
if ($verifyCode !== 200 || !is_array($verification)) {
    respond(503, 'Verification is temporarily unavailable. Please try again.');
}
if (empty($verification['success']) || ($verification['action'] ?? '') !== 'enquiry' ||
    !in_array($verification['hostname'] ?? '', [$config['allowed_host'], 'www.' . $config['allowed_host']], true) ||
    (float) ($verification['score'] ?? 0) < (float) $config['recaptcha_min_score']) {
    respond(403, 'We could not verify your submission. Please refresh the page and try again.');
}

$successMessage = 'Thank you. Your enquiry has been sent. We will get back to you shortly.';
// Private, short-lived hashes only: no contact details or message bodies on disk.
// Locking the content fingerprint covers double clicks, tabs and lost responses.
$dedupDirectory = sys_get_temp_dir() . '/nikki-enquiries-' . substr(hash('sha256', dirname(__DIR__, 2)), 0, 16);
$oldMask = umask(0077);
$directoryReady = is_dir($dedupDirectory) || @mkdir($dedupDirectory, 0700);
umask($oldMask);
if (!$directoryReady) {
    respond(503, 'The enquiry service is temporarily unavailable. Please try again shortly.');
}
$fingerprint = hash('sha256', json_encode([$formId, $contact, $details]));
$receiptPath = $dedupDirectory . '/' . $fingerprint;
$oldMask = umask(0077);
$receipt = @fopen($receiptPath, 'c+');
umask($oldMask);
if ($receipt === false) {
    respond(503, 'The enquiry service is temporarily unavailable. Please try again shortly.');
}
if (!flock($receipt, LOCK_EX | LOCK_NB)) {
    fclose($receipt);
    header('Retry-After: 3');
    respond(409, 'This enquiry is already being sent. Please wait a moment before trying again.');
}
$receivedAt = (int) stream_get_contents($receipt);
if ($receivedAt > time() - 600) {
    flock($receipt, LOCK_UN);
    fclose($receipt);
    respond(200, $successMessage, ['duplicate' => true]);
}

// Prune expired records while respecting requests holding a delivery lock.
if (random_int(1, 100) === 1) {
    foreach (glob($dedupDirectory . '/*') ?: [] as $oldReceipt) {
        if ($oldReceipt === $receiptPath || filemtime($oldReceipt) > time() - 3600) continue;
        $oldFile = @fopen($oldReceipt, 'r+');
        if ($oldFile !== false) {
            if (flock($oldFile, LOCK_EX | LOCK_NB)) {
                @unlink($oldReceipt);
                flock($oldFile, LOCK_UN);
            }
            fclose($oldFile);
        }
    }
}
$lines = ['New website enquiry', '', 'Form: ' . $formTitle, '', 'Contact details', 'Name: ' . $name, 'Email: ' . $email, 'Phone: ' . $fullPhone];
if ($details !== []) {
    $lines[] = '';
    $lines[] = 'Enquiry details';
    foreach ($details as $label => $value) {
        $lines[] = $label . ': ' . $value;
    }
}
$lines[] = '';
$lines[] = 'Submission details';
foreach ($source as $label => $value) {
    $lines[] = $label . ': ' . $value;
}

require __DIR__ . '/email-templates.php';
require __DIR__ . '/vendor/phpmailer/Exception.php';
require __DIR__ . '/vendor/phpmailer/PHPMailer.php';
require __DIR__ . '/vendor/phpmailer/SMTP.php';

function configuredMailer(array $config): PHPMailer
{
    $mail = new PHPMailer(true);
    $mail->isSMTP();
    $mail->Host = (string) $config['smtp_host'];
    $mail->Port = (int) $config['smtp_port'];
    $mail->SMTPAuth = true;
    $mail->Timeout = 10;
    // SMTP's command wait is separate from PHPMailer's connection timeout.
    $mail->getSMTPInstance()->Timelimit = 10;
    $mail->SMTPKeepAlive = true;
    $mail->Username = (string) $config['smtp_user'];
    $mail->Password = (string) $config['smtp_password'];
    $mail->SMTPSecure = $config['smtp_encryption'] === 'tls' ? PHPMailer::ENCRYPTION_STARTTLS : PHPMailer::ENCRYPTION_SMTPS;
    $mail->CharSet = 'UTF-8';
    $mail->isHTML(true);
    return $mail;
}

$deliveryStarted = microtime(true);
try {
    $mail = configuredMailer($config);
    $mail->setFrom((string) $config['smtp_user'], 'Nikki Advisory Website');
    $mail->addAddress((string) $config['mail_to']);
    $mail->addReplyTo($email, $name);
    $mail->Subject = 'New website enquiry | ' . $formTitle;
    $mail->Body = staffEmailHtml($formTitle, $contact, $details, $source);
    $mail->AltBody = implode("\n", $lines);
    $mail->send();
} catch (Throwable $error) {
    error_log('Nikki enquiry delivery failed: ' . $error->getMessage());
    if (isset($mail)) {
        $mail->getSMTPInstance()->close();
    }
    flock($receipt, LOCK_UN);
    fclose($receipt);
    respond(502, 'We could not send your enquiry. Please try again or email us directly.');
}

// Persist acceptance before exposing success or sending an acknowledgement.
rewind($receipt);
ftruncate($receipt, 0);
$receiptSaved = fwrite($receipt, (string) time()) !== false && fflush($receipt);
if (!$receiptSaved) error_log('Nikki enquiry receipt could not be persisted after SMTP acceptance.');
flock($receipt, LOCK_UN);
fclose($receipt);
header(sprintf('Server-Timing: verification;dur=%.1f, delivery;dur=%.1f',
    $verifyMilliseconds, (microtime(true) - $deliveryStarted) * 1000));

// The lead is delivered now. FPM and LiteSpeed can finish the browser response
// before the optional acknowledgement, without a queue or extra HTTP request.
$finishRequest = function_exists('litespeed_finish_request') ? 'litespeed_finish_request' :
    (function_exists('fastcgi_finish_request') ? 'fastcgi_finish_request' : null);
if ($finishRequest !== null) {
    ignore_user_abort(true);
    http_response_code(200);
    echo json_encode(['success' => true, 'message' => $successMessage]);
    $finishRequest();
}

try {
    // Reuse the authenticated TLS connection and remove all staff recipients.
    $reply = $mail;
    $reply->clearAllRecipients();
    $reply->clearReplyTos();
    $reply->setFrom((string) $config['smtp_user'], 'Nikki Advisory');
    $reply->addAddress($email, $name);
    $reply->addReplyTo((string) $config['mail_to'], 'Nikki Advisory');
    $reply->addCustomHeader('Auto-Submitted', 'auto-replied');
    $reply->addCustomHeader('X-Auto-Response-Suppress', 'All');
    $reply->Subject = 'We received your enquiry | Nikki Advisory';
    $reply->Body = acknowledgementEmailHtml();
    $reply->AltBody = "Hello,\n\nThank you for getting in touch. Our team has received your enquiry and will review the details you shared.\n\nWe will reply to you as soon as we can. If you would like to add anything, simply reply to this email.\n\nKind regards,\nNikki Advisory\nhttps://nikkiadvisory.com/";
    $reply->send();
} catch (Throwable $error) {
    error_log('Nikki enquiry acknowledgement failed: ' . $error->getMessage());
} finally {
    $mail->smtpClose();
}

// Other PHP servers retain delivery behavior using the same warm connection.
if ($finishRequest === null) {
    respond(200, $successMessage);
}
