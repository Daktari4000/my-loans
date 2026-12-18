import { renderUiIcons } from './UiIconMarkup.jsx';

export default function HtmlMarkup({ html }) {
  const markup = renderUiIcons(html).replaceAll('href="#apply"', 'href="#application"');
  return <div dangerouslySetInnerHTML={{ __html: markup }} />;
}
