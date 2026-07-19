import { useEffect, useState } from "react";
import { predictZoneRisk } from "../models/aiModel";

// Controller: polls the prediction endpoint for every given zone on an
// interval and keeps the latest result/loading/error per zone. Runs all
// zones in parallel each tick rather than waiting on each other.
export function useAllZonePredictions(zoneIds, intervalMs = 5000) {
  const [predictions, setPredictions] = useState({});
  const zoneIdsKey = JSON.stringify(zoneIds);

  useEffect(() => {
    if (zoneIds.length === 0) return undefined;
    let cancelled = false;

    async function pollOnce() {
      await Promise.all(
        zoneIds.map(async (zoneId) => {
          try {
            const result = await predictZoneRisk(zoneId);
            if (!cancelled) {
              setPredictions((prev) => ({ ...prev, [zoneId]: { result, error: null, updatedAt: Date.now() } }));
            }
          } catch (err) {
            if (!cancelled) {
              setPredictions((prev) => ({
                ...prev,
                [zoneId]: { result: prev[zoneId]?.result ?? null, error: err.message ?? "Prediction failed", updatedAt: Date.now() },
              }));
            }
          }
        }),
      );
    }

    pollOnce();
    const id = setInterval(pollOnce, intervalMs);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [zoneIdsKey, intervalMs]);

  return predictions;
}
