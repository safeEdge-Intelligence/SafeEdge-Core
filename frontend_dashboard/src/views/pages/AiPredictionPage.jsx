import { useState } from "react";
import { getResourceConfig } from "../../models/resources";
import { useResourceList } from "../../controllers/useResourceList";
import { useAiPrediction } from "../../controllers/useAiPrediction";
import StatusPill from "../components/StatusPill";

const zonesResource = getResourceConfig("zones");

export default function AiPredictionPage() {
  const { page: zonesPage } = useResourceList(zonesResource, { limit: 100 });
  const [zoneId, setZoneId] = useState("");
  const { predict, result, loading, error } = useAiPrediction();

  function handleSubmit(event) {
    event.preventDefault();
    if (zoneId) predict(zoneId);
  }

  const prediction = result?.prediction;

  return (
    <div className="ai-prediction-page">
      <h1>AI Risk Prediction</h1>
      <p className="home-subtitle">
        Runs the rule-based AI engine (app/ai_engine/) against a zone's recent sensor readings, CCTV events, worker
        presence, active alarms, and maintenance activity — a separate scoring system from the compound-risk formula
        used elsewhere in this dashboard.
      </p>

      <form className="ai-predict-form" onSubmit={handleSubmit}>
        <label className="form-field">
          <span>Zone</span>
          <select value={zoneId} onChange={(event) => setZoneId(event.target.value)} required>
            <option value="" disabled>
              Select a zone…
            </option>
            {(zonesPage?.items ?? []).map((zone) => (
              <option key={zone.zone_id} value={zone.zone_id}>
                {zone.zone_id} — {zone.zone_name}
              </option>
            ))}
          </select>
        </label>
        <button type="submit" className="btn-primary" disabled={loading || !zoneId}>
          {loading ? "Running…" : "Run Prediction"}
        </button>
      </form>

      {error && <p className="error-banner">{error}</p>}

      {prediction && (
        <div className="ai-result-card">
          <div className="ai-result-header">
            <div>
              <div className="ai-result-zone">{prediction.zone}</div>
              <div className="ai-result-meta">
                {result.engine} v{result.version} · {new Date(result.generated_at).toLocaleString()}
              </div>
            </div>
            <div className="ai-result-score">
              <div className="ai-result-score-value">{prediction.risk_score}</div>
              <StatusPill value={prediction.risk_level} />
            </div>
          </div>

          <MailStatus riskLevel={prediction.risk_level} sent={result.email_alert_sent} />

          <div className="ai-result-columns">
            <div>
              <h3>Reasons</h3>
              {prediction.reasons.length === 0 ? (
                <p className="cell-empty">No contributing factors detected.</p>
              ) : (
                <ul className="ai-result-list">
                  {prediction.reasons.map((reason, index) => (
                    <li key={index}>{reason}</li>
                  ))}
                </ul>
              )}
            </div>
            <div>
              <h3>Recommendations</h3>
              <ul className="ai-result-list">
                {prediction.recommendations.map((recommendation, index) => (
                  <li key={index}>{recommendation}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function MailStatus({ riskLevel, sent }) {
  if (riskLevel !== "CRITICAL") {
    return <p className="mail-status mail-status-neutral">No alert email needed — risk level is {riskLevel}.</p>;
  }
  if (sent) {
    return <p className="mail-status mail-status-ok">✓ CRITICAL alert email sent.</p>;
  }
  return (
    <p className="mail-status mail-status-warn">
      CRITICAL, but no alert email was sent — SMTP isn't configured (see backend_fastapi/.env) or the send failed;
      check the backend log.
    </p>
  );
}
