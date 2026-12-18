import { createRoot } from 'react-dom/client';

const root = createRoot(document.getElementById('root'));
const isAdmin = /^\/admin\/?$/.test(window.location.pathname);

if (isAdmin) {
  import('./features/staff/AdminPage.jsx').then(({ default: AdminPage }) => {
    root.render(<AdminPage />);
  });
} else {
  import('./customer-entry.jsx').then(({ default: CustomerApp }) => {
    root.render(<CustomerApp />);
  });
}
