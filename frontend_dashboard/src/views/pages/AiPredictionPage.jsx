import { getResourceConfig } from "../../models/resources";
import { useResourceList } from "../../controllers/useResourceList";
import { useAllZonePredictions } from "../../controllers/useAllZonePredictions";
import StatusPill from "../components/StatusPill";

const zonesResource = getResourceConfig("zones");
const POLL_INTERVAL_MS = 5000;

export default function AiPredictionPage() {
  const { page: zonesPage } = useResourceList(zonesResource, { limit: 100 });
  const zones = zonesPage?.items ?? [];
  const zoneIds = zones.map((zone) => zone.zone_id);
  const predictions = useAllZonePredictions(zoneIds, POLL_INTERVAL_MS);

  return (
    <div className="ai-prediction-page">
      <h1>AI Risk Prediction</h1>
      <p className="home-subtitle">
        Runs the rule-based AI engine (app/ai_engine/) against every zone's recent sensor readings, CCTV events,
        worker presence, active alarms, and maintenance activity — auto-refreshing every {POLL_INTERVAL_MS / 1000}{" "}
        seconds. A separate scoring system from the compound-risk formula used elsewhere in this dashboard.
      </p>

      <div className="ai-card-grid">
        {zones.map((zone) => (
          <ZoneCard key={zone.zone_id} zone={zone} entry={predictions[zone.zone_id]} />
        ))}
      </div>
    </div>
  );
}

function ZoneCard({ zone, entry }) {
  const prediction = entry?.result?.prediction;
  const isLoading = !entry;

  return (
    <div className={`ai-zone-card${prediction ? ` ai-zone-card-${prediction.risk_level.toLowerCase()}` : ""}`}>
      <div className="ai-zone-card-header">
        <div>
          <div className="ai-zone-card-name">{zone.zone_id}</div>
          <div className="ai-result-meta">{zone.zone_name}</div>
        </div>
        {prediction && (
          <div className="ai-result-score">
            <div className="ai-zone-card-score">{prediction.risk_score}</div>
            <StatusPill value={prediction.risk_level} />
          </div>
        )}
      </div>

      {isLoading && <p className="loading-state">Loading…</p>}
      {entry?.error && !prediction && <p className="error-banner">{entry.error}</p>}

      {prediction && (
        <>
          <AlarmFlag alarm={prediction.alarm} />
          <MailStatus riskLevel={prediction.risk_level} sent={entry.result.email_alert_sent} />

          {prediction.reasons.length > 0 && (
            <ul className="ai-result-list ai-zone-card-reasons">
              {prediction.reasons.map((reason, index) => (
                <li key={index}>{reason}</li>
              ))}
            </ul>
          )}

          <div className="ai-zone-card-updated">Updated {new Date(entry.updatedAt).toLocaleTimeString()}</div>
        </>
      )}
    </div>
  );
}

function AlarmFlag({ alarm }) {
  return (
    <p className={`alarm-flag ${alarm ? "alarm-flag-on" : "alarm-flag-off"}`}>
      {alarm ? "🚨 Alarm: true" : "Alarm: false"}
    </p>
  );
}

function MailStatus({ riskLevel, sent }) {
  if (riskLevel !== "CRITICAL") return null;
  if (sent) {
    return <p className="mail-status mail-status-ok">✓ CRITICAL alert email sent.</p>;
  }
  return (
    <p className="mail-status mail-status-warn">
      CRITICAL, but no alert email sent (SMTP not configured, on cooldown, or the send failed — check the backend
      log).
    </p>
  );
}
