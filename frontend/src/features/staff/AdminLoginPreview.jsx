import { useEffect, useState } from 'react';
import './admin-login.css';
import { supabase } from '../../lib/supabase.js';
import { fetchWithBearer } from '../../lib/authenticatedFetch.js';

const emblem = '/assets/hustler-loans-h-emblem.png';

function BrandLockup() {
  return <div className="admin-login-brand"><img src={emblem} alt="" width="48" height="48" />
    <div><strong>Hustler Loans</strong><span>Administration portal</span></div>
  </div>;
}

export default function AdminLoginPreview() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!supabase) return undefined;
    let mounted = true;
    supabase.auth.getSession().then(async ({ data }) => {
      if (!mounted || !data.session) return;
      try {
        const response = await fetchWithBearer('/api/v1/security/staff/me');
        if (response.ok) window.location.assign('/admin');
        else {
          await supabase.auth.signOut();
          if (mounted) {
            setError(response.status === 403
              ? 'Your email is verified, but it is not provisioned for the staff workspace.'
              : 'We could not verify staff access. Try again or contact an administrator.');
          }
        }
      } catch {
        if (mounted) {
          await supabase.auth.signOut();
          setError('We could not verify staff access. Try again or contact an administrator.');
        }
      }
    });
    return () => { mounted = false; };
  }, []);

  async function submit(event) {
    event.preventDefault();
    setError(''); setMessage('');
    if (!supabase) { setError('Secure sign-in is not configured.'); return; }
    if (!email.trim()) { setError('Enter your work email address.'); return; }
    setBusy(true);
    const { error: signInError } = await supabase.auth.signInWithOtp({
      email: email.trim().toLowerCase(),
      options: {
        shouldCreateUser: false,
        emailRedirectTo: `${window.location.origin}/admin/login`,
      },
    });
    if (signInError) {
      const detail = `${signInError.message || ''}`.toLowerCase();
      if (signInError.status === 429 || detail.includes('rate limit') || detail.includes('only request this after')) {
        setError('Please wait a few seconds before requesting another sign-in link.');
      } else if (detail.includes('redirect')) {
        setError('This sign-in address is not allowed for the local application. Contact an administrator.');
      } else if (detail.includes('otp_disabled') || detail.includes('signups not allowed')) {
        setError('Use the provisioned administrator email. New staff accounts cannot be registered here.');
      } else {
        setError('We could not start the staff sign-in. Try again or contact an administrator.');
      }
    } else setMessage('A secure sign-in link has been sent. Only provisioned, active staff can enter this workspace.');
    setBusy(false);
  }

  return <main className="admin-login-screen"><div className="admin-login-layout">
    <section className="admin-login-intro" aria-labelledby="admin-login-title"><BrandLockup />
      <div className="admin-login-message"><p className="admin-login-eyebrow">Staff workspace</p>
        <h1 id="admin-login-title">Clarity for every decision. Control for every operation.</h1>
        <p>Manage applications, loan operations, repayments and customer accounts from one workspace.</p>
      </div>
      <div className="admin-login-callout"><span className="admin-login-callout-icon" aria-hidden="true">✓</span>
        <div><strong>Administrator workspace</strong><span>For authorized staff</span></div></div>
      <p className="admin-login-company">Nyota Financial Services Ltd.</p>
    </section>
    <section className="admin-login-panel" aria-labelledby="admin-login-heading">
      <div className="admin-login-mobile-brand"><BrandLockup /></div>
      <p className="admin-login-eyebrow">Welcome back</p><h2 id="admin-login-heading">Sign in to your account</h2>
      <p className="admin-login-description">Use your provisioned work email. We will send a passwordless sign-in link.</p>
      <form className="admin-login-fields" onSubmit={submit}>
        <label htmlFor="staff-email">Work email address</label>
        <div className="admin-login-input"><span aria-hidden="true">✉</span>
          <input id="staff-email" type="email" required autoComplete="email" value={email}
            onChange={(event) => setEmail(event.target.value)} placeholder="name@hustlerloans.co.ke" /></div>
        <button className="admin-login-submit" type="submit" disabled={busy}>{busy ? 'Sending…' : 'Send secure sign-in link'} <span aria-hidden="true">→</span></button>
      </form>
      {error && <p className="admin-login-feedback error" role="alert">{error}</p>}
      {message && <p className="admin-login-feedback success" role="status">{message}</p>}
      <div className="admin-login-foot"><p role="note">Access is enforced by Supabase Auth and the server-side staff mapping.</p>
        <small>© {new Date().getFullYear()} Hustler Loans</small></div>
    </section>
  </div></main>;
}
