import { applyMarkup } from './apply.js';

function extractWizard(markup) {
  const start = markup.indexOf('<div class="wizard-wrap reveal">');
  if (start < 0) throw new Error('The application wizard markup was not found.');

  const tags = /<\/?div\b[^>]*>/g;
  tags.lastIndex = start;
  let depth = 0;
  let match;
  while ((match = tags.exec(markup))) {
    if (match[0].startsWith('</')) depth -= 1;
    else if (!match[0].endsWith('/>')) depth += 1;
    if (depth === 0) return markup.slice(start, tags.lastIndex);
  }
  throw new Error('The application wizard markup is unbalanced.');
}

const originalWizard = extractWizard(applyMarkup);

export const applicationWizardMarkup = originalWizard
  .replace('class="wizard-wrap reveal"', 'class="wizard-wrap"')
  .replace('<div class="wstep-label">Documents<span class="wstep-sub">Pending</span>', '<div class="wstep-label">Identity Check<span class="wstep-sub">Pending</span>')
  .replace(
    '<input class="form-input" type="text" placeholder="As written on your National ID">',
    '<input id="application-full-name" class="form-input" type="text" autocomplete="name" placeholder="As written on your National ID">',
  )
  .replace(
    '<input class="form-input" type="text" placeholder="e.g. 12345678">',
    '<input id="application-national-id" class="form-input" type="text" inputmode="numeric" autocomplete="off" maxlength="10" placeholder="e.g. 12345678">',
  )
  .replace(
    '<div class="form-group"><label class="form-label">Email Address (Optional)</label><input class="form-input" type="email" placeholder="you@example.com"></div>',
    '',
  )
  .replace(
    '<div class="form-group fg-full"><label class="form-label">Create a 4-Digit PIN</label><input class="form-input" type="password" maxlength="4" placeholder="••••"><div class="form-hint">Used to log into your Hustler Loans dashboard.</div></div>',
    '',
  )
  .replace(
    'This must be the M-Pesa number registered in your National ID name. We will send an STK push to verify.',
    'This must be the M-Pesa number registered in your name. Payment prompts are issued only after an approved offer; this form never collects a PIN or payment code.',
  )
  .replace(
    '<div class="form-group"><label class="form-label">ID Verification Code</label><input class="form-input" type="text" placeholder="Enter the 6-digit OTP sent to your phone"></div>',
    '',
  )
  .replace(
    '<div class="form-group fg-full">\n              <label class="form-label">M-Pesa Number for Disbursement</label>\n              <input class="form-input" type="tel" placeholder="07XX XXX XXX">\n              <div class="form-hint">This must be the M-Pesa number registered in your name. Payment prompts are issued only after an approved offer; this form never collects a PIN or payment code.</div>\n            </div>\n            ',
    '',
  )
  .replace(
    /<div class="wiz-step-panel" data-panel="4">[\s\S]*?<div class="wiz-step-panel" data-panel="5">/,
    '<div class="wiz-step-panel" data-panel="4"><div class="form-grid"><div class="form-group fg-full"><div class="comp-alert success" style="margin:0;"><div class="comp-alert-icon"><span data-ui-icon="shield" data-size="20"></span></div><div><strong>Email sign-in verified.</strong> We never collect an SMS OTP, M-Pesa PIN, payment code, or password in this application.</div></div></div></div></div><div class="wiz-step-panel" data-panel="5">',
  )
  .replace('onclick="wizGo(wizCurrent-1)"', 'data-wizard-prev')
  .replace('onclick="wizGo(wizCurrent+1)"', 'data-wizard-next')
  .replace('Complete your application in six guided steps. All progress is auto-saved — resume anytime from your dashboard.', 'Complete the six steps to prepare your application. Your information stays on this page only.')
  .replace('<span class="rk">Net Disbursement</span>', '<span class="rk">Loan Amount to M-Pesa</span>')
  .replace('<span class="rk">Total Repayable</span>', '<span class="rk">Total Repayment</span>')
  .replace('<span class="rk">APR</span>', '<span class="rk">Indicative flat annual rate</span>')
  .replace(/Step <strong>2<\/strong> of 6[^<]*<span[^>]*>[\s\S]*?<\/span> Auto-saved/, 'Step <strong>1</strong> of 6');

export const applicationOverviewMarkup = applyMarkup.replace(
  originalWizard,
  '<div class="application-start-wrap"><a class="btn-primary" href="#application">Continue to Application →</a></div>',
);
