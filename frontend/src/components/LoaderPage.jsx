import { useEffect } from 'react';
import HtmlMarkup from './HtmlMarkup.jsx';
import { loaderMarkup } from '../markup/loader.js';

const loaderOnlyMarkup = loaderMarkup.split('<!-- LOGIN PAGE -->')[0];

export default function LoaderPage({ onReady, exiting, onExited }) {
  useEffect(() => {
    const loader = document.getElementById('loader');
    if (!loader) return undefined;
    const duration = 7000;
    let startedAt;
    let frame;
    let started = false;
    const observer = new MutationObserver(() => {
      if (loader.getAttribute('aria-label') === 'Hustler Loans loading complete — 100%') onReady();
    });
    observer.observe(loader, { attributes: true, attributeFilter: ['aria-label'] });

    const tick = (now) => {
      const progress = Math.min((now - startedAt) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      const percent = Math.round(eased * 100);
      const fill = loader.querySelector('#lpFill');
      const percentLabel = loader.querySelector('#lpPct');
      const status = loader.querySelector('#lpStatus');
      if (fill) fill.style.width = `${percent}%`;
      if (percentLabel) percentLabel.textContent = `${percent}%`;
      if (status) status.textContent = percent >= 94 ? 'Ready' : 'Loading your workspace';
      if (progress < 1) {
        frame = window.requestAnimationFrame(tick);
      } else {
        loader.setAttribute('aria-label', 'Hustler Loans loading complete — 100%');
      }
    };

    const start = () => {
      if (started) return;
      started = true;
      startedAt = performance.now();
      frame = window.requestAnimationFrame(tick);
    };
    if (document.fonts?.ready) document.fonts.ready.then(start);
    window.setTimeout(start, 1200);

    return () => {
      observer.disconnect();
      if (frame) window.cancelAnimationFrame(frame);
    };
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

  return <div className='loader-shell'><HtmlMarkup html={loaderOnlyMarkup} /></div>;
}
