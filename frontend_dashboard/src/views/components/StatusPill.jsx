const HIGH_RISK = new Set(["CRITICAL", "FATAL", "HIGH", "DOWN", "BAD", "FAULT", "TRUE"]);
const MEDIUM_RISK = new Set(["WARNING", "MAJOR", "MEDIUM", "SUSPENDED", "UNCERTAIN"]);
const LOW_RISK = new Set(["MONITOR", "MINOR", "LOW", "GOOD", "ACTIVE", "OK", "CLOSED", "FALSE"]);

function riskLevel(value) {
  const normalized = String(value).toUpperCase();
  if (HIGH_RISK.has(normalized)) return "high";
  if (MEDIUM_RISK.has(normalized)) return "medium";
  if (LOW_RISK.has(normalized)) return "low";
  return "neutral";
}

export default function StatusPill({ value }) {
  if (value === null || value === undefined || value === "") return <span className="cell-empty">—</span>;
  return <span className={`pill pill-${riskLevel(value)}`}>{String(value)}</span>;
}
