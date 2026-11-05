/* Keep the matching server policy in assets/mail/email-validation.php in sync.
 * Provider corrections are explicit: unfamiliar business domains are accepted.
 */
(function (root) {
  'use strict';
  var providers = {
    'gmail.com': ['gamil.com', 'gmial.com', 'gmai.com', 'gmal.com', 'gmaill.com', 'gma il.com', 'gmail.co', 'gmail.con', 'gmail.cmo', 'gmail.cm', 'gmail.om', 'gmail.comm', 'gmailcom', 'gnail.com', 'gmaul.com', 'gamil.con'],
    'outlook.com': ['outlok.com', 'outllook.com', 'outloook.com', 'outloo.com', 'oulook.com', 'outlokk.com', 'outlook.co', 'outlook.con', 'outlook.cmo', 'outlook.cm', 'outlook.comm', 'outlookcom'],
    'hotmail.com': ['hotmal.com', 'hotmial.com', 'hotamil.com', 'hotmai.com', 'hotmaill.com', 'hotnail.com', 'hotmil.com', 'hotmail.co', 'hotmail.con', 'hotmail.cmo', 'hotmail.cm', 'hotmail.comm', 'hotmailcom'],
    'yahoo.com': ['yaho.com', 'yhaoo.com', 'yaoo.com', 'yahooo.com', 'yahho.com', 'yahhoo.com', 'yahoo.co', 'yahoo.con', 'yahoo.cmo', 'yahoo.cm', 'yahoo.comm', 'yahoocom'],
    'icloud.com': ['icoud.com', 'iclod.com', 'iclould.com', 'icluod.com', 'iclou.com', 'icloud.co', 'icloud.con', 'icloud.cmo', 'icloud.cm', 'icloud.comm', 'icloudcom']
  };
  var typos = Object.create(null);
  Object.keys(providers).forEach(function (provider) {
    providers[provider].forEach(function (typo) { typos[typo] = provider; });
  });
  function validate(value) {
    var email = value.trim();
    var parts = email.split('@');
    var result = { valid: false, email: email, suggestion: '' };
    // Reject controls before trimming, rather than hiding header injection.
    if (/[\x00-\x1f\x7f]/.test(value) || email.length > 254 || parts.length !== 2) return result;
    var local = parts[0], domain = parts[1].toLowerCase();
    result.email = local + '@' + domain;
    // ASCII dot-atom addresses, including plus tags; no quoted/header syntax.
    if (!local || local.length > 64 || !/^[a-z0-9!#$%&'*+\-/=?^_`{|}~]+(?:\.[a-z0-9!#$%&'*+\-/=?^_`{|}~]+)*$/i.test(local)) return result;
    if (typos[domain]) {
      result.suggestion = local + '@' + typos[domain];
      return result;
    }
    var labels = domain.split('.');
    if (labels.length < 2 || labels.some(function (label) {
      return !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label);
    }) || !/^(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})$/i.test(labels[labels.length - 1])) return result;
    result.valid = true;
    return result;
  }
  root.NikkiEmail = { validate: validate };
})(typeof window === 'undefined' ? globalThis : window);
