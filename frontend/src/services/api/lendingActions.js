/** Business actions use the same-origin application server. A retry retains
 * its request key until the server returns a successful result.
 */
import { fetchWithBearer } from '../../lib/authenticatedFetch.js';

export function createLendingActionClient({
  fetchRequest = globalThis.fetch,
  getAccessToken,
  createKey = () => globalThis.crypto.randomUUID(),
} = {}) {
  const pending = new Map();
  const inFlight = new Map();
  return function postLendingAction(path, payload = {}) {
    const body = JSON.stringify(payload);
    const operation = path + '\n' + body;
    if (inFlight.has(operation)) return inFlight.get(operation);
    let key = pending.get(operation);
    if (!key) {
      try { key = createKey(); }
      catch { return Promise.reject(new Error('Request identifiers are unavailable in this browser.')); }
      pending.set(operation, key);
    }
    const request = sendAction(path, body, key).then((data) => {
      pending.delete(operation);
      return data;
    }).finally(() => inFlight.delete(operation));
    inFlight.set(operation, request);
    return request;
  };

  async function sendAction(path, body, key) {
    let response;
    try {
      response = await fetchWithBearer('/api/v1' + path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key },
        body,
      }, { fetchRequest, getToken: getAccessToken });
    } catch (error) {
      if (error?.message === 'Please sign in to continue.' || error?.message?.startsWith('Authentication is unavailable')) {
        throw error;
      }
      throw new Error('The lending service could not be reached. You can retry this request.');
    }
    if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) {
      throw new Error('The lending action could not be completed. Please try again when the service is available.');
    }
    let result;
    try { result = await response.json(); }
    catch { throw new Error('The lending service returned an incomplete response.'); }
    const data = result?.data || result;
    if (!data?.id) throw new Error('The lending service returned an incomplete response.');
    return data;
  }
}
