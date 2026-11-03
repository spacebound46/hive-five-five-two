import { createDemoAdapter } from './mock';
import { createHttpAdapter } from './http';

export interface AdapterEnv {
  mode?: string;
  baseUrl?: string;
  runId?: number;
}

export type HiveAdapter = ReturnType<typeof createDemoAdapter> | ReturnType<typeof createHttpAdapter>;

export function resolveMode(mode: string | undefined): 'demo' | 'live' {
  const value = (mode ?? 'demo').trim().toLowerCase();
  if (value === 'live' || value === 'http' || value === 'engine') return 'live';
  return 'demo';
}

/** Demo unless `VITE_HIVE_MODE` is live. A failed live fetch does not fall back to the seed. */
export function createAdapter(env: AdapterEnv = {}): HiveAdapter {
  const mode = resolveMode(env.mode ?? import.meta.env.VITE_HIVE_MODE);
  if (mode === 'live') {
    const baseUrl = env.baseUrl ?? import.meta.env.VITE_HIVE_API_BASE ?? 'http://127.0.0.1:8000';
    return createHttpAdapter(baseUrl, env.runId);
  }
  return createDemoAdapter();
}
