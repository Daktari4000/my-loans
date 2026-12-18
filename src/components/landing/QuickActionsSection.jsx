import HtmlMarkup from '../HtmlMarkup.jsx';
import { quickactionsMarkup } from '../../markup/quick-actions.js';

export default function QuickActionsSection() {
  const applyLinkMarkup = quickactionsMarkup.replace('<a href="#loans" class="qa-card">', '<a href="#application" class="qa-card">');
  return <HtmlMarkup html={applyLinkMarkup} />;
}
