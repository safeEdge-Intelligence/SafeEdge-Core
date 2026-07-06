import { apiGet, ROOT_URL } from "./apiClient";

export function fetchLiveness() {
  return apiGet(ROOT_URL, "/health");
}

export function fetchReadiness() {
  return apiGet(ROOT_URL, "/health/db");
}
