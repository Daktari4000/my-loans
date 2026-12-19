import { renderUiIcons } from './UiIconMarkup.jsx';
import { pageLinks } from '../publicPages.js';

export default function HtmlMarkup({ html }) {
  const markup = pageLinks(renderUiIcons(html)).replaceAll('href="#apply"', 'href="/apply"');
  return <div dangerouslySetInnerHTML={{ __html: markup }} />;
}
