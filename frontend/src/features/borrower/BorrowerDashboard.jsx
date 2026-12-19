import { useEffect, useMemo, useRef, useState } from 'react';
import BorrowerAuthPage from '../../components/BorrowerAuthPage.jsx';
import { supabase } from '../../lib/supabase.js';
import { fetchWithBearer } from '../../lib/authenticatedFetch.js';
import { getBorrowerView } from '../../services/api/borrowerViews.js';
import { createLendingActionClient } from '../../services/api/lendingActions.js';
import './borrower.css';

const NAV = [
  { id: "overview", label: "Overview", icon: "⌂" },
  { id: "apply", label: "Apply for a Loan", icon: "+" },
  { id: "applications", label: "My Applications", icon: "▤" },
  { id: "offers", label: "Loan Offers", icon: "◇" },
  { id: "loans", label: "My Loans", icon: "▣" },
  { id: "tracking", label: "Track My Loan", icon: "◎" },
  { id: "repayments", label: "Repayments", icon: "↻" },
  { id: "payments", label: "Payments", icon: "⇄" },
  { id: "statements", label: "Statements", icon: "▥" },
  { id: "profile", label: "My Profile", icon: "♙" },
  { id: "support", label: "Help & Support", icon: "?" },
];

const money = (value) => value == null ? "—" : `KSh ${Number(value).toLocaleString("en-KE", { maximumFractionDigits: 2 })}`;
const date = (value) => value ? new Date(value).toLocaleString("en-KE", { dateStyle: "medium", timeStyle: "short" }) : "—";
const statusClass = (value = "") => {
  const s = String(value).toUpperCase();
  if (["ACTIVE", "PAID", "APPROVED", "ACCEPTED", "SUCCESS", "COMPLETED", "VERIFIED"].some(x => s.includes(x))) return "good";
  if (["REJECT", "FAILED", "OVERDUE", "CANCEL"].some(x => s.includes(x))) return "bad";
  return "pending";
};

function Card({ title, value, note }) {
  return <article className="metric"><span>{title}</span><strong>{value ?? "—"}</strong><small>{note}</small></article>;
}
function Empty({ children = "No records found." }) {
  return <div className="empty"><span>◇</span><b>{children}</b></div>;
}
function Badge({ children }) {
  return <span className={`badge ${statusClass(children)}`}>{String(children || "PENDING").replaceAll("_", " ")}</span>;
}
function Table({ columns, rows, renderRow }) {
  if (!rows?.length) return <Empty />;
  return <div className="table-wrap"><table><thead><tr>{columns.map(c => <th key={c}>{c}</th>)}</tr></thead><tbody>{rows.map(renderRow)}</tbody></table></div>;
}


function currentPage() {
  const id = window.location.pathname.split("/")[2] || "overview";
  return NAV.some(item => item.id === id) ? id : "overview";
}

