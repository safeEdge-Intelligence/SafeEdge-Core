// Model layer: the only place that knows how to talk HTTP to the backend.
// Views and controllers never call fetch() directly.

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";
export const ROOT_URL = API_BASE_URL.replace(/\/api\/v1\/?$/, "");

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function handleResponse(response) {
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(body?.detail ?? response.statusText, response.status);
  }
  if (response.status === 204) return null;
  return response.json();
}

async function request(method, url, body) {
  let response;
  try {
    response = await fetch(url, {
      method,
      headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("Could not reach the API — is the backend running?", 0);
  }
  return handleResponse(response);
}

export async function apiGet(baseUrl, path, params = {}) {
  const url = new URL(`${baseUrl}${path}`);
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      url.searchParams.set(key, value);
    }
  }
  return request("GET", url);
}

export function apiPost(baseUrl, path, body) {
  return request("POST", `${baseUrl}${path}`, body);
}

export function apiPatch(baseUrl, path, body) {
  return request("PATCH", `${baseUrl}${path}`, body);
}

export function apiDelete(baseUrl, path) {
  return request("DELETE", `${baseUrl}${path}`);
}
