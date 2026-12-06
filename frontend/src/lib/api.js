// Thin wrapper over the Legal Lense REST API. In development Vite proxies /api
// to the backend; in production the backend serves this app on the same origin.
const BASE = import.meta.env.VITE_API_BASE ?? "";

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, options);
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) message = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* body was not JSON */
    }
    throw new Error(message);
  }
  return res.status === 204 ? null : res.json();
}

export function analyzeDocument(file, { refresh = false, signal } = {}) {
  const form = new FormData();
  form.append("document", file);
  return request(`/api/analyze${refresh ? "?refresh=true" : ""}`, { method: "POST", body: form, signal });
}

export const getDocument = (id) => request(`/api/documents/${encodeURIComponent(id)}`);
export const listDocuments = () => request("/api/documents");
export const deleteDocument = (id) => request(`/api/documents/${encodeURIComponent(id)}`, { method: "DELETE" });
export const getHealth = () => request("/api/health");
