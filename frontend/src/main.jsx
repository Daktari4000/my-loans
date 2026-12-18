import { createRoot } from 'react-dom/client';

const root = createRoot(document.getElementById('root'));
const isAdmin = /^\/admin\/?$/.test(window.location.pathname);

const isBorrower = /^\/dashboard(?:\/[^/]+)?\/?$/.test(window.location.pathname);

if (isBorrower) {
  import('./features/borrower/BorrowerDashboard.jsx').then(({ default: BorrowerDashboard }) => {
    root.render(<BorrowerDashboard />);
  });
} else if (isAdmin) {
  import('./features/staff/AdminPage.jsx').then(({ default: AdminPage }) => {
    root.render(<AdminPage />);
  });
} else {
  import('./customer-entry.jsx').then(({ default: CustomerApp }) => {
    root.render(<CustomerApp />);
  });
}
