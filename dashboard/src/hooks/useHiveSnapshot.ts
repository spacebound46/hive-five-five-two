import { useEffect, useMemo, useState } from 'react';
import { createAdapter, resolveMode } from '../adapter/createAdapter';
import { buildDemoDesk } from '../adapter/mock';
import type { FeedStatus, HiveDesk } from '../types/hive';

interface Options {
  mode?: string;
  baseUrl?: string;
}

export function useHiveDesk(options: Options = {}) {
  const adapter = useMemo(
    () => createAdapter({ mode: options.mode, baseUrl: options.baseUrl }),
    [options.mode, options.baseUrl],
  );
  const [desk, setDesk] = useState<HiveDesk | null>(() => {
    const mode = resolveMode(options.mode ?? import.meta.env.VITE_HIVE_MODE);
    return mode === 'demo' ? buildDemoDesk() : null;
  });
  const [error, setError] = useState<string | null>(null);
  const [status, setStatus] = useState<FeedStatus>(adapter.mode === 'demo' ? 'demo' : 'connecting');

  useEffect(() => {
    let alive = true;
    setStatus(adapter.mode === 'demo' ? 'demo' : 'connecting');
    adapter
      .getDesk()
      .then((next) => {
        if (!alive) return;
        setDesk(next);
        setError(null);
        setStatus(adapter.mode === 'demo' ? 'demo' : 'live');
      })
      .catch((err: unknown) => {
        if (!alive) return;
        setError(err instanceof Error ? err.message : 'The engine did not answer.');
        setStatus('offline');
      });

    const unsubscribe = adapter.subscribe((snapshot) => {
      if (!alive) return;
      setDesk((current) => (current ? { ...current, snapshot } : current));
      if (adapter.mode === 'live') {
        setStatus('live');
        setError(null);
      }
    });

    return () => {
      alive = false;
      unsubscribe();
    };
  }, [adapter]);

  return { desk, error, status, source: adapter.mode };
}
