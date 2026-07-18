import StatusPill from "./StatusPill";

const PILL_COLUMNS = new Set(["decision", "severity", "status", "quality", "state", "acknowledged", "flagged_anomalous"]);

function formatCell(column, value) {
  if (PILL_COLUMNS.has(column)) return <StatusPill value={value} />;
  if (value === null || value === undefined || value === "") return <span className="cell-empty">—</span>;
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return String(value);
}

// onEdit/onDelete are optional — only resources with a `mutable` config pass
// them (see ResourcePage), so the 15 read-only resources render exactly as
// before with no actions column.
export default function DataTable({ columns, rows, idField, onEdit, onDelete }) {
  if (rows.length === 0) {
    return <p className="empty-state">No rows match the current filters.</p>;
  }

  const showActions = Boolean(onEdit || onDelete);

  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column}>{column.replaceAll("_", " ")}</th>
            ))}
            {showActions && <th>actions</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={idField ? row[idField] : index}>
              {columns.map((column) => (
                <td key={column}>{formatCell(column, row[column])}</td>
              ))}
              {showActions && (
                <td className="row-actions">
                  {onEdit && (
                    <button type="button" className="btn-link" onClick={() => onEdit(row)}>
                      Edit
                    </button>
                  )}
                  {onDelete && (
                    <button type="button" className="btn-link btn-link-danger" onClick={() => onDelete(row)}>
                      Delete
                    </button>
                  )}
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
