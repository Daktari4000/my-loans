/** Public URLs shared by navigation, footer links and older hash bookmarks. */
const pages = new Set(['loans', 'calculator', 'apply', 'impact', 'compliance', 'faqs', 'contact', 'investors']);

export function publicPageUrl(fragment) {
  const value = fragment.replace(/^#/, '');
  const [path, query] = value.split('?');
  if (path === 'home') return '/';
  if (path === 'application' || path === 'login') return '/' + path + (query ? '?' + query : '');
  if (pages.has(path)) return '/' + path + (query ? '?' + query : '');
  if (path.startsWith('compliance/') && /^compliance\/[a-z-]+$/.test(path)) return '/' + path;
  return null;
}

export function pageLinks(markup) {
  return markup.replace(/href="#([^"]+)"/g, (original, fragment) => {
    const url = publicPageUrl(fragment);
    return url ? 'href="' + url + '"' : original;
  });
}
