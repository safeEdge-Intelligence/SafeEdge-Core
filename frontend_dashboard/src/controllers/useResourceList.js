import { useCallback, useEffect, useState } from "react";
import { fetchResourceList } from "../models/resources";

// Controller: orchestrates fetching one page of a resource and exposes the
// load/loading/error state a view needs — no fetch() and no rendering here.
// resourceConfig may be null (e.g. an unknown route param); callers get a
// stable "not loading, nothing to show" state instead of having to guard
// the hook call itself, which would violate the rules of hooks.
export function useResourceList(resourceConfig, queryParams) {
  const [state, setState] = useState({ page: null, loading: Boolean(resourceConfig), error: null });
  const paramsKey = JSON.stringify(queryParams);

  const load = useCallback(() => {
    if (!resourceConfig) {
      setState({ page: null, loading: false, error: null });
      return () => {};
    }

    let cancelled = false;
    setState((prev) => ({ ...prev, loading: true, error: null }));

    fetchResourceList(resourceConfig, queryParams)
      .then((page) => {
        if (!cancelled) setState({ page, loading: false, error: null });
      })
      .catch((err) => {
        if (!cancelled) setState({ page: null, loading: false, error: err.message ?? "Failed to load" });
      });

    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resourceConfig?.path, paramsKey]);

  useEffect(() => load(), [load]);

  return { ...state, refetch: load };
}
