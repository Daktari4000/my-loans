import { getAccessToken } from './supabase.js';

export async function fetchWithBearer(
  input,
  init = {},
  { fetchRequest = globalThis.fetch, getToken = getAccessToken } = {},
) {
  const token = await getToken();
  if (!token) throw new Error('Please sign in to continue.');
  return fetchRequest(input, {
    ...init,
    headers: {
      ...(init.headers || {}),
      Authorization: `Bearer ${token}`,
    },
  });
}
