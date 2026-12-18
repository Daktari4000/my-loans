import { iconSvgs } from './iconSvgs.js';

export function renderUiIcons(markup) {
  return markup.replace(/<span data-ui-icon="([a-z-]+)" data-size="(\d+)"><\/span>/g, (_, name, rawSize) => {
    const size = Number(rawSize);
    if (name === 'mpesa') {
      return `<img class="mpesa-logo" src="/assets/mpesa-logo.webp" alt="M-PESA" style="height:${size}px" />`;
    }

    const svg = iconSvgs[name];
    if (!svg) return '';
    return svg.replace('width="24"', `width="${size}"`).replace('height="24"', `height="${size}"`);
  });
}
