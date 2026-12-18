 "use client";

import React, { useMemo, useState } from "react";

/**
 * Hustler Loans Admin Portal
 * Next.js App Router page: place this file at app/admin/page.jsx
 *
 * This is a frontend-only starting point. KPI values are intentionally
 * placeholders; connect the page to authenticated API endpoints before use.
 */

const NAV_GROUPS = [
  {
    label: "Overview",
    items: [{ id: "dashboard", label: "Dashboard", icon: "▦" }],
  },
  {
    label: "Loan Operations",
    items: [
      { id: "borrowers", label: "Borrowers", icon: "♙" },
      { id: "applications", label: "Applications", icon: "▤" },
      { id: "approvals", label: "Loan Approvals", icon: "✓" },
      { id: "offers", label: "Loan Offers", icon: "◇" },
      { id: "loans", label: "Active Loans", icon: "▣" },
      { id: "repayments", label: "Repayment Management", icon: "↻" },
    ],
  },
  {
    label: "Financial Management",
    items: [
      { id: "payments", label: "Payments & Transactions", icon: "⇄" },
      { id: "mpesa", label: "M-Pesa Management", icon: "▧" },
      { id: "ledger", label: "Financial Ledger", icon: "▥" },
      { id: "pricing", label: "Pricing & Loan Products", icon: "◈" },
    ],
  },
  {
    label: "Risk & Compliance",
    items: [
      { id: "risk", label: "Risk & Fraud Monitoring", icon: "⚑" },
      { id: "kyc", label: "KYC & Verification", icon: "♧" },
    ],
  },
  {
    label: "Business Intelligence",
    items: [{ id: "reports", label: "Reports & Analytics", icon: "▥" }],
  },
  {
    label: "Administration",
    items: [
      { id: "support", label: "Customer Support", icon: "☏" },
      { id: "notifications", label: "Notifications", icon: "♢" },
      { id: "staff", label: "Staff & Permissions", icon: "♟" },
      { id: "settings", label: "System Settings", icon: "⚙" },
      { id: "audit", label: "Audit Logs", icon: "≡" },
    ],
  },
];

const PAGE_TITLES = Object.fromEntries(
  NAV_GROUPS.flatMap((group) => group.items.map((item) => [item.id, item.label]))
);

const KPI_CARDS = [
  { label: "Total borrowers", value: "—", note: "Registered customer accounts", icon: "♙" },
  { label: "Pending applications", value: "—", note: "Awaiting review", icon: "▤" },
  { label: "Active loans", value: "—", note: "Currently outstanding", icon: "▣" },
  { label: "Outstanding portfolio", value: "KSh —", note: "Principal outstanding", icon: "◈" },
];

const QUEUES = [
  "Applications requiring review",
  "Loan offers awaiting acceptance",
  "Disbursements awaiting confirmation",
  "Failed M-Pesa transactions",
  "Overdue repayments",
  "Unresolved support tickets",
];

function Brand() {
  return (
    <div className="brand">
      <div className="brand-mark">H</div>
      <div className="brand-copy">
        <strong>Hustler Loans</strong>
        <span>KENYA · ADMIN PORTAL</span>
      </div>
    </div>
  );
}

