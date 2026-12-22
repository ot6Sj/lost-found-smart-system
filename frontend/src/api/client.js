const API_BASE = "/api";

export function getToken() {
  return localStorage.getItem("lf_token");
}

export function setToken(token) {
  if (token) localStorage.setItem("lf_token", token);
  else localStorage.removeItem("lf_token");
}

function authHeaders() {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handleResponse(res) {
  if (!res.ok) {
    let msg = `Erreur HTTP ${res.status}`;
    try {
      const data = await res.json();
      if (data.detail) msg = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail);
    } catch {
      // ignore non-JSON body
    }
    throw new Error(msg);
  }
  return res.json();
}

export async function labSegment(formData) {
  const res = await fetch(`${API_BASE}/lab/segment`, { method: "POST", body: formData });
  return handleResponse(res);
}

export async function labCompare(formData) {
  const res = await fetch(`${API_BASE}/lab/compare`, { method: "POST", body: formData });
  return handleResponse(res);
}

export async function analyzeImagePreview(formData) {
  const res = await fetch(`${API_BASE}/images/analyze`, { method: "POST", body: formData });
  return handleResponse(res);
}

export async function searchByPhoto(formData) {
  const auto = !formData.get("category_slug");
  const path = auto ? "/search/auto" : "/search";
  const res = await fetch(API_BASE + path, { method: "POST", body: formData });
  if (auto && res.status === 404) return { results: [], reason: "unavailable" };
  return handleResponse(res);
}

export async function fetchMeta() {
  const res = await fetch(`${API_BASE}/objects/meta`);
  return handleResponse(res);
}

export async function fetchObjects(type) {
  const query = type ? `?type=${encodeURIComponent(type)}` : "";
  const res = await fetch(`${API_BASE}/objects${query}`);
  return handleResponse(res);
}

export async function fetchObject(objectId) {
  const res = await fetch(`${API_BASE}/objects/${objectId}`);
  return handleResponse(res);
}

export async function fetchMyObjects() {
  const res = await fetch(`${API_BASE}/objects/mine`, { headers: authHeaders() });
  return handleResponse(res);
}

export async function fetchHistory() {
  const res = await fetch(`${API_BASE}/objects/history`, { headers: authHeaders() });
  return handleResponse(res);
}

export async function updateObjectBbox(objectId, bbox) {
  const fd = new FormData();
  fd.append("bbox", JSON.stringify(bbox));
  const res = await fetch(`${API_BASE}/objects/${objectId}/bbox`, {
    method: "PUT",
    headers: authHeaders(),
    body: fd,
  });
  return handleResponse(res);
}

export async function fetchMatches(objectId, recompute = false) {
  const res = await fetch(`${API_BASE}/objects/${objectId}/matches?recompute=${recompute}`);
  return handleResponse(res);
}

export async function createObject(formData) {
  const res = await fetch(`${API_BASE}/objects`, { method: "POST", body: formData, headers: authHeaders() });
  return handleResponse(res);
}

export async function createClaim(matchId, answerText) {
  const res = await fetch(`${API_BASE}/matches/${matchId}/claim`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ answer_text: answerText }),
  });
  return handleResponse(res);
}

export async function fetchIncomingClaims() {
  const res = await fetch(`${API_BASE}/claims/incoming`, { headers: authHeaders() });
  return handleResponse(res);
}

export async function decideClaim(claimId, decision) {
  const res = await fetch(`${API_BASE}/claims/${claimId}/decision`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ decision }),
  });
  return handleResponse(res);
}

export async function fetchNotifications() {
  const res = await fetch(`${API_BASE}/notifications`, { headers: authHeaders() });
  return handleResponse(res);
}

export async function markNotificationRead(notificationId) {
  const res = await fetch(`${API_BASE}/notifications/${notificationId}/read`, {
    method: "PATCH",
    headers: authHeaders(),
  });
  return handleResponse(res);
}

export async function fetchMe() {
  const res = await fetch(`${API_BASE}/auth/me`, { headers: authHeaders() });
  return handleResponse(res);
}

export async function login(email, password) {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  return handleResponse(res);
}

export async function register(email, full_name, password) {
  const res = await fetch(`${API_BASE}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, full_name, password }),
  });
  return handleResponse(res);
}

export async function fetchAdminStats() {
  const res = await fetch(`${API_BASE}/admin/stats`, { headers: authHeaders() });
  return handleResponse(res);
}

export async function fetchAdminObjects() {
  const res = await fetch(`${API_BASE}/admin/objects`, { headers: authHeaders() });
  return handleResponse(res);
}

export async function adminRecomputeMatches() {
  const res = await fetch(`${API_BASE}/admin/recompute-matches`, {
    method: "POST",
    headers: authHeaders(),
  });
  return handleResponse(res);
}
