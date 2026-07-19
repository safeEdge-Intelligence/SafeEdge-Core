import { API_BASE_URL, apiPost } from "./apiClient";

export function predictZoneRisk(zoneId) {
  return apiPost(API_BASE_URL, `/ai/predict/${encodeURIComponent(zoneId)}`);
}
