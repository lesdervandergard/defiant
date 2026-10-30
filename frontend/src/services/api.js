const TOKEN_KEY = "defiant.token";

export const tokenStore = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  set: (t) => sessionStorage.setItem(TOKEN_KEY, t),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

function errorMessage(body, status) {
  const d = body?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((e) => e.msg.replace(/^Value error, /, "")).join("; ");
  return `Request failed (${status})`;
}

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (fn) => (onUnauthorized = fn);

export async function request(path, { method = "GET", body, form, raw } = {}) {
  const headers = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  let payload;
  if (form) payload = form;
  else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }
  const res = await fetch(`/api${path}`, { method, headers, body: payload });
  if (res.status === 401 && token) onUnauthorized();
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new ApiError(res.status, errorMessage(data, res.status));
  }
  if (raw) return res;
  return res.status === 204 ? null : res.json();
}

const qs = (params = {}) => {
  const p = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => v !== "" && v != null && p.set(k, v));
  const s = p.toString();
  return s ? `?${s}` : "";
};

export async function downloadFile(path, filename) {
  const res = await request(path, { raw: true });
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export const api = {
  login: (email, password) => request("/auth/login", { method: "POST", body: { email, password } }),
  register: (data) => request("/auth/register", { method: "POST", body: data }),
  logout: () => request("/auth/logout", { method: "POST" }),
  me: () => request("/auth/me"),
  updateMe: (data) => request("/auth/me", { method: "PATCH", body: data }),
  dashboard: () => request("/dashboard"),
  markRead: (id) => request(`/notifications/${id}/read`, { method: "POST" }),
  patients: (params) => request(`/patients${qs(params)}`),
  patient: (id) => request(`/patients/${id}`),
  createPatient: (data) => request("/patients", { method: "POST", body: data }),
  updatePatient: (id, data) => request(`/patients/${id}`, { method: "PATCH", body: data }),
  deletePatient: (id) => request(`/patients/${id}`, { method: "DELETE" }),
  records: (pid, params) => request(`/patients/${pid}/records${qs(params)}`),
  createRecord: (pid, data) => request(`/patients/${pid}/records`, { method: "POST", body: data }),
  updateRecord: (id, data) => request(`/records/${id}`, { method: "PATCH", body: data }),
  deleteRecord: (id) => request(`/records/${id}`, { method: "DELETE" }),
  upload: (rid, file) => {
    const form = new FormData();
    form.append("file", file);
    return request(`/records/${rid}/attachments`, { method: "POST", form });
  },
  deleteAttachment: (id) => request(`/attachments/${id}`, { method: "DELETE" }),
  analytics: (months) => request(`/reports/analytics${qs({ months })}`),
  exportPatients: (params) => downloadFile(`/reports/export/patients${qs(params)}`, "patients.csv"),
  exportRecords: (params) => downloadFile(`/reports/export/records${qs(params)}`, "records.csv"),
  users: () => request("/users"),
  updateUser: (id, data) => request(`/users/${id}`, { method: "PATCH", body: data }),
  auditLogs: (params) => request(`/audit-logs${qs(params)}`),
};
