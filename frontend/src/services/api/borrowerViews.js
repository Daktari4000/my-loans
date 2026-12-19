import { fetchWithBearer } from '../../lib/authenticatedFetch.js';

export async function getBorrowerView(path, signal, options = {}) {
  const response = await fetchWithBearer('/api/v1' + path, { signal }, options);
  if (response.status === 401) throw new Error('Your sign-in has expired. Please sign in again.');
  if (response.status === 403) throw new Error('Your borrower account is not active.');
  if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('Borrower service unavailable.');
  }
  const payload = await response.json();
  return Object.prototype.hasOwnProperty.call(payload, 'data') ? payload.data : payload;
}
