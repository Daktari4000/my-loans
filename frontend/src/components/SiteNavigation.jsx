import { useEffect } from 'react';
import HtmlMarkup from './HtmlMarkup.jsx';
import { siteNavigationMarkup } from '../markup/site-navigation.js';

export default function SiteNavigation({ page = 'home' }) {
  useEffect(() => {
    const menuButton = document.querySelector('.nav-menu-toggle');
    const links = document.querySelector('.nav-links');
    if (!menuButton || !links) return undefined;

    const closeMenu = () => {
      links.classList.remove('is-open');
      menuButton.setAttribute('aria-expanded', 'false');
      menuButton.setAttribute('aria-label', 'Open navigation menu');
    };
    const toggleMenu = () => {
      const isOpen = menuButton.getAttribute('aria-expanded') === 'true';
      menuButton.setAttribute('aria-expanded', String(!isOpen));
      menuButton.setAttribute('aria-label', isOpen ? 'Open navigation menu' : 'Close navigation menu');
      links.classList.toggle('is-open', !isOpen);
    };
    const handleKeyDown = (event) => {
      if (event.key === 'Escape' && menuButton.getAttribute('aria-expanded') === 'true') {
        closeMenu();
        menuButton.focus();
      }
    };
    const handleResize = () => {
      if (window.innerWidth > 1100) closeMenu();
    };

    menuButton.addEventListener('click', toggleMenu);
    links.addEventListener('click', closeMenu);
    document.addEventListener('keydown', handleKeyDown);
    window.addEventListener('resize', handleResize);

    return () => {
      menuButton.removeEventListener('click', toggleMenu);
      links.removeEventListener('click', closeMenu);
      document.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('resize', handleResize);
    };
  }, []);

  const navigation = siteNavigationMarkup.replace(' class="active"', '').replace(
    'href="#" class="btn-nav-login">Login',
    'href="/dashboard" class="btn-nav-login">My account'
  );
  const activeNavigation = navigation.replace(
    '<a href="#' + page + '">',
    '<a href="#' + page + '" class="active" aria-current="page">',
  );
  return <HtmlMarkup html={activeNavigation} />;
}
