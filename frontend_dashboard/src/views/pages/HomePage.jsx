import { Link } from "react-router-dom";
import { RESOURCES } from "../../models/resources";
import { useResourceCounts } from "../../controllers/useResourceCounts";

const SECTIONS = ["Core", "Extended", "SCADA"];

export default function HomePage() {
  const counts = useResourceCounts();

  return (
    <div className="home-page">
      <h1>SafeEdge Data Explorer</h1>
      <p className="home-subtitle">
        Live read-only view over every table in the plant dataset — telemetry, permits, maintenance, compound risk
        events, workers, CCTV, and SCADA/IoT.
      </p>

      {SECTIONS.map((section) => (
        <section key={section} className="home-section">
          <h2>{section}</h2>
          <div className="card-grid">
            {RESOURCES.filter((resource) => resource.section === section).map((resource) => {
              const count = counts[resource.key];
              return (
                <Link key={resource.key} to={`/resources/${resource.key}`} className="resource-card">
                  <div className="resource-card-label">{resource.label}</div>
                  <div className="resource-card-count">
                    {count === undefined ? "…" : count.error ? "error" : count.total}
                  </div>
                </Link>
              );
            })}
          </div>
        </section>
      ))}
    </div>
  );
}
