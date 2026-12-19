import { useEffect, useState } from 'react';
import { getAdminView } from '../services/api/adminViews.js';

export function useAdminView(page, search = '', offset = 0, revision = 0, enabled = true) {
  const [state, setState] = useState({ loading: true, data: null, meta: {}, error: '' });
  useEffect(() => {
    if (!enabled) {
      setState({ loading: false, data: null, meta: {}, error: '' });
      return undefined;
    }
    const controller = new AbortController();
    setState({ loading: true, data: null, meta: {}, error: '' });
    const timer = window.setTimeout(() => {
      getAdminView(page, { signal: controller.signal, search, offset })
        .then(({ data, meta }) => setState({ loading: false, data, meta, error: '' }))
        .catch((error) => {
          if (error.name !== 'AbortError') setState({ loading: false, data: null, meta: {}, error: error.message });
        });
    }, search ? 250 : 0);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [page, search, offset, revision, enabled]);
  return state;
}
