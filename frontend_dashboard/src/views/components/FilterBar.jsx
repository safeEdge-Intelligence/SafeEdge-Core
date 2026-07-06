export default function FilterBar({ filters, values, onChange, onReset }) {
  if (filters.length === 0) return null;

  return (
    <div className="filter-bar">
      {filters.map((filter) => (
        <label key={filter.key} className="filter-field">
          <span>{filter.label}</span>
          {filter.type === "bool" ? (
            <select
              value={values[filter.key] ?? ""}
              onChange={(event) => onChange(filter.key, event.target.value)}
            >
              <option value="">Any</option>
              <option value="true">Yes</option>
              <option value="false">No</option>
            </select>
          ) : (
            <input
              type={filter.type === "date" ? "datetime-local" : "text"}
              value={values[filter.key] ?? ""}
              onChange={(event) => onChange(filter.key, event.target.value)}
            />
          )}
        </label>
      ))}
      <button type="button" className="btn-secondary" onClick={onReset}>
        Clear filters
      </button>
    </div>
  );
}
