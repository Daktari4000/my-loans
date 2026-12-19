import { createClient } from '@supabase/supabase-js';

const runtimeEnv = import.meta.env || {};
const url = runtimeEnv.VITE_SUPABASE_URL;
const publishableKey = runtimeEnv.VITE_SUPABASE_PUBLISHABLE_KEY;

export const supabase = url && publishableKey
  ? createClient(url, publishableKey, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        detectSessionInUrl: true,
        storage: window.localStorage,
      },
    })
  : null;

export async function getAccessToken() {
  if (!supabase) return null;
  const { data, error } = await supabase.auth.getSession();
  if (error) throw new Error('Authentication is unavailable. Please sign in again.');
  return data.session?.access_token || null;
}