function Sidebar({ active, onNavigate, openGroups, onToggleGroup, mobileOpen, onClose }) {
  return (
    <>
      {mobileOpen && <button className="mobile-scrim" aria-label="Close navigation" onClick={onClose} />}
      <aside className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}>
        <div className="sidebar-brand-row">
          <Brand />
          <button className="icon-button sidebar-close" onClick={onClose} aria-label="Close menu">×</button>
        </div>
        <div className="workspace-label">WORKSPACE</div>
        <nav className="side-nav" aria-label="Admin navigation">
          {NAV_GROUPS.map((group, index) => {
            const expanded = openGroups[group.label] ?? true;
            return (
              <section className="nav-group" key={group.label}>
                <button
                  className="nav-group-heading"
                  onClick={() => onToggleGroup(group.label)}
                  aria-expanded={expanded}
                >
                  <span>{group.label}</span>
                  <span className={`chevron ${expanded ? "chevron-open" : ""}`}>⌄</span>
                </button>
                {expanded && (
                  <div className="nav-items">
                    {group.items.map((item) => (
                      <button
                        key={item.id}
                        className={`nav-item ${active === item.id ? "active" : ""}`}
                        onClick={() => {
                          onNavigate(item.id);
                          onClose();
                        }}
                      >
                        <span className="nav-icon" aria-hidden="true">{item.icon}</span>
                        <span>{item.label}</span>
                        {active === item.id && <span className="active-dot" />}
                      </button>
                    ))}
                  </div>
                )}
                {index !== NAV_GROUPS.length - 1 && <div className="nav-divider" />}
              </section>
            );
          })}
        </nav>
        <div className="sidebar-bottom">
          <div className="security-note"><span className="security-dot" /> Secure administration</div>
          <button className="signout-button" onClick={() => alert("Connect this button to your authentication sign-out flow.")}>
            <span>↪</span> Sign out
          </button>
        </div>
      </aside>
    </>
  );
}

