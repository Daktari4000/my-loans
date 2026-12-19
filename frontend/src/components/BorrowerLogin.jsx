import { useEffect, useState } from 'react';
import { supabase } from '../lib/supabase.js';

function safeRedirect(redirectTo) {
  return typeof redirectTo === 'string'
    && redirectTo.startsWith('/')
    && !redirectTo.startsWith('//')
    && !redirectTo.includes('\\')
    ? redirectTo
    : '/dashboard';
}

export default function BorrowerLogin({ redirectTo = '/dashboard' } = {}) {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('');
  const [sending, setSending] = useState(false);
  const target = safeRedirect(redirectTo);
  const isApplicationEntry = target === '/application';

  useEffect(() => {
    if (!supabase) return undefined;
    let mounted = true;
    supabase.auth.getSession().then(({ data }) => {
      if (mounted && data.session) window.location.assign(target);
    });
    const { data: { subscription } } = supabase.auth.onAuthStateChange((event, session) => {
      if (mounted && event === 'SIGNED_IN' && session) window.location.assign(target);
    });
    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [target]);

  async function sendOtp(event) {
    event.preventDefault();
    setStatus('');
    if (!supabase) {
      setStatus('Authentication is not configured.');
      return;
    }
    setSending(true);
    const { error } = await supabase.auth.signInWithOtp({
      email: email.trim(),
      options: {
        // New borrower identities can only begin from the application journey.
        // Dashboard/account sign-in must never create an account as a side effect.
        shouldCreateUser: isApplicationEntry,
        emailRedirectTo: new URL(target, window.location.origin).toString(),
      },
    });
    setSending(false);
    setStatus(error
      ? (isApplicationEntry
        ? 'Unable to start the borrower application sign-in. Please try again.'
        : 'No borrower account is registered for this email. Start from Apply for a loan to begin.')
      : 'Check your email for the secure sign-in link.');
  }

  return (
    <main style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', padding: 24 }}>
      <form onSubmit={sendOtp} style={{ width: 'min(420px, 100%)', display: 'grid', gap: 12 }}>
        <h1>Borrower sign in</h1>
        <label htmlFor="borrower-email">Email</label>
        <input id="borrower-email" type="email" required value={email} onChange={(event) => setEmail(event.target.value)} />
        <button type="submit" disabled={sending}>{sending ? 'Sending…' : 'Send secure sign-in email'}</button>
        {status && <p role="status">{status}</p>}
      </form>
    </main>
  );
}
