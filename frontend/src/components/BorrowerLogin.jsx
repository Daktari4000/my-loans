import { useState } from 'react';
import { supabase } from '../lib/supabase.js';

export default function BorrowerLogin() {
  const [email, setEmail] = useState('');
  const [status, setStatus] = useState('');
  const [sending, setSending] = useState(false);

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
      options: { shouldCreateUser: true },
    });
    setSending(false);
    setStatus(error ? 'Unable to send sign-in email. Please try again.' : 'Check your email for the secure sign-in link.');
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
