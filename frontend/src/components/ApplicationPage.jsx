import { useEffect, useRef, useState } from 'react';
import HtmlMarkup from './HtmlMarkup.jsx';
import { applicationWizardMarkup } from '../markup/application.js';

function formatShillings(amount) {
  return `KSh ${Number(amount).toLocaleString('en-KE')}`;
}

function maskPhoneNumber(value) {
  const digits = String(value).replace(/\D/g, '');
  return digits.length > 3 ? `•••• ••• ${digits.slice(-3)}` : 'Not provided';
}

export default function ApplicationPage({ amount, fee }) {
  const wizardRef = useRef(null);
  const [error, setError] = useState('');
  const [submittedApplication, setSubmittedApplication] = useState(null);
  const [paymentMessage, setPaymentMessage] = useState('');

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
      const scheduledFee = schedule.find(([tier]) => principal <= tier)?.[1] ?? null;
      const withdrawalFee = Number(fee) > 0 ? Number(fee) : scheduledFee;
      const interest = principal * 0.016 * months;
      const total = principal + interest;
      const monthly = months > 0 ? total / months : 0;
      const totalCost = withdrawalFee === null ? null : total + withdrawalFee;
      const rows = wizard.querySelectorAll('.review-row .rv');
      const values = [
        applicant,
        product,
        formatShillings(principal),
        withdrawalFee === null ? 'Fee quote required' : `${formatShillings(withdrawalFee)} (due after submitting)`,
        `${formatShillings(principal)} to M-Pesa after approval`,
        term || '—',
        totalCost === null ? 'Fee quote required' : formatShillings(totalCost),
        formatShillings(monthly),
        'As shown in your loan agreement',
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
      if (nextButton) nextButton.textContent = currentStep === 6 ? 'Submit Application' : 'Save & Continue →';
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
      const accountPanel = wizard.querySelector('.wiz-step-panel[data-panel="1"]');
      const loanPanel = wizard.querySelector('.wiz-step-panel[data-panel="2"]');
      const applicantName = accountPanel?.querySelector('input[type="text"]')?.value.trim() || 'Applicant';
      const phone = accountPanel?.querySelector('input[type="tel"]')?.value.trim() || '';
      const product = loanPanel?.querySelector('select')?.value || 'Loan application';
      const principal = Number(loanPanel?.querySelector('input[type="number"]')?.value || amount || 0);
      const term = loanPanel?.querySelectorAll('select')[1]?.value || 'Term pending';
      const months = Number(term.match(/\d+/)?.[0] || 0);
      const schedule = [[1000,199],[3000,299],[5000,399],[10000,599],[20000,999],[30000,1499],[50000,1600],[100000,4999]];
      const scheduledFee = schedule.find(([tier]) => principal <= tier)?.[1] ?? null;
      const withdrawalFee = Number(fee) > 0 ? Number(fee) : scheduledFee;
      const totalCost = withdrawalFee === null ? null : principal + (principal * 0.016 * months) + withdrawalFee;
      setSubmittedApplication({ applicantName, phone, product, principal, term, withdrawalFee, totalCost, submittedAt: new Date() });
      setError('');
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
      {submittedApplication ? (
        <section className="application-account" aria-labelledby="application-account-title">
          <header className="application-account-head">
            <span className="application-account-status"><span aria-hidden="true" /> Application submitted</span>
            <h2 id="application-account-title">Your loan account</h2>
            <p>Review your withdrawal fee and follow your application progress here.</p>
          </header>

          <div className="application-account-grid">
            <div className="application-account-card application-fee-card">
              <span className="account-card-label">Withdrawal fee</span>
              <strong>{submittedApplication.withdrawalFee === null ? 'Fee confirmation required' : formatShillings(submittedApplication.withdrawalFee)}</strong>
              <p>The fee is due after you submit your application. It is separate from the loan amount and will be requested through the official M-Pesa prompt when payment integration is connected.</p>
              {submittedApplication.withdrawalFee !== null && <button className="btn-primary application-payment-button" type="button" onClick={() => setPaymentMessage('M-Pesa payment is not connected in this front-end preview. No payment has been made. The 72-hour processing period begins only after a verified payment callback.')}>Request M-Pesa payment prompt</button>}
              {paymentMessage && <p className="application-payment-message" role="status">{paymentMessage}</p>}
              <p className="application-payment-note">Never share your M-Pesa PIN. A verified payment confirmation is required before processing begins.</p>
            </div>

            <div className="application-account-card">
              <span className="account-card-label">Application details</span>
              <dl className="application-details">
                <div><dt>Applicant</dt><dd>{submittedApplication.applicantName}</dd></div>
                <div><dt>Loan product</dt><dd>{submittedApplication.product}</dd></div>
                <div><dt>Requested amount</dt><dd>{formatShillings(submittedApplication.principal)}</dd></div>
                <div><dt>Total cost including fee</dt><dd>{submittedApplication.totalCost === null ? 'Fee quote required' : formatShillings(submittedApplication.totalCost)}</dd></div>
                <div><dt>Repayment period</dt><dd>{submittedApplication.term}</dd></div>
                <div><dt>M-Pesa number</dt><dd>{maskPhoneNumber(submittedApplication.phone)}</dd></div>
                <div><dt>Submitted</dt><dd>{submittedApplication.submittedAt.toLocaleString('en-KE')}</dd></div>
              </dl>
            </div>
          </div>

          <ol className="application-progress" aria-label="Application progress">
            <li className="is-complete"><span className="progress-marker">1</span><div><strong>Application submitted</strong><p>Your application has been received in this preview.</p></div></li>
            <li className="is-current"><span className="progress-marker">2</span><div><strong>Withdrawal fee payment</strong><p>Waiting for verified M-Pesa payment confirmation.</p></div></li>
            <li><span className="progress-marker">3</span><div><strong>Application processing</strong><p>Up to 72 hours after payment confirmation.</p></div></li>
            <li><span className="progress-marker">4</span><div><strong>Loan decision and disbursement</strong><p>We will update your account when the application is reviewed.</p></div></li>
          </ol>
          <p className="application-preview-note">This front-end preview does not create or save an account, submit application data, or process payments. Those functions require the secure account and M-Pesa callback backend.</p>
        </section>
      ) : (
        <>
          {error && <p className="application-form-message error" role="alert">{error}</p>}
          <div ref={wizardRef} className="application-form">
            <HtmlMarkup html={applicationWizardMarkup} />
          </div>
        </>
      )}
    </main>
  );
}
