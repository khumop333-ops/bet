/**
 * Minimal Supabase PostgREST client (browser, publishable key).
 *
 * The publishable key is public by design — it ships in the bundle and is
 * constrained by row-level security (anon has SELECT only on the dashboard
 * tables/views; every write goes through the service key in CI).
 */

const SUPABASE_URL = (import.meta.env.VITE_SUPABASE_URL as string | undefined) ?? "";
const PUBLISHABLE_KEY =
  (import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY as string | undefined) ?? "";

export const supabaseConfigured = Boolean(SUPABASE_URL && PUBLISHABLE_KEY);

export interface SelectOptions {
  columns?: string;
  /** PostgREST operands, e.g. { match_date: "gte.2026-12-01", id: "in.(a,b)" } */
  filters?: Record<string, string>;
  /** e.g. "match_date.desc" */
  order?: string;
  limit?: number;
}

export async function sbSelect<T = Record<string, unknown>>(
  table: string,
  options: SelectOptions = {},
): Promise<T[]> {
  if (!supabaseConfigured) throw new Error("Supabase not configured");
  const params = new URLSearchParams({ select: options.columns ?? "*" });
  for (const [key, operand] of Object.entries(options.filters ?? {})) {
    params.set(key, operand);
  }
  if (options.order) params.set("order", options.order);
  if (options.limit) params.set("limit", String(options.limit));

  const res = await fetch(`${SUPABASE_URL}/rest/v1/${table}?${params.toString()}`, {
    headers: { apikey: PUBLISHABLE_KEY, Authorization: `Bearer ${PUBLISHABLE_KEY}` },
  });
  if (!res.ok) throw new Error(`${table} -> HTTP ${res.status}`);
  return (await res.json()) as T[];
}
