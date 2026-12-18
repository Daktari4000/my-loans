import { useCallback, useEffect, useState } from 'react';
import LandingPage from './components/landing/LandingPage.jsx';
import ApplicationPage from './components/ApplicationPage.jsx';
import LoaderPage from './components/LoaderPage.jsx';

export default function App() {
  const [phase, setPhase] = useState('loading');
  const [routeHash, setRouteHash] = useState(window.location.hash);
  const handleReady = useCallback(() => setPhase('revealing'), []);
  const handleExit = useCallback(() => setPhase('complete'), []);

  useEffect(() => {
    const updateRoute = () => {
      const nextHash = window.location.hash;
      setRouteHash(nextHash);
      if (nextHash.startsWith('#application')) window.scrollTo(0, 0);
    };
    window.addEventListener('hashchange', updateRoute);
    return () => window.removeEventListener('hashchange', updateRoute);
  }, []);

  useEffect(() => {
    if (phase !== 'complete') return undefined;
    const plainSections = ['home', 'investors', 'contact', 'faqs', 'compliance'];
    const hash = routeHash.replace(/^#/, '');
    const target = hash.startsWith('compliance/') ? '.comp-content' :
      plainSections.includes(hash) ? '#' + hash : null;
    if (!target) return undefined;
    const frame = window.requestAnimationFrame(() => {
      document.querySelector(target)?.scrollIntoView({ block: 'start', behavior: 'auto' });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [phase, routeHash]);

  const isApplication = routeHash.startsWith('#application');
  const applicationParams = new URLSearchParams(routeHash.split('?')[1] || '');
  const amount = applicationParams.get('amount');
  const fee = applicationParams.get('fee');

  return (
    <>
      {phase !== 'loading' && (
        <div className='homepage-transition' aria-hidden={phase !== 'complete'}>
          {isApplication ? <ApplicationPage amount={amount} fee={fee} /> : <LandingPage />}
        </div>
      )}
      {phase !== 'complete' && (
        <LoaderPage onReady={handleReady} exiting={phase === 'revealing'} onExited={handleExit} />
      )}
    </>
  );
}
