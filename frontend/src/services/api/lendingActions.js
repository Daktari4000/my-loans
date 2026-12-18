/** Business actions use the same-origin application server. A retry retains
 * its request key until the server returns a successful result.
 */
export function createLendingActionClient() {
  const pending = new Map();
  return async function postLendingAction(path, payload = {}) {
    const body = JSON.stringify(payload);
    const operation = path + '\n' + body;
    let key = pending.get(operation);
    if (!key) {
      if (!globalThis.crypto?.randomUUID) throw new Error('Request identifiers are unavailable in this browser.');
      key = globalThis.crypto.randomUUID();
      pending.set(operation, key);
    }
    let response;
    try {
      response = await fetch('/api/v1' + path, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key },
        body,
      });
    } catch {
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
    pending.delete(operation);
    return data;
  };
}