export default function BorrowerDashboardPage() {
  const [active, setActiveState] = useState(currentPage);
  const [authState, setAuthState] = useState('loading');
  const [accountState, setAccountState] = useState('checking');
  const [accountMessage, setAccountMessage] = useState('');
  function setActive(id) {
    if (!NAV.some(item => item.id === id)) return;
    setActiveState(id);
    window.history.pushState({}, "", id === "overview" ? "/dashboard" : "/dashboard/" + id);
  }
  useEffect(() => {
    const onPopState = () => setActiveState(currentPage());
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    if (!supabase) {
      setAuthState('unconfigured');
      return undefined;
    }
    let mounted = true;
    async function resolveSession(session, sessionError = null) {
      if (!mounted) return;
      if (sessionError || !session) {
        setAccountState('checking');
        setAccountMessage('');
        setAuthState('signed-out');
        return;
      }
      try {
        const response = await fetchWithBearer('/api/v1/security/me', {}, {
          getToken: async () => session.access_token,
        });
        if (!mounted) return;
        if (response.ok) {
          const identity = await response.json();
          if (identity.account_type === 'staff') {
            window.location.replace('/admin');
            return;
          }
          if (identity.account_type === 'borrower') {
            setAccountState('allowed');
            setAccountMessage('');
            setAuthState('signed-in');
            return;
          }
        }
        if (response.status === 403) {
          setAccountState('unavailable');
          setAccountMessage('Your borrower account is not active yet. Continue your application to complete account setup.');
          setAuthState('signed-in');
          return;
        }
        throw new Error('The account service is temporarily unavailable. Please try again.');
      } catch (error) {
        if (!mounted) return;
        setAccountState('unavailable');
        setAccountMessage(error.message || 'The account service is temporarily unavailable. Please try again.');
        setAuthState('signed-in');
      }
    }
    supabase.auth.getSession().then(({ data, error }) => resolveSession(data?.session, error));
    const { data: { subscription } } = supabase.auth.onAuthStateChange((_event, session) => {
      resolveSession(session);
    });
    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, []);
  const [overview, setOverview] = useState(null);
  const [applications, setApplications] = useState([]);
  const [offers, setOffers] = useState([]);
  const [payments, setPayments] = useState([]);
  const [profile, setProfile] = useState(null);
  const [tickets, setTickets] = useState([]);
  const [selectedTracking, setSelectedTracking] = useState("");
  const [trackingEvents, setTrackingEvents] = useState([]);
  const [selectedLoan, setSelectedLoan] = useState("");
  const [schedule, setSchedule] = useState([]);
  const [statement, setStatement] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [mobileNav, setMobileNav] = useState(false);
  const [repayAmount, setRepayAmount] = useState("");
  const [repayPhone, setRepayPhone] = useState("");
  const [ticketSubject, setTicketSubject] = useState("");
  const [ticketMessage, setTicketMessage] = useState("");
  const postAction = useRef(createLendingActionClient());
  const [actionBusy, setActionBusy] = useState(false);
  const loans = overview?.loans || [];
  const latestApplication = overview?.latest_application || null;
  const selectedApplication = useMemo(() => applications.find(a => a.id === selectedTracking), [applications, selectedTracking]);

  async function refresh() {
    setLoading(true); setError(""); setNotice("");
    try {
      const results = await Promise.allSettled([
        getBorrowerView("/portal/overview"), getBorrowerView("/applications"),
        getBorrowerView("/offers"), getBorrowerView("/payments"),
        getBorrowerView("/accounts/me"), getBorrowerView("/support/tickets")
      ]);
      const value = (index, fallback) => results[index].status === "fulfilled" ? results[index].value : fallback;
      const list = (index) => { const data = value(index, []); return Array.isArray(data) ? data : data?.items || []; };
      const ov = value(0, null);
      setOverview(ov); setApplications(list(1)); setOffers(list(2)); setPayments(list(3));
      setProfile(value(4, null)); setTickets(list(5));
      const failed = results.find(result => result.status === "rejected");
      if (failed) setError(failed.reason?.message || "Borrower data is unavailable. Please try again.");
    } catch (e) { setError(e.message); }
    finally { setLoading(false); }
  }

  useEffect(() => {
    if (authState === 'signed-in' && accountState === 'allowed') refresh();
  }, [authState, accountState]);

  async function runAction(path, payload, message) {
    if (actionBusy) return false;
    setActionBusy(true); setError(''); setNotice('');
    try {
      await postAction.current(path, payload);
      await refresh();
      setNotice(message);
      return true;
    } catch (error) {
      setError(error.message);
      return false;
    } finally {
      setActionBusy(false);
    }
  }

  async function acceptOffer(offer) {
    if (!window.confirm('Accept the offer for ' + money(offer.principal)
      + ' with total repayment ' + money(offer.total_repayment) + '?')) return;
    await runAction('/offers/' + encodeURIComponent(offer.offer_id) + '/accept', {}, 'Offer acceptance recorded.');
  }

  async function submitTicket(event) {
    event.preventDefault();
    if (!ticketSubject.trim() || !ticketMessage.trim()) return;
    const saved = await runAction('/support/tickets', {
      subject: ticketSubject.trim(), message: ticketMessage.trim(),
    }, 'Support request recorded.');
    if (saved) { setTicketSubject(''); setTicketMessage(''); }
  }

  async function trackApplication(app) {
    setSelectedTracking(app.id); setTrackingEvents([]); setError("");
    try {
      const events = await getBorrowerView(`/applications/${encodeURIComponent(app.id)}/events`);
      setTrackingEvents(Array.isArray(events) ? events : events?.items || []);
    } catch (e) { setError(e.message); }
  }
  async function loadSchedule(id) {
    setSelectedLoan(id); setSchedule([]); setStatement(null); setError("");
    if (!id) return;
    try {
      const data = await getBorrowerView(`/loans/${encodeURIComponent(id)}/schedule`);
      setSchedule(Array.isArray(data) ? data : data?.items || []);
    } catch (e) { setError(e.message); }
  }
  async function loadStatement(id) {
    setError(""); setStatement(null);
    try { setStatement(await getBorrowerView(`/loans/${encodeURIComponent(id)}/statement`)); }
    catch (e) { setError(e.message); }
  }
  async function requestRepayment() {
    const amount = Number(repayAmount);
    if (!selectedLoan || !Number.isInteger(amount) || amount <= 0 || !repayPhone.trim()) {
      setError("Enter a whole-KSh amount and the M-Pesa number to charge.");
      return;
    }
    await runAction(`/loans/${encodeURIComponent(selectedLoan)}/payments/repayment`, {
      amount, phone_number: repayPhone.trim(),
    }, "M-Pesa prompt requested. The payment remains pending until Safaricom confirms it.");
  }
  async function signOut() {
    if (supabase) await supabase.auth.signOut();
  }
  const title = NAV.find(n => n.id === active)?.label || "Overview";

  if (authState === 'loading') return <main className="main"><div className="loading">Checking your secure sign-in…</div></main>;
  if (authState === 'unconfigured') return <main className="main"><div className="alert error">Secure sign-in is not configured.</div></main>;
  if (authState === 'signed-out') return <BorrowerAuthPage mode="signin" redirectTo={window.location.pathname} />;
  if (accountState === 'checking') return <main className="main"><div className="loading">Checking your borrower access…</div></main>;
  if (accountState === 'unavailable') return <main className="main"><div className="alert error">{accountMessage} <a href="/application">Continue to your application →</a></div></main>;

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? "open" : ""}`}>
        <div className="brand"><div className="brand-mark">H</div><div><b>Hustler Loans</b><small>BORROWER PORTAL</small></div></div>
        <div className="nav-caption">YOUR ACCOUNT</div>
        <nav>{NAV.map(item => <button key={item.id} className={active === item.id ? "nav-item active" : "nav-item"} onClick={() => { setActive(item.id); setMobileNav(false); setNotice(""); }}><span>{item.icon}</span>{item.label}</button>)}</nav>
        <div className="sidebar-bottom"><a className="signout" href="/">← Back to website</a><button className="signout" type="button" onClick={signOut}>Sign out</button></div>
      </aside>

      <main className="main">
        <header className="topbar">
          <button className="mobile-menu" onClick={() => setMobileNav(!mobileNav)}>☰</button>
          <div><span className="crumb">Borrower portal /</span> <b>{title}</b></div>
          <div className="top-actions"><button className="refresh" onClick={refresh}>↻ Refresh</button><div className="user-chip"><span className="avatar">{(profile?.full_name || profile?.name || "B").slice(0,1).toUpperCase()}</span><span>{profile?.full_name || profile?.name || "Borrower workspace"}</span></div></div>
        </header>

        <section className="content">
          {!loading && error && <div className="alert error"><span>{error}</span><button onClick={() => setError("")}>×</button></div>}
          {notice && <div className="alert success"><span>{notice}</span><button onClick={() => setNotice("")}>×</button></div>}
          {loading && <div className="loading">Loading your account…</div>}

          {active === "overview" && <>
            <div className="page-heading"><div><p className="eyebrow">YOUR FINANCIAL OVERVIEW</p><h1>Good to see you again.</h1><p className="muted">Your applications, loan balances and next repayment in one place.</p></div><button className="primary" onClick={() => setActive("apply")}>＋ Apply for a loan</button></div>
            <div className="metrics">
              <Card title="Active loans" value={overview ? loans.filter(l => l.status === "ACTIVE").length : "—"} note="Currently running facilities"/>
              <Card title="Total outstanding" value={overview ? money(loans.reduce((s,l) => s + Number(l.outstanding_principal || 0) + Number(l.outstanding_interest || 0), 0)) : "—"} note="Based on your loan records"/>
              <Card title="Applications" value={overview ? applications.length : "—"} note="Submitted applications"/>
              <Card title="Next repayment" value={overview?.next_repayment ? money(overview.next_repayment.remaining) : "—"} note={overview?.next_repayment ? `Due ${date(overview.next_repayment.due_date)}` : "No upcoming instalment returned"}/>
            </div>
            <div className="columns">
              <section className="panel"><div className="panel-head"><div><h2>Latest application</h2><p>Your most recent application status</p></div></div>
                {latestApplication ? <div className="feature"><div><small>APPLICATION REFERENCE</small><strong>{latestApplication.application_reference}</strong></div><Badge>{latestApplication.status}</Badge><p>Requested amount: <b>{money(latestApplication.requested_amount)}</b></p><button className="secondary" onClick={() => { setActive("tracking"); const a=applications.find(x => x.application_reference === latestApplication.application_reference); if(a) trackApplication(a); }}>Track application →</button></div> : <Empty>No loan application has been found on this account.</Empty>}
              </section>
              <section className="panel"><div className="panel-head"><div><h2>Next repayment</h2><p>Upcoming scheduled instalment</p></div></div>
                {overview?.next_repayment ? <div className="feature"><strong className="big-money">{money(overview.next_repayment.remaining)}</strong><p>Due {date(overview.next_repayment.due_date)}</p><button className="secondary" onClick={() => setActive("repayments")}>View repayments →</button></div> : <Empty>No upcoming repayment is available.</Empty>}
              </section>
            </div>
            <section className="panel"><div className="panel-head"><div><h2>My loans</h2><p>Your current and previous loan facilities</p></div><button className="text-button" onClick={() => setActive("loans")}>View all →</button></div>
              <Table columns={["Loan tracking ID", "Principal", "Outstanding", "Status"]} rows={loans} renderRow={l => <tr key={l.id}><td><b>{l.loan_reference}</b></td><td>{money(l.principal)}</td><td>{money(Number(l.outstanding_principal || 0) + Number(l.outstanding_interest || 0))}</td><td><Badge>{l.status}</Badge></td></tr>}/>
            </section>
          </>}

          {active === "apply" && <><div className="page-heading"><div><p className="eyebrow">BORROW RESPONSIBLY</p><h1>Apply for a loan</h1><p className="muted">Start an application through the application form.</p></div></div><section className="panel"><h2>Continue to the application form</h2><p className="muted">Review your loan and business details before submitting. Your application reference will appear after submission.</p><a className="primary inline" href="/application">Open loan application →</a></section></>}

          {active === "applications" && <><div className="page-heading"><div><p className="eyebrow">APPLICATION HISTORY</p><h1>My applications</h1><p className="muted">Track every application submitted using your account.</p></div></div><section className="panel"><Table columns={["Application reference", "Requested amount", "Term", "Submitted", "Status", ""]} rows={applications} renderRow={a => <tr key={a.id}><td><b>{a.application_reference}</b></td><td>{money(a.requested_amount)}</td><td>{a.requested_term_months} months</td><td>{date(a.submitted_at)}</td><td><Badge>{a.status}</Badge></td><td><button className="text-button" onClick={() => { setActive("tracking"); trackApplication(a); }}>Track →</button></td></tr>}/></section></>}

          {active === "offers" && <><div className="page-heading"><div><p className="eyebrow">YOUR LOAN OFFERS</p><h1>Loan offers</h1><p className="muted">Review all terms carefully before accepting an offer.</p></div></div><section className="panel"><Table columns={["Application", "Principal", "Interest", "Fee", "Total repayment", "Expires", "Status", ""]} rows={offers} renderRow={o => <tr key={o.offer_id}><td>{o.application_reference}</td><td>{money(o.principal)}</td><td>{money(o.interest_amount)}</td><td>{money(o.fee_amount)}</td><td><b>{money(o.total_repayment)}</b></td><td>{date(o.expires_at)}</td><td><Badge>{o.offer_status}</Badge></td><td>{o.offer_status === "PENDING" ? <button className="primary small" disabled={actionBusy} onClick={() => acceptOffer(o)}>Accept</button> : "—"}</td></tr>}/></section></>}

          {active === "loans" && <><div className="page-heading"><div><p className="eyebrow">LOAN PORTFOLIO</p><h1>My loans</h1><p className="muted">Your loan reference is also your public tracking ID.</p></div></div><div className="loan-grid">{loans.map(l => <article className="panel loan-card" key={l.id}><div className="panel-head"><div><small>LOAN ID / TRACKING NUMBER</small><h2>{l.loan_reference}</h2></div><Badge>{l.status}</Badge></div><strong className="big-money">{money(Number(l.outstanding_principal || 0) + Number(l.outstanding_interest || 0))}</strong><p className="muted">Outstanding balance</p><div className="loan-facts"><span>Principal<b>{money(l.principal)}</b></span><span>Maturity<b>{date(l.maturity_date)}</b></span></div><button className="secondary" onClick={() => { setActive("tracking"); setSelectedTracking(l.id); }}>◎ Track this loan</button></article>)}</div>{!loans.length && <section className="panel"><Empty>No loans have been issued to your account yet.</Empty></section>}</>}

          {active === "tracking" && <><div className="page-heading"><div><p className="eyebrow">APPLICATION & LOAN PROGRESS</p><h1>Track my loan</h1><p className="muted">Use the reference generated by the system to follow your application or loan.</p></div></div><section className="panel"><label className="field-label">Select an application or loan reference<select value={selectedTracking} onChange={async e => { const v=e.target.value; setSelectedTracking(v); setTrackingEvents([]); const a=applications.find(x=>x.id===v); if(a) await trackApplication(a); }}><option value="">Choose a reference</option><optgroup label="Applications">{applications.map(a=><option key={a.id} value={a.id}>{a.application_reference} — {a.status}</option>)}</optgroup><optgroup label="Loans">{loans.map(l=><option key={l.id} value={l.id}>{l.loan_reference} — {l.status}</option>)}</optgroup></select></label>
            {selectedApplication ? <><div className="tracking-id"><small>APPLICATION TRACKING REFERENCE</small><strong>{selectedApplication.application_reference}</strong><Badge>{selectedApplication.status}</Badge></div><div className="timeline">{trackingEvents.length ? trackingEvents.map((ev,i)=><div className="event" key={`${ev.event_time}-${i}`}><i/><div><b>{String(ev.new_status || ev.event_type).replaceAll("_"," ")}</b><p>{ev.description || "Application status updated."}</p><small>{date(ev.event_time)}</small></div></div>) : <Empty>Application events have not been returned yet.</Empty>}</div></> : selectedTracking && loans.some(l=>l.id===selectedTracking) ? (()=>{const l=loans.find(x=>x.id===selectedTracking);return <div className="tracking-id"><small>LOAN ID / TRACKING NUMBER</small><strong>{l.loan_reference}</strong><Badge>{l.status}</Badge><p>Principal {money(l.principal)} · Outstanding {money(Number(l.outstanding_principal||0)+Number(l.outstanding_interest||0))}</p><p className="muted">Loan lifecycle status is supplied by the loan record. Detailed disbursement and repayment events are shown only where the backend exposes them.</p></div>})() : <Empty>Select a reference to see its progress.</Empty>}
          </section></>}

          {active === "repayments" && <><div className="page-heading"><div><p className="eyebrow">PAYMENT SCHEDULES</p><h1>Repayments</h1><p className="muted">View scheduled instalments and request a payment through M-Pesa.</p></div></div><section className="panel"><label className="field-label">Choose loan<select value={selectedLoan} onChange={e => loadSchedule(e.target.value)}><option value="">Select loan</option>{loans.map(l=><option key={l.id} value={l.id}>{l.loan_reference}</option>)}</select></label>{selectedLoan && <><Table columns={["Due date", "Amount due", "Amount paid", "Remaining", "Status"]} rows={schedule} renderRow={(s,i)=><tr key={s.id || i}><td>{date(s.due_date)}</td><td>{money(s.amount_due)}</td><td>{money(s.amount_paid)}</td><td>{money(Number(s.amount_due||0)-Number(s.amount_paid||0))}</td><td><Badge>{s.status}</Badge></td></tr>}/><div className="repay-box"><input type="tel" value={repayPhone} onChange={e=>setRepayPhone(e.target.value)} placeholder="M-Pesa number (07XX XXX XXX)"/><input type="number" min="1" step="1" value={repayAmount} onChange={e=>setRepayAmount(e.target.value)} placeholder="Repayment amount (whole KSh)"/><button className="primary" disabled={actionBusy} onClick={requestRepayment}>{actionBusy ? "Requesting…" : "Request M-Pesa prompt"}</button></div><small className="muted">A payment is not complete until confirmed by the payment provider.</small></>}</section></>}

          {active === "payments" && <><div className="page-heading"><div><p className="eyebrow">TRANSACTION HISTORY</p><h1>Payments</h1><p className="muted">View payment requests and their recorded statuses.</p></div></div><section className="panel"><Table columns={["Type", "Amount", "Reference", "Requested", "Status"]} rows={payments} renderRow={p=><tr key={p.id}><td>{p.request_type}</td><td>{money(p.amount)}</td><td>{p.external_reference || "Awaiting reference"}</td><td>{date(p.created_at)}</td><td><Badge>{p.status}</Badge></td></tr>}/></section></>}

          {active === "statements" && <><div className="page-heading"><div><p className="eyebrow">ACCOUNT RECORDS</p><h1>Statements</h1><p className="muted">View statements made available by your loan account.</p></div></div><section className="panel"><label className="field-label">Select loan<select value={selectedLoan} onChange={e=>{setSelectedLoan(e.target.value);setStatement(null);}}><option value="">Select loan</option>{loans.map(l=><option key={l.id} value={l.id}>{l.loan_reference}</option>)}</select></label><button className="primary" disabled={!selectedLoan} onClick={()=>loadStatement(selectedLoan)}>Load statement</button>{statement && <pre className="json-output">{JSON.stringify(statement,null,2)}</pre>}</section></>}

          {active === "profile" && <><div className="page-heading"><div><p className="eyebrow">PERSONAL ACCOUNT</p><h1>My profile</h1><p className="muted">Your registered borrower account details.</p></div></div><section className="panel profile-grid">{Object.entries(profile || {}).filter(([k,v])=>!k.toLowerCase().includes("pin") && !k.toLowerCase().includes("hash") && v !== null && typeof v !== "object").map(([k,v])=><div key={k}><small>{k.replaceAll("_"," ").toUpperCase()}</small><b>{String(v)}</b></div>)}<p className="muted">Account updates are unavailable in this preview.</p></section></>}

          {active === "support" && <><div className="page-heading"><div><p className="eyebrow">WE ARE HERE TO HELP</p><h1>Help & support</h1><p className="muted">Submit a support request and review your existing tickets.</p></div></div><section className="panel"><form className="support-form" onSubmit={submitTicket}><label>Subject<input required value={ticketSubject} onChange={e=>setTicketSubject(e.target.value)} maxLength={160}/></label><label>How can we help?<textarea required rows={4} value={ticketMessage} onChange={e=>setTicketMessage(e.target.value)} maxLength={4000}/></label><button className="primary" type="submit" disabled={actionBusy}>{actionBusy ? 'Submitting…' : 'Submit support request'}</button></form></section><section className="panel"><h2>Your support tickets</h2><Table columns={["Ticket", "Subject", "Status", "Created"]} rows={tickets} renderRow={t=><tr key={t.id}><td>{t.ticket_reference || t.id}</td><td>{t.subject}</td><td><Badge>{t.status}</Badge></td><td>{date(t.created_at)}</td></tr>}/></section></>}
        </section>
        <footer className="footer">© {new Date().getFullYear()} Hustler Loans · Borrower portal</footer>
      </main>
      {mobileNav && <button className="scrim" aria-label="Close menu" onClick={()=>setMobileNav(false)}/>}

    </div>
  );
}
