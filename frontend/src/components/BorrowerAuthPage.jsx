import { useEffect, useRef, useState } from 'react';
import { supabase } from '../lib/supabase.js';
import { fetchWithBearer } from '../lib/authenticatedFetch.js';
import './borrower-auth.css';

const MIN_PASSWORD_LENGTH = 12;
const mobilePattern = /^(?:0[17]\d{8}|\+254[17]\d{8})$/;
const TERMS_URL = '/compliance/terms';
const PRIVACY_URL = '/compliance/privacy';

function safeRedirect(redirectTo) {
  return typeof redirectTo === 'string'
    && redirectTo.startsWith('/')
    && !redirectTo.startsWith('//')
    && !redirectTo.includes('\\')
    ? redirectTo
    : '/dashboard';
}

function normalizeMobile(value) {
  return value.trim().replace(/[\s-]/g, '');
}

function redirectUrl(path) {
  return new URL(path, window.location.origin).toString();
}

function friendlyAuthError(error, fallback) {
  const detail = `${error?.message || ''}`.toLowerCase();
  if (detail.includes('invalid login credentials')) return 'The email or password is incorrect.';
  if (detail.includes('email not confirmed')) return 'Confirm your email address before signing in.';
  if (detail.includes('password')) return 'Choose a stronger password and try again.';
  if (detail.includes('rate limit') || detail.includes('too many')) return 'Please wait a moment before trying again.';
  return fallback;
}

async function recordBorrowerPolicyAcceptance() {
  const response = await fetchWithBearer('/api/v1/security/borrower/policy-acceptance', {
    method: 'POST',
  });
  if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('Policy acceptance could not be recorded.');
  }
  const payload = await response.json();
  if (!payload?.data?.accepted) throw new Error('Policy acceptance could not be recorded.');
}

