import { useCallback, useState } from "react";
import { predictZoneRisk } from "../models/aiModel";

// Controller: runs a prediction for a zone and exposes the result/loading/
// error state a view needs. No fetch() and no rendering here.
export function useAiPrediction() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const predict = useCallback(async (zoneId) => {
    setLoading(true);
    setError(null);
    try {
      const response = await predictZoneRisk(zoneId);
      setResult(response);
    } catch (err) {
      setResult(null);
      setError(err.message ?? "Prediction failed");
    } finally {
      setLoading(false);
    }
  }, []);

  return { predict, result, loading, error };
}
