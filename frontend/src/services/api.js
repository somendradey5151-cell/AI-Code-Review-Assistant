const BASE = (import.meta.env.VITE_API_URL || "http://localhost:5000") + "/api";

export async function api(path, { method = "GET", body, text } = {}) {
  const token = sessionStorage.getItem("token");
  const json = body && !(body instanceof FormData);
  const res = await fetch(BASE + path, {
    method,
    headers: { ...(token && { Authorization: `Bearer ${token}` }), ...(json && { "Content-Type": "application/json" }) },
    body: json ? JSON.stringify(body) : body,
  });
  if (res.status === 401 && token) { sessionStorage.clear(); location.reload(); }
  if (res.status === 204) return null;
  if (text && res.ok) return res.text();
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || data.msg || "Request failed");
  return data;
}
