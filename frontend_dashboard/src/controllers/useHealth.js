import { useEffect, useState } from "react";
import { fetchLiveness, fetchReadiness } from "../models/healthModel";

const POLL_INTERVAL_MS = 15000;

// Controller: polls both health probes and reduces them to one status a
// view can render as a badge, without knowing about fetch or intervals.
export function useHealth() {
  const [health, setHealth] = useState({ api: "checking", db: "checking" });

  useEffect(() => {
    let cancelled = false;

    async function check() {
      const [liveness, readiness] = await Promise.all([
        fetchLiveness().catch(() => null),
        fetchReadiness().catch(() => null),
      ]);
      if (cancelled) return;
      setHealth({
        api: liveness?.status ?? "down",
        db: readiness?.status ?? "down",
      });
    }

    check();
    const id = setInterval(check, POLL_INTERVAL_MS);
    return () => {
      cancelled = true;
      clearInterval(id);
    };
  }, []);

  return health;
}
