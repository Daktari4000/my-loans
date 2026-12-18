export async function getBorrowerView(path, signal) {
  const response = await fetch('/api/v1' + path, { signal });
  if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) {
    throw new Error('Borrower service unavailable.');
  }
  const payload = await response.json();
  return Object.prototype.hasOwnProperty.call(payload, 'data') ? payload.data : payload;
}
