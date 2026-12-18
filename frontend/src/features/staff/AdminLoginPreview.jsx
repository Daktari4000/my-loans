import './admin-login.css';

const emblem = '/assets/hustler-loans-h-emblem.png';

function BrandLockup() {
  return (
    <div className="admin-login-brand">
      <img src={emblem} alt="" width="48" height="48" />
      <div>
        <strong>Hustler Loans</strong>
        <span>Administration portal</span>
      </div>
    </div>
  );
}

export default function AdminLoginPreview() {
  return (
    <main className="admin-login-screen">
      <div className="admin-login-layout">
        <section className="admin-login-intro" aria-labelledby="admin-login-title">
          <BrandLockup />
          <div className="admin-login-message">
            <p className="admin-login-eyebrow">Staff workspace</p>
            <h1 id="admin-login-title">Clarity for every decision. Control for every operation.</h1>
            <p>Manage applications, loan operations, repayments and customer accounts from one workspace.</p>
          </div>
          <div className="admin-login-callout">
            <span className="admin-login-callout-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z" />
                <path d="m9 12 2 2 4-4" />
              </svg>
            </span>
            <div><strong>Administrator workspace</strong><span>For authorized staff</span></div>
          </div>
          <p className="admin-login-company">Nyota Financial Services Ltd.</p>
        </section>

        <section className="admin-login-panel" aria-labelledby="admin-login-heading">
          <div className="admin-login-mobile-brand"><BrandLockup /></div>
          <p className="admin-login-eyebrow">Welcome back</p>
          <h2 id="admin-login-heading">Sign in to your account</h2>
          <p className="admin-login-description">Enter your administrator credentials to continue.</p>

          <div className="admin-login-fields">
            <label htmlFor="preview-email">Work email address</label>
            <div className="admin-login-input">
              <span aria-hidden="true">✉</span>
              <input id="preview-email" placeholder="name@hustlerloans.co.ke" readOnly />
            </div>
            <label htmlFor="preview-password">Password</label>
            <div className="admin-login-input">
              <span aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
                  <rect x="5" y="10" width="14" height="11" rx="2" />
                  <path d="M8 10V7a4 4 0 0 1 8 0v3" />
                </svg>
              </span>
              <input id="preview-password" placeholder="Enter your password" readOnly />
            </div>
            <button className="admin-login-submit" type="button" disabled>Sign in <span aria-hidden="true">→</span></button>
          </div>

          <div className="admin-login-foot">
            <p role="note">Visual preview. Sign-in is currently unavailable.</p>
            <a href="/admin">View dashboard preview <span aria-hidden="true">→</span></a>
            <small>© {new Date().getFullYear()} Hustler Loans</small>
          </div>
        </section>
      </div>
    </main>
  );
}
