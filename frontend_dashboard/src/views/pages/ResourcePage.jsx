import { useState } from "react";
import { Navigate, useParams } from "react-router-dom";
import { getResourceConfig } from "../../models/resources";
import { useResourceList } from "../../controllers/useResourceList";
import FilterBar from "../components/FilterBar";
import DataTable from "../components/DataTable";
import Pagination from "../components/Pagination";

const PAGE_SIZE = 20;

export default function ResourcePage() {
  const { resourceKey } = useParams();
  const resource = getResourceConfig(resourceKey);
  const [filters, setFilters] = useState({});
  const [skip, setSkip] = useState(0);

  const queryParams = { ...filters, skip, limit: PAGE_SIZE };
  const { page, loading, error, refetch } = useResourceList(resource, queryParams);

  if (!resource) return <Navigate to="/" replace />;

  function handleFilterChange(key, value) {
    setSkip(0);
    setFilters((prev) => ({ ...prev, [key]: value }));
  }

  function handleReset() {
    setSkip(0);
    setFilters({});
  }

  return (
    <div className="resource-page">
      <div className="resource-page-header">
        <h1>{resource.label}</h1>
        <button type="button" className="btn-secondary" onClick={refetch}>
          Refresh
        </button>
      </div>

      <FilterBar filters={resource.filters} values={filters} onChange={handleFilterChange} onReset={handleReset} />

      {error && <p className="error-banner">{error}</p>}
      {loading && !page && <p className="loading-state">Loading…</p>}

      {page && (
        <>
          <DataTable columns={resource.columns} rows={page.items} />
          <Pagination
            skip={page.skip}
            limit={page.limit}
            total={page.total}
            onPrev={() => setSkip((prev) => Math.max(0, prev - PAGE_SIZE))}
            onNext={() => setSkip((prev) => prev + PAGE_SIZE)}
          />
        </>
      )}
    </div>
  );
}