function Header({ title, onMenu, search, setSearch }) {
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  return (
    <header className="topbar">
      <div className="topbar-left">
        <button className="icon-button menu-button" onClick={onMenu} aria-label="Open navigation">☰</button>
        <div className="breadcrumb"><span>Admin</span><b>/</b><strong>{title}</strong></div>
      </div>
      <div className="topbar-actions">
        <label className="global-search">
          <span>⌕</span>
          <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search this workspace…" />
          <kbd>⌘ K</kbd>
        </label>
        <div className="popover-wrap">
          <button className="icon-button notification-button" onClick={() => setNotificationsOpen(!notificationsOpen)} aria-label="Notifications">
            ♧<i />
          </button>
          {notificationsOpen && (
            <div className="popover">
              <strong>Notifications</strong>
              <p>No new notifications are connected yet.</p>
              <small>Live alerts will appear here when the API is integrated.</small>
            </div>
          )}
        </div>
        <div className="popover-wrap">
          <button className="profile-button" onClick={() => setProfileOpen(!profileOpen)}>
            <span className="avatar">A</span>
            <span className="profile-copy"><strong>Administrator</strong><small>Super Admin</small></span>
            <span className="chevron">⌄</span>
          </button>
          {profileOpen && (
            <div className="popover profile-popover">
              <strong>Administrator account</strong>
              <p>Profile and account settings will be connected to your auth provider.</p>
              <button onClick={() => setProfileOpen(false)}>Close</button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

function StatCard({ item }) {
  return (
    <article className="stat-card">
      <div className="stat-top">
        <span className="stat-label">{item.label}</span>
        <span className="stat-icon">{item.icon}</span>
      </div>
      <div className="stat-value">{item.value}</div>
      <div className="stat-note">{item.note}</div>
    </article>
  );
}

function Dashboard() {
  return (
    <>
      <div className="welcome-row">
        <div>
          <div className="eyebrow">BUSINESS OVERVIEW</div>
          <h1>Dashboard</h1>
          <p className="page-description">A live operational view of your lending business.</p>
        </div>
        <div className="date-chip"><span>◷</span> Reporting period <strong>Today</strong></div>
      </div>

      <div className="stat-grid">
        {KPI_CARDS.map((item) => <StatCard key={item.label} item={item} />)}
      </div>

      <div className="section-heading">
        <div><h2>Financial performance</h2><p>Key money movement across your portfolio</p></div>
        <span className="live-tag"><i /> LIVE DATA PLACEHOLDERS</span>
      </div>
      <div className="finance-grid">
        {[
          ["Total disbursed", "KSh —", "Cumulative loan disbursements"],
          ["Repayments collected", "KSh —", "Successful repayments received"],
          ["Overdue repayments", "KSh —", "Past-due scheduled amounts"],
        ].map(([label, value, note]) => (
          <article className="finance-card" key={label}>
            <span>{label}</span><strong>{value}</strong><small>{note}</small>
          </article>
        ))}
      </div>

      <div className="dashboard-lower">
        <section className="panel queue-panel">
          <div className="panel-heading"><div><h2>Operational queues</h2><p>Items that may require staff attention</p></div><span className="panel-count">06</span></div>
          <div className="queue-list">
            {QUEUES.map((queue, index) => (
              <div className="queue-row" key={queue}>
                <span className={`queue-marker marker-${index}`} />
                <span>{queue}</span>
                <strong>—</strong>
                <span className="queue-arrow">›</span>
              </div>
            ))}
          </div>
        </section>
        <section className="panel activity-panel">
          <div className="panel-heading"><div><h2>Recent activity</h2><p>Latest recorded administrative events</p></div></div>
          <div className="empty-state">
            <div className="empty-icon">◷</div>
            <strong>No activity to display</strong>
            <p>Activity will appear here when audit and transaction events are connected.</p>
          </div>
        </section>
      </div>
      <div className="disclaimer"><span>ⓘ</span> Dashboard figures are intentionally blank until connected to verified backend data. Do not use placeholder values for lending or accounting decisions.</div>
    </>
  );
}

function GenericWorkspace({ pageId, search }) {
  const title = PAGE_TITLES[pageId] || "Dashboard";
  const descriptions = {
    borrowers: "Review customer records, account status, verification and loan history.",
    applications: "Monitor submitted applications and manage the application queue.",
    approvals: "Assess applications and record authorised lending decisions.",
    offers: "Prepare loan offers and track acceptance, decline and expiry.",
    loans: "Review disbursed facilities, balances and loan status.",
    repayments: "Monitor instalments, repayment schedules and arrears.",
    payments: "Review incoming and outgoing payments, refunds and reversals.",
    mpesa: "Monitor STK Push, B2C, callback processing and reconciliation.",
    ledger: "Review journals, double-entry postings and account balances.",
    pricing: "Configure loan products, fees, interest and repayment terms.",
    risk: "Investigate risk signals, suspicious applications and transaction alerts.",
    kyc: "Review identity information and verification decisions.",
    reports: "Explore portfolio, disbursement, revenue and arrears reporting.",
    support: "Manage customer enquiries, complaints, disputes and support cases.",
    notifications: "Manage operational SMS, email and in-app notification activity.",
    staff: "Manage administrator accounts, roles and permission assignments.",
    settings: "Configure platform preferences and connected services.",
    audit: "Inspect administrative actions and security-relevant events.",
  };
  const actions = {
    borrowers: ["Export list", "Add borrower"],
    applications: ["Export queue", "Review selected"],
    approvals: ["Approval policy", "Open review queue"],
    offers: ["Create offer", "View expiring"],
    loans: ["Export loans", "View arrears"],
    repayments: ["Export schedule", "Overdue accounts"],
    payments: ["Reconcile", "Export transactions"],
    mpesa: ["Callback health", "Reconciliation"],
    ledger: ["Export ledger", "View journals"],
    pricing: ["New loan product", "Pricing history"],
    risk: ["Open alerts", "Risk rules"],
    kyc: ["Verification queue", "Review documents"],
    reports: ["Generate report", "Date range"],
    support: ["New ticket", "Open tickets"],
    notifications: ["Create notification", "Delivery log"],
    staff: ["Invite staff", "Manage roles"],
    settings: ["Save settings", "Integration status"],
    audit: ["Export audit log", "Filter events"],
  };
  const cols = {
    borrowers: ["Borrower", "Phone", "Verification", "Account status", "Joined"],
    applications: ["Application ID", "Applicant", "Amount requested", "Submitted", "Status"],
    approvals: ["Application", "Applicant", "Risk review", "Assigned officer", "Decision"],
    offers: ["Offer ID", "Borrower", "Offer amount", "Expires", "Status"],
    loans: ["Loan ID", "Borrower", "Principal", "Outstanding", "Status"],
    repayments: ["Due date", "Loan ID", "Borrower", "Amount due", "Status"],
    payments: ["Transaction ID", "Type", "Reference", "Amount", "Status"],
    mpesa: ["M-Pesa reference", "Phone", "Transaction type", "Amount", "Callback status"],
    ledger: ["Journal ID", "Account", "Debit", "Credit", "Posted at"],
    pricing: ["Product", "Min / max amount", "Term", "Pricing", "Status"],
    risk: ["Alert ID", "Entity", "Signal", "Severity", "Status"],
    kyc: ["Applicant", "Document type", "Submitted", "Reviewer", "Status"],
    reports: ["Report", "Period", "Generated by", "Last generated", "Status"],
    support: ["Ticket", "Customer", "Subject", "Priority", "Status"],
    notifications: ["Message", "Channel", "Audience", "Delivery", "Created"],
    staff: ["Staff member", "Email", "Role", "Last active", "Status"],
    settings: ["Setting", "Current value", "Category", "Updated", "Status"],
    audit: ["Timestamp", "Actor", "Action", "Resource", "Result"],
  }[pageId] || ["Name", "Details", "Status"];
  const filteredTitle = search ? `Search: ${search}` : "No records loaded";
  return (
    <>
      <div className="welcome-row">
        <div><div className="eyebrow">ADMIN WORKSPACE</div><h1>{title}</h1><p className="page-description">{descriptions[pageId]}</p></div>
        <button className="button-secondary" onClick={() => alert("Connect this action to the relevant API workflow.")}>⋯ <span>Actions</span></button>
      </div>
      <div className="workspace-summary">
        <div><span className="summary-label">TOTAL RECORDS</span><strong>—</strong><small>Awaiting backend connection</small></div>
        <div><span className="summary-label">PENDING</span><strong>—</strong><small>Live status counts unavailable</small></div>
        <div><span className="summary-label">NEEDS ATTENTION</span><strong>—</strong><small>Live alerts unavailable</small></div>
      </div>
      <section className="panel table-panel">
        <div className="table-toolbar">
          <div><h2>{title} directory</h2><p>{search ? filteredTitle : "Records will appear when the data service is connected."}</p></div>
          <div className="table-actions">
            <button className="button-secondary" onClick={() => alert("Connect filters to this page's data query.")}>☷ Filters</button>
            {(actions[pageId] || ["Export", "Create"]).map((action) => <button className="button-primary" key={action} onClick={() => alert(`Connect “${action}” to an authorised backend action.`)}>{action}</button>)}
          </div>
        </div>
        <div className="table-scroll">
          <table><thead><tr>{cols.map((col) => <th key={col}>{col}</th>)}</tr></thead>
            <tbody><tr><td colSpan={cols.length}><div className="table-empty"><span>▤</span><strong>No records available</strong><p>This workspace is ready for its API integration. No sample customer or financial records have been invented.</p></div></td></tr></tbody>
          </table>
        </div>
      </section>
      <div className="disclaimer"><span>ⓘ</span> Actions are visual placeholders. Connect authentication, permission checks, validation and server-side audit logging before enabling real operations.</div>
    </>
  );
}

export default function AdminPage() {
  const [active, setActive] = useState("dashboard");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [openGroups, setOpenGroups] = useState(
    Object.fromEntries(NAV_GROUPS.map((group) => [group.label, true]))
  );
  const title = useMemo(() => PAGE_TITLES[active] || "Dashboard", [active]);

  function toggleGroup(label) {
    setOpenGroups((current) => ({ ...current, [label]: !current[label] }));
  }

  return (
    <div className="admin-shell">
      <style>{styles}</style>
      <Sidebar
        active={active}
        onNavigate={setActive}
        openGroups={openGroups}
        onToggleGroup={toggleGroup}
        mobileOpen={mobileOpen}
        onClose={() => setMobileOpen(false)}
      />
      <main className="main-area">
        <Header title={title} onMenu={() => setMobileOpen(true)} search={search} setSearch={setSearch} />
        <div className="content-area">
          {active === "dashboard" ? <Dashboard /> : <GenericWorkspace pageId={active} search={search} />}
        </div>
        <footer className="admin-footer">
          <span>© {new Date().getFullYear()} Hustler Loans · Nyota Financial Services Ltd.</span>
          <span><i /> Admin portal</span>
        </footer>
      </main>
    </div>
  );
}

const styles = `
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Playfair+Display:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');
:root{--ink:#080b10;--deep:#0d1117;--surface:#131922;--panel:#1a2332;--lift:#1f2b3e;--border:rgba(255,255,255,.07);--border-md:rgba(255,255,255,.11);--gold-700:#a87d20;--gold:#c9a84c;--gold-400:#ddb95e;--gold-200:#eecf80;--gold-glow:rgba(201,168,76,.17);--em:#1a8c5a;--em-200:#5dd39a;--red:#e05555;--text:#f0ebe0;--muted:rgba(240,235,224,.62);--faint:rgba(240,235,224,.38);--display:'Playfair Display',Georgia,serif;--body:'Outfit',sans-serif;--mono:'JetBrains Mono',monospace}
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;background:var(--ink)}
body{font-family:var(--body);color:var(--text);font-size:14px}
button,input{font:inherit}
button{cursor:pointer}
.admin-shell{min-height:100vh;background:var(--ink);color:var(--text)}
.sidebar{position:fixed;z-index:30;inset:0 auto 0 0;width:276px;background:var(--deep);border-right:1px solid var(--border);display:flex;flex-direction:column;padding:25px 17px 16px;overflow-y:auto}
.sidebar-brand-row{display:flex;align-items:center;justify-content:space-between;padding:0 8px 29px}
.brand{display:flex;align-items:center;gap:12px;min-width:0}
.brand-mark{width:40px;height:40px;flex:none;border-radius:10px;background:linear-gradient(135deg,var(--gold-700),var(--gold),var(--gold-200));display:grid;place-items:center;color:var(--ink);font:700 21px var(--display);box-shadow:0 4px 16px rgba(201,168,76,.25)}
.brand-copy{display:flex;flex-direction:column;gap:3px}
.brand-copy strong{font:600 17px var(--display);letter-spacing:-.2px;color:var(--text)}
.brand-copy span{font-size:9px;font-weight:700;letter-spacing:1.8px;color:var(--gold)}
.workspace-label{font-size:9px;font-weight:700;letter-spacing:1.7px;color:var(--faint);padding:0 10px 13px}
.side-nav{flex:1}
.nav-group{margin-bottom:5px}
.nav-group-heading{width:100%;border:0;background:none;color:rgba(240,235,224,.55);display:flex;justify-content:space-between;align-items:center;padding:10px 10px 7px;font-size:10px;font-weight:700;letter-spacing:1.05px;text-transform:uppercase;text-align:left}
.nav-group-heading:hover{color:var(--gold-200)}
.chevron{font-size:16px;color:var(--faint);display:inline-block;transition:transform .2s}
.chevron-open{transform:rotate(0deg)}
.nav-items{display:grid;gap:3px}
.nav-item{position:relative;display:flex;align-items:center;gap:11px;width:100%;min-height:38px;border:1px solid transparent;border-radius:7px;padding:8px 10px;background:transparent;color:var(--muted);text-align:left;font-size:12.5px;font-weight:500;transition:background .18s,color .18s,border-color .18s}
.nav-item:hover{background:rgba(255,255,255,.035);color:var(--text)}
.nav-item.active{background:linear-gradient(90deg,rgba(201,168,76,.15),rgba(201,168,76,.045));border-color:rgba(201,168,76,.12);color:var(--gold-200)}
.nav-icon{width:17px;text-align:center;font-size:15px;color:var(--gold);font-family:var(--mono)}
.active-dot{margin-left:auto;width:5px;height:5px;border-radius:50%;background:var(--gold);box-shadow:0 0 9px var(--gold)}
.nav-divider{height:1px;background:var(--border);margin:10px 8px 7px}
.sidebar-bottom{padding:15px 8px 0;border-top:1px solid var(--border)}
.security-note{display:flex;align-items:center;gap:8px;color:var(--faint);font-size:10px;margin-bottom:15px}
.security-dot,.admin-footer i,.live-tag i{width:6px;height:6px;border-radius:50%;background:var(--em-200);display:inline-block;box-shadow:0 0 8px rgba(93,211,154,.45)}
.signout-button{border:0;background:none;color:#d47b76;padding:8px 0;font-size:12px;display:flex;gap:10px;align-items:center}
.main-area{margin-left:276px;min-height:100vh;display:flex;flex-direction:column}
.topbar{height:72px;position:sticky;top:0;z-index:20;background:rgba(8,11,16,.88);backdrop-filter:blur(22px);border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:space-between;padding:0 35px;gap:20px}
.topbar-left,.topbar-actions{display:flex;align-items:center;gap:17px}
.breadcrumb{display:flex;gap:10px;align-items:center;color:var(--faint);font-size:12px}
.breadcrumb b{color:#596170;font-weight:400}
.breadcrumb strong{font-weight:600;color:var(--text)}
.topbar-actions{gap:15px}
.global-search{width:min(280px,26vw);height:36px;border:1px solid var(--border-md);border-radius:7px;display:flex;align-items:center;gap:9px;padding:0 10px;color:var(--faint);background:rgba(255,255,255,.025)}
.global-search>span{font-size:20px}
.global-search input{min-width:0;flex:1;background:none;border:0;outline:0;color:var(--text);font-size:11px}
.global-search input::placeholder{color:var(--faint)}
kbd{font:9px var(--mono);border:1px solid var(--border-md);border-radius:4px;padding:3px 4px;color:var(--faint)}
.icon-button{border:0;background:transparent;color:var(--muted);font-size:18px;width:34px;height:34px;border-radius:7px;display:grid;place-items:center}
.icon-button:hover{background:rgba(255,255,255,.06);color:var(--gold-200)}
.menu-button,.sidebar-close{display:none}
.notification-button{position:relative}
.notification-button i{position:absolute;right:6px;top:6px;width:5px;height:5px;background:var(--gold);border-radius:50%}
.profile-button{display:flex;align-items:center;gap:9px;background:none;border:0;color:var(--text);text-align:left}
.avatar{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(135deg,#4b3920,#c9a84c);color:#120f09;font-weight:700}
.profile-copy{display:flex;flex-direction:column;gap:2px}
.profile-copy strong{font-size:11px;font-weight:600}
.profile-copy small{font-size:10px;color:var(--faint)}
.popover-wrap{position:relative}
.popover{position:absolute;right:0;top:44px;width:260px;padding:16px;background:var(--panel);border:1px solid var(--border-md);border-radius:10px;box-shadow:0 16px 45px rgba(0,0,0,.35);z-index:50}
.popover strong{font-size:12px}
.popover p,.popover small{display:block;color:var(--muted);font-size:11px;line-height:1.6}
.popover button{border:1px solid var(--border-md);border-radius:5px;background:transparent;color:var(--gold-200);padding:6px 10px;font-size:11px}
.content-area{width:100%;max-width:1600px;margin:0 auto;padding:34px 36px 28px;flex:1}
.welcome-row{display:flex;align-items:flex-end;justify-content:space-between;gap:20px;margin-bottom:26px}
.eyebrow{font-size:9px;font-weight:700;letter-spacing:1.8px;color:var(--gold);margin-bottom:8px}
h1{font:600 29px var(--display);letter-spacing:-.5px;margin:0;color:var(--text)}
.page-description{font-size:12px;color:var(--muted);margin:7px 0 0}
.date-chip{border:1px solid var(--border-md);border-radius:7px;padding:9px 12px;color:var(--faint);font-size:10px;display:flex;align-items:center;gap:8px}
.date-chip span{color:var(--gold);font-size:15px}
.date-chip strong{color:var(--text);font-weight:600}
.stat-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:30px}
.stat-card,.finance-card,.panel,.workspace-summary>div{background:linear-gradient(145deg,var(--surface),#111720);border:1px solid var(--border);border-radius:11px}
.stat-card{padding:17px 18px 16px;min-height:130px;transition:border-color .2s,transform .2s}
.stat-card:hover{border-color:rgba(201,168,76,.28);transform:translateY(-2px)}
.stat-top{display:flex;justify-content:space-between;align-items:center}
.stat-label{font-size:11px;color:var(--muted);font-weight:500}
.stat-icon{width:29px;height:29px;display:grid;place-items:center;border-radius:7px;background:var(--gold-dim,rgba(201,168,76,.09));color:var(--gold-200);font-size:16px}
.stat-value{font:600 27px var(--mono);letter-spacing:-1px;color:var(--text);margin:12px 0 6px}
.stat-note{font-size:10px;color:var(--faint)}
.section-heading{display:flex;align-items:center;justify-content:space-between;margin-bottom:13px}
h2{font-size:13px;font-weight:600;margin:0;color:var(--text)}
.section-heading p,.panel-heading p{font-size:10px;color:var(--faint);margin:5px 0 0}
.live-tag{font-size:8px;letter-spacing:1px;color:var(--faint);display:flex;align-items:center;gap:7px}
.live-tag i{width:5px;height:5px}
.finance-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-bottom:28px}
.finance-card{padding:16px 18px;display:flex;flex-direction:column;gap:8px}
.finance-card>span{font-size:10px;color:var(--muted)}
.finance-card strong{font:500 21px var(--mono);color:var(--gold-200)}
.finance-card small{font-size:9px;color:var(--faint)}
.dashboard-lower{display:grid;grid-template-columns:1.2fr .8fr;gap:14px}
.panel{padding:18px}
.panel-heading{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:15px}
.panel-count{font:11px var(--mono);color:var(--gold);background:rgba(201,168,76,.09);padding:5px 8px;border-radius:5px}
.queue-list{display:grid}
.queue-row{min-height:43px;display:flex;align-items:center;gap:10px;border-top:1px solid var(--border);font-size:10px;color:var(--muted)}
.queue-marker{width:6px;height:6px;border-radius:50%;background:var(--gold);flex:none}
.marker-2,.marker-3{background:var(--red)}
.marker-4{background:#e39b55}
.queue-row strong{margin-left:auto;color:var(--text);font:11px var(--mono)}
.queue-arrow{font-size:17px;color:var(--faint)}
.empty-state{min-height:220px;display:flex;align-items:center;justify-content:center;flex-direction:column;text-align:center;padding:15px}
.empty-icon{width:42px;height:42px;border-radius:50%;display:grid;place-items:center;background:rgba(201,168,76,.08);color:var(--gold);font-size:20px;margin-bottom:12px}
.empty-state strong{font-size:11px}
.empty-state p{max-width:220px;font-size:10px;line-height:1.6;color:var(--faint)}
.disclaimer{display:flex;align-items:flex-start;gap:9px;padding:12px 14px;margin-top:18px;border:1px solid rgba(201,168,76,.15);background:rgba(201,168,76,.045);border-radius:7px;color:var(--muted);font-size:10px;line-height:1.6}
.disclaimer span{color:var(--gold);font-size:13px}
.admin-footer{min-height:49px;border-top:1px solid var(--border);padding:0 36px;display:flex;justify-content:space-between;align-items:center;color:var(--faint);font-size:9px}
.admin-footer span:last-child{display:flex;align-items:center;gap:7px}
.admin-footer i{width:5px;height:5px}
.workspace-summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:13px;margin-bottom:20px}
.workspace-summary>div{padding:17px}
.summary-label{display:block;font-size:9px;letter-spacing:1px;color:var(--faint);font-weight:700}
.workspace-summary strong{display:block;font:600 24px var(--mono);margin:10px 0 5px}
.workspace-summary small{font-size:10px;color:var(--faint)}
.table-panel{padding:0;overflow:hidden}
.table-toolbar{display:flex;align-items:center;justify-content:space-between;gap:15px;padding:18px;border-bottom:1px solid var(--border)}
.table-toolbar p{font-size:10px;color:var(--faint);margin:5px 0 0}
.table-actions{display:flex;gap:8px;flex-wrap:wrap}
.button-primary,.button-secondary{border-radius:6px;padding:8px 11px;font-size:10px;font-weight:600}
.button-primary{background:linear-gradient(135deg,var(--gold),var(--gold-200));border:1px solid var(--gold);color:var(--ink)}
.button-primary:hover{filter:brightness(1.08)}
.button-secondary{background:rgba(255,255,255,.025);border:1px solid var(--border-md);color:var(--muted)}
.button-secondary:hover{border-color:rgba(201,168,76,.35);color:var(--gold-200)}
.table-scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;min-width:650px}
th{text-align:left;padding:12px 15px;background:rgba(255,255,255,.018);font-size:9px;text-transform:uppercase;letter-spacing:.8px;color:var(--faint);font-weight:600;white-space:nowrap}
td{padding:0}
.table-empty{min-height:250px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:25px}
.table-empty>span{font-size:23px;color:var(--gold);margin-bottom:9px}
.table-empty strong{font-size:12px}
.table-empty p{font-size:10px;color:var(--faint);max-width:360px;line-height:1.6}
.mobile-scrim{display:none}
@media(max-width:1150px){.sidebar{width:250px}.main-area{margin-left:250px}.content-area{padding:28px 24px}.topbar{padding:0 24px}.stat-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.dashboard-lower{grid-template-columns:1fr}.activity-panel .empty-state{min-height:150px}}
@media(max-width:760px){.sidebar{width:280px;transform:translateX(-102%);transition:transform .25s ease;box-shadow:20px 0 60px rgba(0,0,0,.35)}.sidebar.sidebar-open{transform:translateX(0)}.mobile-scrim{display:block;position:fixed;inset:0;z-index:25;border:0;background:rgba(0,0,0,.58)}.main-area{margin-left:0}.menu-button,.sidebar-close{display:grid}.topbar{height:62px;padding:0 15px}.topbar-left{gap:9px}.topbar-actions{gap:7px}.global-search{width:36px;padding:0 8px;border:0;background:transparent}.global-search input,.global-search kbd{display:none}.global-search>span{font-size:22px}.profile-copy,.profile-button>.chevron{display:none}.profile-button{padding:0}.content-area{padding:25px 16px}.welcome-row{align-items:flex-start;flex-direction:column;margin-bottom:20px}h1{font-size:26px}.date-chip{align-self:flex-start}.stat-grid{gap:9px}.stat-card{padding:13px;min-height:118px}.stat-value{font-size:22px}.finance-grid{grid-template-columns:1fr;gap:9px}.finance-card{padding:14px}.section-heading{align-items:flex-start;gap:10px}.live-tag{font-size:7px}.workspace-summary{grid-template-columns:1fr;gap:9px}.workspace-summary>div{padding:13px}.table-toolbar{align-items:flex-start;flex-direction:column}.table-actions{width:100%}.button-primary,.button-secondary{flex:1}.admin-footer{padding:13px 16px;gap:10px;flex-wrap:wrap}.breadcrumb{font-size:10px}.sidebar-close{font-size:23px}}
@media(max-width:390px){.stat-grid{grid-template-columns:1fr}.topbar-actions{gap:3px}.notification-button{width:29px}}
`;
