const baseUrl = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '');

export const MIN_LOAN_AMOUNT = 1000;
export const MAX_LOAN_AMOUNT = 2000000;

async function get(path, signal) {
  const response = await fetch(baseUrl + path, { signal });
  if (!response.ok) throw new Error('The pricing service is unavailable.');
  return response.json();
}

export function getLoanPackages(signal) {
  return get('/pricing/packages', signal);
}

export function getLoanQuote(amount, signal) {
  return get('/pricing/quote?amount=' + encodeURIComponent(amount), signal);
}