export default function BorrowerAuthPage({ mode: initialMode = 'signin', redirectTo = '/dashboard' } = {}) {
  const recoveryMode = new URLSearchParams(window.location.search).get('mode') === 'update-password';
  const [mode, setMode] = useState(recoveryMode ? 'update' : initialMode);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [mobile, setMobile] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [feedback, setFeedback] = useState(null);
  const [busy, setBusy] = useState(false);
  const [policyAccepted, setPolicyAccepted] = useState(false);
  const [consentAttempted, setConsentAttempted] = useState(false);
  const policyCheckboxRef = useRef(null);
  const consentPendingRef = useRef(false);
  const target = safeRedirect(redirectTo);

  useEffect(() => {
    if (!supabase) return undefined;
    let mounted = true;

    supabase.auth.getSession().then(({ data }) => {
      if (mounted && data.session && mode !== 'update') window.location.assign(target);
    });

    const { data: { subscription } } = supabase.auth.onAuthStateChange((event, session) => {
      if (!mounted) return;
      if (event === 'PASSWORD_RECOVERY') {
        setFeedback(null);
        setMode('update');
        return;
      }
      if (event === 'SIGNED_IN' && session && mode !== 'update' && !consentPendingRef.current) {
        window.location.assign(target);
      }
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [mode, target]);

  function switchMode(nextMode) {
    setMode(nextMode);
    setFeedback(null);
    setPassword('');
    setConfirmPassword('');
    setPolicyAccepted(false);
    setConsentAttempted(false);
  }

  function requirePolicyAcceptance() {
    setConsentAttempted(true);
    requestAnimationFrame(() => policyCheckboxRef.current?.focus());
  }

  function validatePassword() {
    if (password.length < MIN_PASSWORD_LENGTH) {
      return `Use a password with at least ${MIN_PASSWORD_LENGTH} characters.`;
    }
    if (password !== confirmPassword) return 'The passwords do not match.';
    return '';
  }

  async function submit(event) {
    event.preventDefault();
    setFeedback(null);

    if (mode === 'signin' && !policyAccepted) {
      requirePolicyAcceptance();
      return;
    }

    if (!supabase) {
      setFeedback({ type: 'error', text: 'Sign-in is temporarily unavailable. Please try again later.' });
      return;
    }

    const normalizedEmail = email.trim().toLowerCase();
    const normalizedMobile = normalizeMobile(mobile);
    if (!normalizedEmail) {
      setFeedback({ type: 'error', text: 'Enter your email address.' });
      return;
    }

    if (mode === 'signup') {
      if (fullName.trim().length < 2) {
        setFeedback({ type: 'error', text: 'Enter your full legal name.' });
        return;
      }
      if (!mobilePattern.test(normalizedMobile)) {
        setFeedback({ type: 'error', text: 'Enter a valid Kenyan mobile number.' });
        return;
      }
      const passwordError = validatePassword();
      if (passwordError) {
        setFeedback({ type: 'error', text: passwordError });
        return;
      }
    }

    if ((mode === 'signin' || mode === 'forgot') && !password && mode === 'signin') {
      setFeedback({ type: 'error', text: 'Enter your password.' });
      return;
    }

    if (mode === 'update') {
      const passwordError = validatePassword();
      if (passwordError) {
        setFeedback({ type: 'error', text: passwordError });
        return;
      }
    }

    setBusy(true);
    try {
      if (mode === 'signup') {
        const { data, error } = await supabase.auth.signUp({
          email: normalizedEmail,
          password,
          options: {
            emailRedirectTo: redirectUrl(target),
            data: {
              full_name: fullName.trim(),
              phone_number: normalizedMobile,
              account_type: 'borrower',
            },
          },
        });
        if (error) {
          setFeedback({ type: 'error', text: friendlyAuthError(error, 'We could not create your account. Please try again.') });
        } else if (data.session) {
          window.location.assign(target);
        } else {
          setFeedback({ type: 'success', text: 'Account created. Check your email to confirm your account and continue.' });
        }
        return;
      }

      if (mode === 'signin') {
        consentPendingRef.current = true;
        const { error } = await supabase.auth.signInWithPassword({ email: normalizedEmail, password });
        if (error) {
          consentPendingRef.current = false;
          setFeedback({ type: 'error', text: friendlyAuthError(error, 'We could not sign you in. Check your details and try again.') });
        } else {
          try {
            await recordBorrowerPolicyAcceptance();
            window.location.assign(target);
          } catch {
            await supabase.auth.signOut();
            setFeedback({ type: 'error', text: 'We could not record your agreement. Please try again.' });
          } finally {
            consentPendingRef.current = false;
          }
        }
        return;
      }

      if (mode === 'forgot') {
        const { error } = await supabase.auth.resetPasswordForEmail(normalizedEmail, {
          redirectTo: redirectUrl('/login?mode=update-password'),
        });
        if (error) {
          setFeedback({ type: 'error', text: friendlyAuthError(error, 'We could not send the password reset email.') });
        } else {
          setFeedback({ type: 'success', text: 'If an account exists for that email, a password reset link has been sent.' });
        }
        return;
      }

      const { error } = await supabase.auth.updateUser({ password });
      if (error) {
        setFeedback({ type: 'error', text: friendlyAuthError(error, 'We could not update your password.') });
      } else {
        await supabase.auth.signOut();
        setMode('signin');
        setPassword('');
        setConfirmPassword('');
        setFeedback({ type: 'success', text: 'Your password has been updated. Sign in to continue.' });
      }
    } finally {
      setBusy(false);
    }
  }

  const isSignup = mode === 'signup';
  const isSignin = mode === 'signin';
  const isForgot = mode === 'forgot';
  const isUpdate = mode === 'update';
  const title = isSignup ? 'Create your account'
    : isForgot ? 'Reset your password'
      : isUpdate ? 'Choose a new password'
        : 'Welcome back';
  const description = isSignup ? 'Register to access your borrower account.'
    : isForgot ? 'Enter your email and we will send you a password reset link.'
      : isUpdate ? 'Choose a new password for your borrower account.'
        : 'Sign in to continue to your borrower account.';

  return (
    <main className="borrower-auth-page">
      <section className="borrower-auth-shell" aria-labelledby="borrower-auth-title">
        <aside className="borrower-auth-intro">
          <div className="borrower-auth-brand">
            <span className="borrower-auth-mark" aria-hidden="true">H</span>
            <div><strong>HUSTLER LOANS</strong><span>BORROWER PORTAL</span></div>
          </div>
          <div className="borrower-auth-message">
            <p className="borrower-auth-eyebrow">Your financial journey</p>
            <h2>Move forward with clarity.</h2>
            <p>Manage your application, loan details and repayments from one calm, clear workspace.</p>
          </div>
          <div className="borrower-auth-callout">
            <span aria-hidden="true">✓</span>
            <div><strong>Borrower workspace</strong><small>Built for your next step</small></div>
          </div>
        </aside>

        <section className="borrower-auth-panel">
          <div className="borrower-auth-mobile-brand">
            <span className="borrower-auth-mark" aria-hidden="true">H</span>
            <div><strong>HUSTLER LOANS</strong><span>BORROWER PORTAL</span></div>
          </div>
          <p className="borrower-auth-eyebrow">{isSignup ? 'Get started' : 'Borrower portal'}</p>
          <h1 id="borrower-auth-title">{title}</h1>
          <p className="borrower-auth-description">{description}</p>

          <form className="borrower-auth-form" onSubmit={submit} noValidate>
            {isSignup ? <>
              <p className="borrower-auth-section-label">Personal information</p>
              <label htmlFor="borrower-auth-name">Full name</label>
              <input
                id="borrower-auth-name"
                type="text"
                autoComplete="name"
                required
                value={fullName}
                onChange={(event) => setFullName(event.target.value)}
                placeholder="Enter your full legal name"
              />
              <label htmlFor="borrower-auth-email">Email address</label>
              <input
                id="borrower-auth-email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
              />
              <label htmlFor="borrower-auth-mobile">Mobile phone number</label>
              <input
                id="borrower-auth-mobile"
                type="tel"
                autoComplete="tel"
                required
                value={mobile}
                onChange={(event) => setMobile(event.target.value)}
                placeholder="+254 7XX XXX XXX"
              />
              <p className="borrower-auth-section-label password-label">Create your password</p>
            </> : <>
              <label htmlFor="borrower-auth-email">Email address</label>
              <input
                id="borrower-auth-email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
              />
            </>}

            {!isForgot && <>
              <label htmlFor="borrower-auth-password">Password</label>
              <input
                id="borrower-auth-password"
                type="password"
                autoComplete={isSignup ? 'new-password' : isUpdate ? 'new-password' : 'current-password'}
                required
                minLength={MIN_PASSWORD_LENGTH}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder={isSignup || isUpdate ? 'Enter a strong password' : 'Enter your password'}
              />
            </>}

            {(isSignup || isUpdate) && <>
              <label htmlFor="borrower-auth-confirm-password">Confirm password</label>
              <input
                id="borrower-auth-confirm-password"
                type="password"
                autoComplete="new-password"
                required
                minLength={MIN_PASSWORD_LENGTH}
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                placeholder="Re-enter your password"
              />
              <small className="borrower-auth-hint">Use at least {MIN_PASSWORD_LENGTH} characters.</small>
            </>}

            {isSignin && <div className="borrower-auth-policy">
              <label htmlFor="borrower-policy-consent">
                <input
                  ref={policyCheckboxRef}
                  id="borrower-policy-consent"
                  type="checkbox"
                  checked={policyAccepted}
                  aria-describedby={consentAttempted && !policyAccepted ? 'borrower-policy-consent-error' : undefined}
                  onChange={(event) => {
                    setPolicyAccepted(event.target.checked);
                    setConsentAttempted(false);
                    setFeedback(null);
                  }}
                />
                <span>I have read and agree to the <a href={TERMS_URL}>Terms and Conditions</a> and <a href={PRIVACY_URL}>Privacy Policy</a>.</span>
              </label>
              <small className="borrower-auth-policy-hint">Required before sign-in.</small>
              {consentAttempted && !policyAccepted && <p id="borrower-policy-consent-error" className="borrower-auth-policy-error" role="alert">Please tick the checkbox to agree before signing in.</p>}
            </div>}

            {mode === 'signin' && <button className="borrower-auth-link" type="button" onClick={() => switchMode('forgot')}>Forgot your password?</button>}
            <div
              className="borrower-auth-submit-wrap"
              onClick={() => {
                if (isSignin && !policyAccepted && !busy) requirePolicyAcceptance();
              }}
            >
              <button className="borrower-auth-submit" type="submit" disabled={busy || (isSignin && !policyAccepted)}>
                {busy ? 'Please wait…' : isSignup ? 'Create your account' : isForgot ? 'Send reset link' : isUpdate ? 'Update password' : 'Sign in'}
                <span aria-hidden="true">→</span>
              </button>
            </div>
            {feedback && <p className={`borrower-auth-feedback ${feedback.type}`} role={feedback.type === 'error' ? 'alert' : 'status'}>{feedback.text}</p>}
          </form>

          {!isUpdate && <p className="borrower-auth-switch">
            {isSignup ? 'Already have an account?' : isForgot ? 'Remembered your password?' : 'New to Hustler Loans?'}{' '}
            <button type="button" onClick={() => switchMode(isSignup || isForgot ? 'signin' : 'signup')}>
              {isSignup || isForgot ? 'Sign in' : 'Create an account'}
            </button>
          </p>}
          <small className="borrower-auth-foot">Your account details are used to keep your borrower workspace connected to you.</small>
        </section>
      </section>
    </main>
  );
}
