import { useEffect, useRef } from 'react';
import HtmlMarkup from '../HtmlMarkup.jsx';
import { complianceMarkup } from '../../markup/compliance.js';
import { privacyPolicyMarkup } from '../../markup/privacy-policy.js';

const policyMarkup = complianceMarkup.replace(
  /<div class="comp-section" id="comp-privacy">[\s\S]*?<\/div>/,
  privacyPolicyMarkup,
);

const sections = {
  '': 'comp-intro',
  licensing: 'comp-cbk',
  'data-protection': 'comp-data',
  consumer: 'comp-consumer',
  cost: 'comp-cost',
  collection: 'comp-collection',
  'mpesa-safety': 'comp-mpesa',
  complaints: 'comp-disputes',
  declaration: 'comp-declaration',
  glossary: 'comp-glossary',
  terms: 'comp-terms',
  privacy: 'comp-privacy',
  refunds: 'comp-refunds',
};
const slugs = Object.fromEntries(Object.entries(sections).map(([slug, id]) => [id, slug]));

export default function ComplianceSection() {
  const container = useRef(null);
  useEffect(() => {
    function syncSection() {
      const hash = window.location.hash;
      if (hash !== '#compliance' && !hash.startsWith('#compliance/')) return;
      const slug = hash.split('/')[1] || '';
      const id = sections[slug] || sections[''];
      const root = container.current;
      if (!root) return;
      root.querySelectorAll('.comp-section').forEach(section => {
        section.classList.toggle('active', section.id === id);
      });
      root.querySelectorAll('.comp-nav-btn').forEach(button => {
        const active = button.dataset.compTarget === id;
        button.classList.toggle('active', active);
        if (active) button.setAttribute('aria-current', 'true');
        else button.removeAttribute('aria-current');
      });
    }
    function reopenCurrentSection(event) {
      if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      const link = event.target.closest('a[href^="#compliance/"]');
      if (!link || link.getAttribute('href') !== window.location.hash) return;
      event.preventDefault();
      syncSection();
      container.current?.querySelector('.comp-content')?.scrollIntoView({ block: 'start' });
    }
    syncSection();
    window.addEventListener('hashchange', syncSection);
    document.addEventListener('click', reopenCurrentSection);
    return () => {
      window.removeEventListener('hashchange', syncSection);
      document.removeEventListener('click', reopenCurrentSection);
    };
  }, []);

  function handleNavigation(event) {
    const button = event.target.closest('[data-comp-target]');
    if (!button) return;
    const slug = slugs[button.dataset.compTarget];
    if (slug === undefined) return;
    const hash = slug ? '#compliance/' + slug : '#compliance';
    if (window.location.hash === hash) {
      container.current?.querySelector('.comp-content')?.scrollIntoView({ block: 'start' });
    } else {
      window.location.hash = hash;
    }
  }

  return <div ref={container} onClick={handleNavigation}><HtmlMarkup html={policyMarkup} /></div>;
}
