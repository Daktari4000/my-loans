import { useEffect } from 'react';
import HtmlMarkup from './HtmlMarkup.jsx';
import { loaderMarkup } from '../markup/loader.js';
import { loaderRuntime } from '../legacy/loaderRuntime.js';

export default function LoaderPage({ onReady, exiting, onExited }) {
  useEffect(() => {
    const loader = document.getElementById('loader');
    if (!loader) return undefined;
    const observer = new MutationObserver(() => {
      if (loader.getAttribute('aria-label') === 'Hustler Loans loading complete — 100%') onReady();
    });
    observer.observe(loader, { attributes: true, attributeFilter: ['aria-label'] });
    const runtime = document.createElement('script');
    runtime.textContent = loaderRuntime;
    document.body.appendChild(runtime);
    return () => { observer.disconnect(); runtime.remove(); };
  }, [onReady]);

  useEffect(() => {
    if (!exiting) return undefined;
    const loader = document.getElementById('loader');
    if (!loader) return undefined;
    const finish = (event) => {
      if (event.target === loader && event.animationName === 'loaderOut') onExited();
    };
    loader.addEventListener('animationend', finish);
    loader.classList.add('exit');
    const fallback = window.setTimeout(onExited, 1200);
    return () => {
      loader.removeEventListener('animationend', finish);
      window.clearTimeout(fallback);
    };
  }, [exiting, onExited]);

  return <div className='loader-shell'><HtmlMarkup html={loaderMarkup} /></div>;
}
