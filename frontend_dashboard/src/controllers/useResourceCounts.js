import { useEffect, useState } from "react";
import { RESOURCES, fetchResourceList } from "../models/resources";

// Controller: fetches the row `total` for every registered resource (limit=1
// so the payload stays tiny) to drive the home page overview cards.
export function useResourceCounts() {
  const [counts, setCounts] = useState({});

  useEffect(() => {
    let cancelled = false;

    RESOURCES.forEach((resource) => {
      fetchResourceList(resource, { limit: 1 })
        .then((page) => {
          if (!cancelled) setCounts((prev) => ({ ...prev, [resource.key]: { total: page.total, error: null } }));
        })
        .catch((err) => {
          if (!cancelled) setCounts((prev) => ({ ...prev, [resource.key]: { total: null, error: err.message } }));
        });
    });

    return () => {
      cancelled = true;
    };
  }, []);

  return counts;
}
