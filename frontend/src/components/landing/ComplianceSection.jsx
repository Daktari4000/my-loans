import { useEffect, useLayoutEffect, useRef, useState } from 'react';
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

function currentSection() {
  const slug = window.location.pathname.split('/')[2] || '';
  return Object.hasOwn(sections, slug) ? slug : '';
}

export default function ComplianceSection() {
  const container = useRef(null);
  const [slug, setSlug] = useState(currentSection);

  useEffect(() => {
    const onHistoryChange = () => setSlug(currentSection());
    window.addEventListener('popstate', onHistoryChange);
    return () => window.removeEventListener('popstate', onHistoryChange);
  }, []);

  useLayoutEffect(() => {
    const root = container.current;
    if (!root) return;
    const id = sections[slug] || sections[''];
    root.querySelectorAll('.comp-section').forEach(section => {
      section.classList.toggle('active', section.id === id);
    });
    root.querySelectorAll('.comp-nav-btn').forEach(button => {
      const active = button.dataset.compTarget === id;
      button.classList.toggle('active', active);
      if (active) button.setAttribute('aria-current', 'true');
      else button.removeAttribute('aria-current');
    });
  }, [slug]);

  function openSection(nextSlug, scrollToContent = false) {
    const path = '/compliance' + (nextSlug ? '/' + nextSlug : '');
    if (window.location.pathname.replace(/\/$/, '') !== path) {
      window.history.pushState(null, '', path);
    }
    setSlug(nextSlug);
    if (scrollToContent) {
      container.current?.querySelector('.comp-content')?.scrollIntoView({ block: 'start' });
    }
  }

  function handleNavigation(event) {
    const button = event.target.closest('[data-comp-target]');
    if (button) {
      const nextSlug = slugs[button.dataset.compTarget];
      if (nextSlug !== undefined) openSection(nextSlug);
      return;
    }
    const link = event.target.closest('a[href]');
    if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey
      || event.shiftKey || event.altKey || link.target || link.hasAttribute('download')) return;
    const url = new URL(link.href, window.location.href);
    if (url.origin !== window.location.origin || url.search || url.hash) return;
    const match = /^\/compliance(?:\/([a-z-]+))?\/?$/.exec(url.pathname);
    if (!match || !Object.hasOwn(sections, match[1] || '')) return;
    event.preventDefault();
    openSection(match[1] || '', true);
  }

  return <div ref={container} onClick={handleNavigation}><HtmlMarkup html={policyMarkup} /></div>;
}
