import { useState } from "react";
import { Navigate, useParams } from "react-router-dom";
import { getResourceConfig } from "../../models/resources";
import { useResourceList } from "../../controllers/useResourceList";
import { useResourceMutations } from "../../controllers/useResourceMutations";
import FilterBar from "../components/FilterBar";
import DataTable from "../components/DataTable";
import Pagination from "../components/Pagination";
import ResourceForm from "../components/ResourceForm";

const PAGE_SIZE = 20;

export default function ResourcePage() {
  const { resourceKey } = useParams();
  const resource = getResourceConfig(resourceKey);
  const [filters, setFilters] = useState({});
  const [skip, setSkip] = useState(0);
  const [formMode, setFormMode] = useState(null); // null | "create" | { mode: "edit", row }

  const queryParams = { ...filters, skip, limit: PAGE_SIZE };
  const { page, loading, error, refetch } = useResourceList(resource, queryParams);
  const mutations = useResourceMutations(resource);

  if (!resource) return <Navigate to="/" replace />;

  const mutable = resource.mutable;

  function handleFilterChange(key, value) {
    setSkip(0);
    setFilters((prev) => ({ ...prev, [key]: value }));
  }

  function handleReset() {
    setSkip(0);
    setFilters({});
  }

  async function handleFormSubmit(values) {
    if (formMode === "create") {
      await mutations.create(values);
    } else {
      await mutations.update(formMode.row[mutable.idField], values);
    }
    setFormMode(null);
    refetch();
  }

  async function handleDelete(row) {
    const id = row[mutable.idField];
    if (!window.confirm(`Delete ${resource.label.replace(/s$/, "")} "${id}"?`)) return;
    try {
      await mutations.remove(id);
      refetch();
    } catch {
      // mutations.error already holds the message (e.g. a 409 from rows that
      // still reference this one) — surfaced below via the banner on refetch.
    }
  }

  return (
    <div className="resource-page">
      <div className="resource-page-header">
        <h1>{resource.label}</h1>
        <div className="resource-page-header-actions">
          {mutable && (
            <button type="button" className="btn-primary" onClick={() => setFormMode("create")}>
              + New
            </button>
          )}
          <button type="button" className="btn-secondary" onClick={refetch}>
            Refresh
          </button>
        </div>
      </div>

      <FilterBar filters={resource.filters} values={filters} onChange={handleFilterChange} onReset={handleReset} />

      {error && <p className="error-banner">{error}</p>}
      {mutations.error && <p className="error-banner">{mutations.error}</p>}
      {loading && !page && <p className="loading-state">Loading…</p>}

      {page && (
        <>
          <DataTable
            columns={resource.columns}
            rows={page.items}
            onEdit={mutable ? (row) => setFormMode({ mode: "edit", row }) : undefined}
            onDelete={mutable ? handleDelete : undefined}
          />
          <Pagination
            skip={page.skip}
            limit={page.limit}
            total={page.total}
            onPrev={() => setSkip((prev) => Math.max(0, prev - PAGE_SIZE))}
            onNext={() => setSkip((prev) => prev + PAGE_SIZE)}
          />
        </>
      )}

      {mutable && formMode && (
        <ResourceForm
          title={formMode === "create" ? `New ${resource.label}` : `Edit ${resource.label}`}
          fields={formMode === "create" ? mutable.createFields : mutable.editFields}
          initialValues={formMode === "create" ? null : formMode.row}
          saving={mutations.saving}
          error={mutations.error}
          onSubmit={handleFormSubmit}
          onCancel={() => setFormMode(null)}
        />
      )}
    </div>
  );
}
