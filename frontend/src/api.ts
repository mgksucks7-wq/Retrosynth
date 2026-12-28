export async function api<T = any>(path: string, opts: RequestInit & { json?: unknown } = {}): Promise<T> {
  const init: RequestInit = { ...opts };
  if (opts.json !== undefined) {
    init.method = init.method ?? "POST";
    init.headers = { "Content-Type": "application/json" };
    init.body = JSON.stringify(opts.json);
  }
  const r = await fetch(path, init);
  const text = await r.text();
  let data: any = text;
  try { data = JSON.parse(text); } catch { /* plain text */ }
  if (!r.ok) {
    const d = typeof data === "object" && data ? (data.detail ?? data.errors ?? data) : data;
    throw new Error(typeof d === "string" ? d : JSON.stringify(d, null, 2));
  }
  return data as T;
}
export const NOT_LEGAL = "Screening result - not legal advice or regulatory clearance.";
