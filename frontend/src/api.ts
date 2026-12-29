let tokenPromise: Promise<string> | null = null;

async function sessionToken(): Promise<string> {
  if (!tokenPromise) {
    tokenPromise = fetch("/api/session").then(async (response) => {
      if (!response.ok) throw new Error(`Could not establish local API session (${response.status})`);
      const body = await response.json();
      if (typeof body.token !== "string" || !body.token) throw new Error("Local API session returned no token");
      return body.token;
    }).catch((error) => {
      tokenPromise = null;
      throw error;
    });
  }
  return tokenPromise;
}

export async function api<T = any>(path: string, opts: RequestInit & { json?: unknown } = {}): Promise<T> {
  const init: RequestInit = { ...opts };
  const headers = new Headers(opts.headers);
  headers.set("Authorization", `Bearer ${await sessionToken()}`);
  if (opts.json !== undefined) {
    init.method = init.method ?? "POST";
    headers.set("Content-Type", "application/json");
    init.body = JSON.stringify(opts.json);
  }
  init.headers = headers;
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
