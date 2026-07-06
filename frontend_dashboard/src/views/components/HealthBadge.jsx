import { useHealth } from "../../controllers/useHealth";

function Dot({ status }) {
  const className = status === "ok" ? "dot dot-ok" : status === "checking" ? "dot dot-checking" : "dot dot-down";
  return <span className={className} />;
}

export default function HealthBadge() {
  const health = useHealth();

  return (
    <div className="health-badge" title="Backend liveness / database readiness">
      <span className="health-item">
        <Dot status={health.api} /> API
      </span>
      <span className="health-item">
        <Dot status={health.db} /> DB
      </span>
    </div>
  );
}
