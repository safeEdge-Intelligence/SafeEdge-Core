import StatusPill from "./StatusPill";

const PILL_COLUMNS = new Set(["decision", "severity", "status", "quality", "state", "acknowledged", "flagged_anomalous"]);

function formatCell(column, value) {
  if (PILL_COLUMNS.has(column)) return <StatusPill value={value} />;
  if (value === null || value === undefined || value === "") return <span className="cell-empty">—</span>;
  if (typeof value === "boolean") return value ? "Yes" : "No";
  return String(value);
}

export default function DataTable({ columns, rows, idField }) {
  if (rows.length === 0) {
    return <p className="empty-state">No rows match the current filters.</p>;
  }

  return (
    <div className="table-scroll">
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column}>{column.replaceAll("_", " ")}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={idField ? row[idField] : index}>
              {columns.map((column) => (
                <td key={column}>{formatCell(column, row[column])}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
