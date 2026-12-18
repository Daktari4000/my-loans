import { useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import HtmlMarkup from '../HtmlMarkup.jsx';
import DemoActivityFeed from './DemoActivityFeed.jsx';
import { homeMarkup } from '../../markup/home.js';

function replaceActivityArea(markup) {
  const start = markup.indexOf('<div class="dash-fx">');
  const closing = '\n        </div>\n      </div>\n    </div>\n  </div>\n\n  <div class="ticker-wrap">';
  const end = markup.indexOf(closing, start);
  if (start < 0 || end < 0) return markup;
  return (markup.slice(0, start) + '<div class="dash-fx" data-demo-activity></div>' +
    markup.slice(end + '\n        </div>'.length))
    .replace('<div class="live-badge">Live</div>', '<div class="live-badge">Live feed</div>');
}

const dashboardMarkup = replaceActivityArea(homeMarkup);

export default function HomeSection() {
  const sectionRef = useRef(null);
  const [activityTarget, setActivityTarget] = useState(null);

  useLayoutEffect(() => {
    setActivityTarget(sectionRef.current?.querySelector('[data-demo-activity]') || null);
  }, []);

  return (
    <div ref={sectionRef}>
      <HtmlMarkup html={dashboardMarkup} />
      {activityTarget && createPortal(<DemoActivityFeed />, activityTarget)}
    </div>
  );
}
