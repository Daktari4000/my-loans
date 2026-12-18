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
  .replace('<div class="wstep-label">Documents<span class="wstep-sub">Pending</span>', '<div class="wstep-label">ID Number<span class="wstep-sub">Pending</span>')
  .replace(
    /<div class="wiz-step-panel" data-panel="4">[\s\S]*?<div class="wiz-step-panel" data-panel="5">/,
    '<div class="wiz-step-panel" data-panel="4"><div class="form-grid"><div class="form-group fg-full"><label class="form-label" for="application-id-check">National ID Number</label><input id="application-id-check" class="form-input" type="text" inputmode="numeric" maxlength="10" autocomplete="off" placeholder="Enter your National ID number"></div></div></div><div class="wiz-step-panel" data-panel="5">',
  )
  .replace('onclick="wizGo(wizCurrent-1)"', 'data-wizard-prev')
  .replace('onclick="wizGo(wizCurrent+1)"', 'data-wizard-next')
  .replace('Complete your application in six guided steps. All progress is auto-saved — resume anytime from your dashboard.', 'Complete the six steps to prepare your application. Your information stays on this page only.')
  .replace('<span class="rk">Net Disbursement</span>', '<span class="rk">Loan Amount to M-Pesa</span>')
  .replace('<span class="rk">Total Repayable</span>', '<span class="rk">Total Cost Including Fee</span>')
  .replace(/Step <strong>2<\/strong> of 6[^<]*<span[^>]*>[\s\S]*?<\/span> Auto-saved/, 'Step <strong>1</strong> of 6');

export const applicationOverviewMarkup = applyMarkup.replace(
  originalWizard,
  '<div class="application-start-wrap"><a class="btn-primary" href="#application">Continue to Application →</a></div>',
);
