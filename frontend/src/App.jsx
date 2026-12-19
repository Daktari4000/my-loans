import { useCallback, useEffect, useState } from 'react';
import LandingPage from './components/landing/LandingPage.jsx';
import ApplicationPage from './components/ApplicationPage.jsx';
import LoaderPage from './components/LoaderPage.jsx';
import BorrowerLogin from './components/BorrowerLogin.jsx';
import BorrowerAuthPage from './components/BorrowerAuthPage.jsx';
import { publicPageUrl } from './publicPages.js';

const titles = {
  loans: 'Loans', calculator: 'Loan calculator', apply: 'Apply', impact: 'Impact',
  compliance: 'Compliance', faqs: 'FAQs', contact: 'Contact', investors: 'Funding partners',
  application: 'Loan application', login: 'My account', signup: 'Create your account',
};

const entryMotionKey = 'hustler-loans-entry-motion-seen';

function initialPhase() {
  try {
    return window.sessionStorage.getItem(entryMotionKey) === 'true' ? 'complete' : 'loading';
  } catch {
    return 'loading';
  }
}

export default function App() {
  const [phase, setPhase] = useState(initialPhase);
  const handleReady = useCallback(() => setPhase('revealing'), []);
  const handleExit = useCallback(() => {
    try {
      window.sessionStorage.setItem(entryMotionKey, 'true');
    } catch {
      // The page still works when browser storage is unavailable.
    }
    setPhase('complete');
  }, []);
  const page = window.location.pathname.split('/').filter(Boolean)[0] || 'home';
  const params = new URLSearchParams(window.location.search);

  useEffect(() => {
    // Preserve links shared before the public pages had their own URLs.
    if (window.location.pathname === '/' && window.location.hash) {
      const url = publicPageUrl(window.location.hash);
      if (url && url !== '/') {
        window.location.replace(url);
        return;
      }
    }
    document.title = (titles[page] ? titles[page] + ' | ' : '') + 'Hustler Loans Kenya';
  }, [page]);

  return (
    <>
      {phase !== 'loading' && (
        <div className={phase === 'revealing' ? 'homepage-transition' : undefined} aria-hidden={phase !== 'complete'}>
          {page === 'application'
            ? <ApplicationPage amount={params.get('amount')} fee={params.get('fee')} />
            : page === 'signup'
              ? <BorrowerAuthPage mode="signup" redirectTo="/application" />
            : page === 'login'
              ? <BorrowerLogin />
              : <LandingPage page={page} />}
        </div>
      )}
      {phase !== 'complete' && (
        <LoaderPage onReady={handleReady} exiting={phase === 'revealing'} onExited={handleExit} />
      )}
    </>
  );
}
