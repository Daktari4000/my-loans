import { useEffect, useRef, useState } from 'react';
import HtmlMarkup from './HtmlMarkup.jsx';
import BorrowerAuthPage from './BorrowerAuthPage.jsx';
import { getLoanQuote, MAX_LOAN_AMOUNT, MIN_LOAN_AMOUNT } from '../services/api/pricing.js';
import { createLendingActionClient } from '../services/api/lendingActions.js';
import { supabase } from '../lib/supabase.js';
import { applicationWizardMarkup } from '../markup/application.js';

function formatShillings(amount) {
  return `KSh ${Number(amount).toLocaleString('en-KE')}`;
}

function formatIndicativeAnnualRate(monthlyRate, months) {
  return `${(Number(monthlyRate) * Number(months) * 100).toFixed(2)}% flat annual rate`;
}

export default function ApplicationPage({ amount, fee }) {
  const wizardRef = useRef(null);
  const [error, setError] = useState('');
  const [submittedApplication, setSubmittedApplication] = useState(null);
  const [feePhone, setFeePhone] = useState('');
  const [feePayment, setFeePayment] = useState(null);
  const [feeBusy, setFeeBusy] = useState(false);
  const [authState, setAuthState] = useState('loading');
  const postAction = useRef(createLendingActionClient());

  async function requestFeePayment() {
    if (!submittedApplication?.id || !feePhone.trim()) {
      setError('Enter the M-Pesa number to charge.');
      return;
    }
    setFeeBusy(true); setError('');
    try {
      const result = await postAction.current(`/applications/${encodeURIComponent(submittedApplication.id)}/payments/fee`, {
        phone_number: feePhone.trim(),
      });
      setFeePayment(result);
    } catch (paymentError) { setError(paymentError.message); }
    finally { setFeeBusy(false); }
  }

  useEffect(() => {
    if (!supabase) {
      setAuthState('unconfigured');
      return undefined;
    }
    let mounted = true;
    supabase.auth.getSession().then(({ data, error: sessionError }) => {
      if (!mounted) return;
      if (sessionError) {
        setError('Authentication is unavailable. Please sign in again.');
        setAuthState('signed-out');
        return;
      }
      setAuthState(data.session ? 'signed-in' : 'signed-out');
    });
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      if (mounted) setAuthState(session ? 'signed-in' : 'signed-out');
    });
    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, []);

  useEffect(() => {
    if (authState !== 'signed-in') return undefined;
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

    const amountInput = wizard.querySelector('.wiz-step-panel[data-panel="2"] input[type="number"]');
    const productSelect = wizard.querySelector('.wiz-step-panel[data-panel="2"] select');
    if (amountInput) {
      amountInput.min = String(MIN_LOAN_AMOUNT);
      amountInput.max = String(MAX_LOAN_AMOUNT);
      amountInput.step = '1';
    }
    if (amount) {
      if (amountInput) {
        amountInput.value = String(amount);
      }
      if (productSelect) {
        const value = Number(amount);
        const product = value <= 10000
          ? 'Hustler Micro'
          : value <= 50000
            ? 'Hustler Personal'
            : value <= 100000
              ? 'Hustler Biashara'
              : value <= 500000
                ? 'Hustler Boost'
                : 'Hustler Stock';
        const option = [...productSelect.options].find((item) => item.textContent.startsWith(product));
        if (option) productSelect.value = option.value;
      }
    }

    let reviewController;
    let reviewedPrincipal = null;
    async function refreshReview() {
      reviewController?.abort();
      reviewController = new AbortController();
      const controller = reviewController;
      reviewedPrincipal = null;
      const accountPanel = wizard.querySelector('.wiz-step-panel[data-panel="1"]');
      const loanPanel = wizard.querySelector('.wiz-step-panel[data-panel="2"]');
      const applicant = accountPanel?.querySelector('.form-group input[type="text"]')?.value.trim() || '—';
      const product = loanPanel?.querySelector('select')?.value || '—';
      const principal = Number(loanPanel?.querySelector('input[type="number"]')?.value || 0);
      const rows = wizard.querySelectorAll('.review-row .rv');
      const show = (values) => rows.forEach((row, index) => {
        if (values[index] !== undefined) row.textContent = values[index];
      });
      show([applicant, product, formatShillings(principal), 'Loading quote…', '—', '12 months', '—', '—', 'Loading quote…']);
      try {
        const quote = await getLoanQuote(principal, controller.signal);
        if (currentStep !== 6 || controller.signal.aborted) return;
        reviewedPrincipal = Number(quote.principal);
        show([
          applicant, product, formatShillings(quote.principal),
          formatShillings(quote.withdrawal_fee) + (quote.refund_preview ? ' · proposed return if charged' : ''),
          formatShillings(quote.principal) + ' to M-Pesa after approval',
          quote.months + ' months', formatShillings(quote.total_repayment),
          formatShillings(quote.instalments[0]), formatIndicativeAnnualRate(quote.monthly_rate, quote.months),
        ]);
      } catch (error) {
        if (error.name !== 'AbortError' && currentStep === 6) {
          show([applicant, product, formatShillings(principal), 'Quote unavailable', '—', '—', '—', '—', '—']);
          setError('A quote is unavailable for this amount. Choose a supported package or try again.');
        }
      }
    }

    function showStep(step) {
      if (step !== 6) {
        reviewController?.abort();
        reviewedPrincipal = null;
      }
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
        if (field.type === 'number' && (Number(value) < MIN_LOAN_AMOUNT || Number(value) > MAX_LOAN_AMOUNT)) {
          return showInvalid(field, `Enter a whole loan amount between ${formatShillings(MIN_LOAN_AMOUNT)} and ${formatShillings(MAX_LOAN_AMOUNT)}.`);
        }
        if (field.type === 'tel' && !/^(?:0[17]\d{8}|\+254[17]\d{8})$/.test(value.replace(/[\s-]/g, ''))) {
          return showInvalid(field, 'Enter a valid Kenyan mobile number.');
        }
        if ((field.id === 'application-id-check' || field.previousElementSibling?.textContent?.includes('National ID')) && !/^\d{6,10}$/.test(value)) {
          return showInvalid(field, 'Enter a National ID number using 6 to 10 digits.');
        }
      }
      return true;
    }

    function showInvalid(field, message) {
      setError(message);
      field.focus();
      return false;
    }

    const handlePrevious = () => showStep(currentStep - 1);
    let submitting = false;
    const handleNext = async () => {
      if (submitting || !validateStep()) return;
      if (currentStep < 6) {
        showStep(currentStep + 1);
        return;
      }
      const fields = (step) => [...wizard.querySelectorAll(
        '.wiz-step-panel[data-panel="' + step + '"] select, .wiz-step-panel[data-panel="' + step + '"] input, .wiz-step-panel[data-panel="' + step + '"] textarea'
      )];
      const identity = fields(1);
      const loan = fields(2);
      const business = fields(3);
      const payment = fields(5);
      const value = (field) => field?.value.trim() || '';
      const fullName = value(wizard.querySelector('#application-full-name')) || value(identity[0]);
      const nationalId = value(wizard.querySelector('#application-national-id')) || value(identity[1]);
      if (reviewedPrincipal === null || reviewedPrincipal !== Number(value(loan[1]))) {
        setError('Please wait for a valid loan quote before submitting. Return to the loan details to try again.');
        return;
      }
      const details = {
        product: value(loan[0]), purpose: value(loan[3]), description: value(loan[4]),
        business_type: value(business[0]), county: value(business[1]),
        years_in_business: value(business[2]), monthly_income: value(business[3]),
        business_registration: value(business[4]), business_bank: value(business[5]),
        mpesa_phone: value(identity[2]),
        repayment_method: value(payment[0]),
      };
      submitting = true;
      if (nextButton) { nextButton.disabled = true; nextButton.textContent = 'Submitting…'; }
      setError('');
      try {
        const result = await postAction.current('/applications', {
          amount: Number(value(loan[1])),
          full_name: fullName,
          national_id_number: nationalId,
          details,
        });
        setSubmittedApplication(result);
      } catch (error) {
        setError(error.message);
      } finally {
        submitting = false;
        if (nextButton) { nextButton.disabled = false; nextButton.textContent = 'Submit Application'; }
      }
    };

    previousButton?.addEventListener('click', handlePrevious);
    nextButton?.addEventListener('click', handleNext);
    showStep(1);

    return () => {
      reviewController?.abort();
      previousButton?.removeEventListener('click', handlePrevious);
      nextButton?.removeEventListener('click', handleNext);
    };
  }, [amount, fee, authState]);

  if (authState === 'loading') {
    return <main className="application-page"><p className="application-form-message">Checking your secure sign-in…</p></main>;
  }
  if (authState === 'unconfigured') {
    return <main className="application-page"><p className="application-form-message error" role="alert">Secure sign-in is not configured.</p></main>;
  }
  if (authState === 'signed-out') return <BorrowerAuthPage mode="signup" redirectTo="/application" />;

  return (
    <main className="application-page">
      <a className="application-back" href="/">← Back to Hustler Loans</a>
      <div className="application-page-heading">
        <span className="sec-eyebrow">Loan Application</span>
        <h1>Apply in <em>Six Simple Steps</em></h1>
        {amount && <p className="application-selected-amount">Selected loan amount: {formatShillings(amount)}</p>}
      </div>
      {submittedApplication ? (
        <section className="application-account" aria-labelledby="application-account-title">
          <header className="application-account-head">
            <span className="application-account-status">Application recorded</span>
            <h2 id="application-account-title">Your application</h2>
            <p>Reference {submittedApplication.application_reference || submittedApplication.id}</p>
            <p>Status {String(submittedApplication.status || 'SUBMITTED').replaceAll('_', ' ')}</p>
          </header>
          {submittedApplication.account_status === 'active' ? (
            <p><a className="btn-primary" href="/dashboard/applications">View my applications</a></p>
          ) : (
            <>
              <p>Your borrower account remains pending while the application is reviewed. Pay only through the official M-Pesa prompt when the application is in the fee-payment stage.</p>
              <div className="application-fee-card" aria-live="polite">
                <h3>Withdrawal fee payment</h3>
                <p>Nothing is complete until Safaricom confirms the transaction. Never share your M-Pesa PIN with Hustler Loans.</p>
                <label htmlFor="application-fee-phone">M-Pesa number</label>
                <input id="application-fee-phone" type="tel" inputMode="tel" autoComplete="tel" value={feePhone}
                  onChange={(event) => setFeePhone(event.target.value)} placeholder="07XX XXX XXX" />
                <button className="btn-primary" type="button" disabled={feeBusy || feePayment?.payment_status === 'pending'} onClick={requestFeePayment}>
                  {feeBusy ? 'Requesting…' : feePayment?.payment_status === 'pending' ? 'M-Pesa prompt requested' : 'Request official M-Pesa prompt'}
                </button>
                {feePayment && <p>Provider status: <strong>{String(feePayment.payment_status || 'pending').replaceAll('_', ' ')}</strong>. Return here to check the server-recorded status.</p>}
              </div>
            </>
          )}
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
