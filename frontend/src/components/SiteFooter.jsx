import HtmlMarkup from './HtmlMarkup.jsx';
import { siteFooterMarkup } from '../markup/site-footer.js';

// The legacy footer bundle contains a hidden loan modal that asked for a
// password and dashboard PIN. Phase 1 uses Supabase email OTP instead, so the
// obsolete credential-collection markup must not be rendered into the page.
const renderedFooterMarkup = siteFooterMarkup.replace(
  /<!-- ═══ LOAN APPLICATION MODAL ═══ -->[\s\S]*?(?=<!-- ═══ CHAT WIDGET ═══ -->)/,
  '',
);

export default function SiteFooter() {
  return <HtmlMarkup html={renderedFooterMarkup} />;
}
