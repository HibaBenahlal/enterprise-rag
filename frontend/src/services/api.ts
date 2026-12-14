const TOKEN_KEY = "atlas_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}
export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = { ...(init.headers as Record<string, string>) };
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (init.body && typeof init.body === "string") headers["Content-Type"] = "application/json";
  const res = await fetch(path, { ...init, headers });
  if (!res.ok) {
    let detail = `Erreur ${res.status}`;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* keep default */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, body: unknown) =>
    request<T>(path, { method: "POST", body: JSON.stringify(body) }),
  postForm: async <T>(path: string, form: FormData) => {
    const token = getToken();
    const res = await fetch(path, {
      method: "POST",
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
      body: form,
    });
    if (!res.ok) {
      let detail = `Erreur ${res.status}`;
      try {
        const b = await res.json();
        detail = b.detail || detail;
      } catch { /* ignore */ }
      throw new Error(detail);
    }
    return res.json() as Promise<T>;
  },
  delete: <T>(path: string) => request<T>(path, { method: "DELETE" }),
  download: async (documentId: string, filename: string) => {
    const token = getToken();
    const res = await fetch(`/api/v1/documents/${documentId}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    });
    if (!res.ok) throw new Error("Téléchargement refusé ou impossible.");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  },
};

export async function fetchHealth(path: "/health" | "/ready"): Promise<unknown> {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`Statut ${res.status}`);
  return res.json();
}
