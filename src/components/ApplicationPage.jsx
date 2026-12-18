import { useEffect, useRef, useState } from 'react';
import HtmlMarkup from './HtmlMarkup.jsx';
import { applicationWizardMarkup } from '../markup/application.js';

function formatShillings(amount) {
  return `KSh ${Number(amount).toLocaleString('en-KE')}`;
}

export default function ApplicationPage({ amount, fee }) {
  const wizardRef = useRef(null);
  const [error, setError] = useState('');
  const [complete, setComplete] = useState(false);

  useEffect(() => {
    const wizard = wizardRef.current?.querySelector('.wizard-wrap');
    if (!wizard) return undefined;

    let currentStep = 1;
    const panels = [...wizard.querySelectorAll('.wiz-step-panel')];
    const steps = [...wizard.querySelectorAll('.wstep')];
    const connectors = [...wizard.querySelectorAll('.wconn')];
    const progress = wizard.querySelector('#wiz-prog');
    const stepInfo = wizard.querySelector('#wiz-step-info');
    const previousButton = wizard.querySelector('[data-wizard-prev]');
    const nextButton = wizard.querySelector('[data-wizard-next]');

    if (amount) {
      const amountInput = wizard.querySelector('.wiz-step-panel[data-panel="2"] input[type="number"]');
      const productSelect = wizard.querySelector('.wiz-step-panel[data-panel="2"] select');
      if (amountInput) amountInput.value = String(amount);
      if (productSelect) {
        const product = Number(amount) <= 10000 ? 'Hustler Micro' : Number(amount) <= 50000 ? 'Hustler Personal' : 'Hustler Biashara';
        const option = [...productSelect.options].find((item) => item.textContent.startsWith(product));
        if (option) productSelect.value = option.value;
      }
    }

    function refreshReview() {
      const accountPanel = wizard.querySelector('.wiz-step-panel[data-panel="1"]');
      const loanPanel = wizard.querySelector('.wiz-step-panel[data-panel="2"]');
      const applicant = accountPanel?.querySelector('.form-group input[type="text"]')?.value.trim() || '—';
      const product = loanPanel?.querySelector('select')?.value || '—';
      const principal = Number(loanPanel?.querySelector('input[type="number"]')?.value || 0);
      const term = loanPanel?.querySelectorAll('select')[1]?.value || '';
      const months = Number(term.match(/\d+/)?.[0] || 0);
      const schedule = [[1000,199],[3000,299],[5000,399],[10000,599],[20000,999],[30000,1499],[50000,1600],[100000,4999]];
      const scheduledFee = schedule.find(([tier]) => principal <= tier)?.[1] ?? schedule.at(-1)[1];
      const withdrawalFee = Number(fee) > 0 ? Number(fee) : scheduledFee;
      const interest = principal * 0.016 * months;
      const total = principal + interest;
      const monthly = months > 0 ? total / months : 0;
      const rows = wizard.querySelectorAll('.review-row .rv');
      const values = [
        applicant,
        product,
        formatShillings(principal),
        `${formatShillings(withdrawalFee)} (deducted from disbursement)`,
        `${formatShillings(principal - withdrawalFee)} to M-Pesa`,
        term || '—',
        formatShillings(total),
        formatShillings(monthly),
        'Confirmed before offer acceptance',
      ];
      rows.forEach((row, index) => { if (values[index] !== undefined) row.textContent = values[index]; });
    }

    function showStep(step) {
      currentStep = Math.max(1, Math.min(6, step));
      if (currentStep === 6) refreshReview();
      panels.forEach((panel) => panel.classList.toggle('active', Number(panel.dataset.panel) === currentStep));
      steps.forEach((item) => {
        const itemStep = Number(item.dataset.step);
        item.classList.toggle('active', itemStep === currentStep);
        item.classList.toggle('done', itemStep < currentStep);
        const number = item.querySelector('.wstep-num');
        const subtitle = item.querySelector('.wstep-sub');
        if (number) number.textContent = itemStep < currentStep ? '✓' : String(itemStep);
        if (subtitle) subtitle.textContent = itemStep < currentStep ? 'Completed' : itemStep === currentStep ? 'In Progress' : 'Pending';
      });
      connectors.forEach((connector, index) => connector.classList.toggle('done', index < currentStep - 1));
      if (progress) progress.style.width = `${(currentStep / 6) * 100}%`;
      if (stepInfo) stepInfo.textContent = `Step ${currentStep} of 6`;
      if (previousButton) previousButton.disabled = currentStep === 1;
      if (nextButton) nextButton.textContent = currentStep === 6 ? 'Prepare Application' : 'Save & Continue →';
      setError('');
    }

    function validateStep() {
      const panel = panels.find((item) => Number(item.dataset.panel) === currentStep);
      if (!panel) return true;
      panel.querySelectorAll('input, select, textarea').forEach((field) => field.setCustomValidity(''));

      const fields = [...panel.querySelectorAll('input, select, textarea')];
      for (const field of fields) {
        const value = field.value.trim();
        if (field.type === 'checkbox') {
          if (!field.checked) return showInvalid(field, 'Please confirm each required item before continuing.');
          continue;
        }
        if (field.type === 'email' && !value) continue;
        if (!value) return showInvalid(field, 'Complete this field before continuing.');
        if (field.type === 'email' && !field.validity.valid) return showInvalid(field, 'Enter a valid email address or leave this field blank.');
        if (field.type === 'number' && Number(value) <= 0) return showInvalid(field, 'Enter a loan amount greater than zero.');
        if (field.type === 'tel' && !/^(?:0[17]\d{8}|\+254[17]\d{8})$/.test(value.replace(/[\s-]/g, ''))) {
          return showInvalid(field, 'Enter a valid Kenyan mobile number.');
        }
        if ((field.id === 'application-id-check' || field.previousElementSibling?.textContent?.includes('National ID')) && !/^\d{6,10}$/.test(value)) {
          return showInvalid(field, 'Enter a National ID number using 6 to 10 digits.');
        }
        if (field.type === 'password' && !/^\d{4}$/.test(value)) return showInvalid(field, 'Enter a four-digit PIN.');
        if (field.placeholder?.includes('6-digit OTP') && !/^\d{6}$/.test(value)) return showInvalid(field, 'Enter the six-digit verification code.');
      }
      return true;
    }

    function showInvalid(field, message) {
      setError(message);
      field.focus();
      return false;
    }

    const handlePrevious = () => showStep(currentStep - 1);
    const handleNext = () => {
      if (!validateStep()) return;
      if (currentStep < 6) {
        showStep(currentStep + 1);
        return;
      }
      setComplete(true);
      setError('');
      if (previousButton) previousButton.disabled = true;
      if (nextButton) {
        nextButton.textContent = 'Application Prepared';
        nextButton.disabled = true;
      }
    };

    previousButton?.addEventListener('click', handlePrevious);
    nextButton?.addEventListener('click', handleNext);
    showStep(1);

    return () => {
      previousButton?.removeEventListener('click', handlePrevious);
      nextButton?.removeEventListener('click', handleNext);
    };
  }, [amount, fee]);

  return (
    <main className="application-page">
      <a className="application-back" href="#home">← Back to Hustler Loans</a>
      <div className="application-page-heading">
        <span className="sec-eyebrow">Loan Application</span>
        <h1>Apply in <em>Six Simple Steps</em></h1>
        {amount && <p className="application-selected-amount">Selected loan amount: {formatShillings(amount)}</p>}
      </div>
      {error && <p className="application-form-message error" role="alert">{error}</p>}
      <div ref={wizardRef} className="application-form">
        <HtmlMarkup html={applicationWizardMarkup} />
      </div>
      {complete && (
        <p className="application-form-message success" role="status">
          Application prepared. This front-end preview does not send or store your information.
        </p>
      )}
    </main>
  );
}
