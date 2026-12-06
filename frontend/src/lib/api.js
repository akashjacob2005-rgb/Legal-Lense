// Thin wrapper over the Legal Lense REST API. In development Vite proxies /api
// to the backend; in production the backend serves this app on the same origin.
// The session lives in an HttpOnly cookie, so requests just need to send cookies.
const BASE = import.meta.env.VITE_API_BASE ?? "";

export class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message);
    this.status = status;
    this.fields = fields; // field name -> message, for validation errors
  }
}

// FastAPI validation errors arrive as [{loc: ["body", "password"], msg: "Value error, ..."}].
function parseDetail(detail) {
  if (typeof detail === "string") return { message: detail, fields: {} };
  if (Array.isArray(detail)) {
    const fields = {};
    for (const d of detail) {
      const name = d.loc?.[d.loc.length - 1];
      const msg = String(d.msg ?? "").replace(/^Value error, /, "");
      if (name && !fields[name]) fields[name] = msg;
    }
    return { message: Object.values(fields)[0] ?? "Please check the form.", fields };
  }
  return { message: JSON.stringify(detail), fields: {} };
}

async function request(path, { json, ...options } = {}) {
  if (json !== undefined) {
    options.body = JSON.stringify(json);
    options.headers = { "Content-Type": "application/json", ...options.headers };
  }
  let res;
  try {
    res = await fetch(`${BASE}${path}`, { credentials: "include", ...options });
  } catch (err) {
    if (err.name === "AbortError") throw err;
    throw new ApiError("Can't reach the Legal Lense server. Is the backend running?", 0);
  }
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    let fields = {};
    try {
      const body = await res.json();
      if (body?.detail) ({ message, fields } = parseDetail(body.detail));
    } catch {
      /* body was not JSON */
    }
    // A protected call failing with 401 means the session ended: tell the auth provider.
    if (res.status === 401 && !path.startsWith("/api/auth/")) window.dispatchEvent(new Event("auth:expired"));
    throw new ApiError(message, res.status, fields);
  }
  return res.status === 204 ? null : res.json();
}

// Reports
export function analyzeDocument(file, { refresh = false, signal } = {}) {
  const form = new FormData();
  form.append("document", file);
  return request(`/api/analyze${refresh ? "?refresh=true" : ""}`, { method: "POST", body: form, signal });
}
export const getDocument = (id) => request(`/api/documents/${encodeURIComponent(id)}`);
export const listDocuments = () => request("/api/documents");
export const deleteDocument = (id) => request(`/api/documents/${encodeURIComponent(id)}`, { method: "DELETE" });
export const getHealth = () => request("/api/health");

// Accounts
export const getMe = () => request("/api/auth/me");
export const login = (identifier, password, remember) =>
  request("/api/auth/login", { method: "POST", json: { identifier, password, remember } });
export const register = (username, email, password) =>
  request("/api/auth/register", { method: "POST", json: { username, email, password } });
export const logout = () => request("/api/auth/logout", { method: "POST" });
export const forgotPassword = (email) => request("/api/auth/forgot-password", { method: "POST", json: { email } });
export const resetPassword = (token, password) =>
  request("/api/auth/reset-password", { method: "POST", json: { token, password } });
export const changePassword = (current_password, new_password) =>
  request("/api/auth/change-password", { method: "POST", json: { current_password, new_password } });
