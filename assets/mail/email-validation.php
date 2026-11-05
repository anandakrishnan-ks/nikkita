<?php
declare(strict_types=1);

/** The browser policy lives in assets/js/email-validation.js; the audit checks parity. */
function validateEnquiryEmail(string $value): array
{
    $email = preg_replace('/^\s+|\s+$/u', '', $value) ?? '';
    $parts = explode('@', $email);
    $result = ['valid' => false, 'email' => $email, 'suggestion' => ''];
    if (preg_match('/[\x00-\x1f\x7f]/', $value) || strlen($email) > 254 || count($parts) !== 2) {
        return $result;
    }
    [$local, $domain] = $parts;
    $domain = strtolower($domain);
    $result['email'] = $local . '@' . $domain;
    if ($local === '' || strlen($local) > 64 ||
        !preg_match('/^[a-z0-9!#$%&\'*+\/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&\'*+\/=?^_`{|}~-]+)*$/iD', $local)) {
        return $result;
    }
    $providers = [
        'gmail.com' => ['gamil.com', 'gmial.com', 'gmai.com', 'gmal.com', 'gmaill.com', 'gma il.com', 'gmail.co', 'gmail.con', 'gmail.cmo', 'gmail.cm', 'gmail.om', 'gmail.comm', 'gmailcom', 'gnail.com', 'gmaul.com', 'gamil.con'],
        'outlook.com' => ['outlok.com', 'outllook.com', 'outloook.com', 'outloo.com', 'oulook.com', 'outlokk.com', 'outlook.co', 'outlook.con', 'outlook.cmo', 'outlook.cm', 'outlook.comm', 'outlookcom'],
        'hotmail.com' => ['hotmal.com', 'hotmial.com', 'hotamil.com', 'hotmai.com', 'hotmaill.com', 'hotnail.com', 'hotmil.com', 'hotmail.co', 'hotmail.con', 'hotmail.cmo', 'hotmail.cm', 'hotmail.comm', 'hotmailcom'],
        'yahoo.com' => ['yaho.com', 'yhaoo.com', 'yaoo.com', 'yahooo.com', 'yahho.com', 'yahhoo.com', 'yahoo.co', 'yahoo.con', 'yahoo.cmo', 'yahoo.cm', 'yahoo.comm', 'yahoocom'],
        'icloud.com' => ['icoud.com', 'iclod.com', 'iclould.com', 'icluod.com', 'iclou.com', 'icloud.co', 'icloud.con', 'icloud.cmo', 'icloud.cm', 'icloud.comm', 'icloudcom'],
    ];
    foreach ($providers as $provider => $typos) {
        if (in_array($domain, $typos, true)) {
            $result['suggestion'] = $local . '@' . $provider;
            return $result;
        }
    }
    $labels = explode('.', $domain);
    if (count($labels) < 2 || !preg_match('/^(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})$/iD', end($labels))) {
        return $result;
    }
    foreach ($labels as $label) {
        if (!preg_match('/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/iD', $label)) {
            return $result;
        }
    }
    $result['valid'] = true;
    return $result;
}
