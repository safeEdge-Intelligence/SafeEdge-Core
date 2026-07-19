"""AI risk-prediction endpoint.

Fetches a zone's recent context from Postgres, hands it to AIInferenceService
(app/services/ai_service.py -> app/ai_engine/), and returns the prediction.

This is the separate 0-100 point-weighted rule engine, NOT the Weighted
Contextual Scoring Model behind /risk-events -- see CLAUDE.md's "two
independent risk-scoring systems" section. Do not conflate them.
"""

import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select

from app.api.deps import SessionDep
from app.core.email_alert import send_critical_alert
from app.models import CctvEvent, CompoundRiskEvent, MaintenanceRecord, PlcAlarmEvent, SensorReading, WorkerLocation, Zone
from app.schemas.ai import AIPredictResponse
from app.services.ai_service import AIInferenceService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI"])

_ai_inference_service = AIInferenceService()

RECENT_SENSOR_READINGS = 20
RECENT_CCTV_EVENTS = 20

# The frontend polls this endpoint every few seconds for every zone (for the
# live auto-refreshing dashboard). Without these, a zone sitting at CRITICAL
# would re-email on every single poll and flood compound_risk_event with a
# near-duplicate row every few seconds, forever. In-memory + per-process is
# fine here: one backend instance, and losing this state on restart just
# means one extra alert/row, not a correctness problem.
EMAIL_COOLDOWN = timedelta(minutes=5)
HISTORY_COOLDOWN = timedelta(seconds=30)
_last_email_sent_at: dict[str, datetime] = {}
_last_history_written_at: dict[str, datetime] = {}


def _cooldown_elapsed(tracker: dict[str, datetime], zone_id: str, cooldown: timedelta) -> bool:
    last = tracker.get(zone_id)
    return last is None or (datetime.now(timezone.utc) - last) >= cooldown


@router.get("/health")
async def health():
    return {
        "engine": "SafeEdge AI Engine",
        "status": "running",
        "version": "1.0.0",
    }


@router.post(
    "/predict/{zone_id}",
    response_model=AIPredictResponse,
    summary="Run the rule-based AI engine against a zone's recent context",
)
async def predict(zone_id: str, session: SessionDep):
    zone = await session.get(Zone, zone_id)
    if zone is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zone '{zone_id}' not found")

    sensors = (
        await session.execute(
            select(SensorReading)
            .where(SensorReading.zone_id == zone_id)
            .order_by(SensorReading.recorded_at.desc())
            .limit(RECENT_SENSOR_READINGS)
        )
    ).scalars().all()

    cctv = (
        await session.execute(
            select(CctvEvent)
            .where(CctvEvent.zone_id == zone_id)
            .order_by(CctvEvent.recorded_at.desc())
            .limit(RECENT_CCTV_EVENTS)
        )
    ).scalars().all()

    # "Workers currently in this zone" = the most recent location-ping
    # timestamp for the zone, not its entire location history -- otherwise
    # every historical ping would count as if that worker were still there.
    latest_ping = await session.scalar(
        select(func.max(WorkerLocation.recorded_at)).where(WorkerLocation.zone_id == zone_id)
    )
    workers = []
    if latest_ping is not None:
        # worker_location.recorded_at is TIMESTAMPTZ in Postgres, but the ORM
        # column is declared as a bare `Mapped[datetime]` (naive) -- asyncpg
        # hands back a tz-aware value from func.max(), which then can't be
        # bound as a parameter against a column SQLAlchemy thinks is naive.
        # Strip it before reusing it in the query below.
        latest_ping = latest_ping.replace(tzinfo=None)
        workers = (
            await session.execute(
                select(WorkerLocation).where(
                    WorkerLocation.zone_id == zone_id, WorkerLocation.recorded_at == latest_ping
                )
            )
        ).scalars().all()

    # Only unresolved alarms -- one that already cleared last week shouldn't
    # keep contributing to today's score.
    alarms = (
        await session.execute(
            select(PlcAlarmEvent).where(PlcAlarmEvent.zone_id == zone_id, PlcAlarmEvent.cleared_at.is_(None))
        )
    ).scalars().all()

    maintenance = (
        await session.execute(select(MaintenanceRecord).where(MaintenanceRecord.zone_id == zone_id))
    ).scalars().all()

    logger.info(
        "AI predict context for zone %s: %d sensor readings, %d cctv events, %d workers present, "
        "%d unresolved alarms, %d maintenance records",
        zone_id, len(sensors), len(cctv), len(workers), len(alarms), len(maintenance),
    )

    result = await _ai_inference_service.predict(
        zone=zone,
        sensors=sensors,
        cctv=cctv,
        workers=workers,
        alarms=alarms,
        maintenance=maintenance,
    )
    prediction = result["prediction"]
    # ai_engine (app/ai_engine/risk_engine.py) only returns risk_score/risk_level
    # -- this alarm flag is computed here, not in ai_engine, to keep that module
    # untouched. HIGH and CRITICAL are both alarm-worthy; MEDIUM/LOW are not.
    prediction["alarm"] = prediction["risk_level"] in ("CRITICAL", "HIGH")
    if prediction["alarm"]:
        logger.warning("ALARM RINGING for zone %s (risk_level=%s)", zone_id, prediction["risk_level"])
    else:
        logger.info("No alarm for zone %s (risk_level=%s)", zone_id, prediction["risk_level"])

    logger.info(
        "AI prediction for zone %s: risk_score=%s risk_level=%s reasons=%s",
        zone_id, prediction["risk_score"], prediction["risk_level"], prediction["reasons"],
    )

    if _cooldown_elapsed(_last_history_written_at, zone_id, HISTORY_COOLDOWN):
        _record_as_risk_event(session, zone_id, prediction)
        await session.commit()
        _last_history_written_at[zone_id] = datetime.now(timezone.utc)

    email_alert_sent = False
    if prediction["risk_level"] == "CRITICAL":
        if _cooldown_elapsed(_last_email_sent_at, zone_id, EMAIL_COOLDOWN):
            email_alert_sent = await send_critical_alert(zone_id, prediction, result["generated_at"])
            if email_alert_sent:
                _last_email_sent_at[zone_id] = datetime.now(timezone.utc)
        else:
            logger.info("AI prediction for zone %s is CRITICAL but alert email is on cooldown -- skipping resend", zone_id)
    else:
        logger.info("AI prediction for zone %s is %s -- no alert email needed", zone_id, prediction["risk_level"])

    result["email_alert_sent"] = email_alert_sent
    return result


def _record_as_risk_event(session, zone_id: str, prediction: dict) -> None:
    """Best-effort history trail: reuses compound_risk_event so the existing
    /risk-events endpoint and frontend page can show ai_engine predictions
    too, without a schema change.

    The mapping is necessarily lossy: a_score/b_multiplier/c_floor don't have
    a real meaning for a point-scored engine, so a_score and risk_score both
    hold the same 0-1 normalized value, b_multiplier=1.0 and c_floor=0.0 are
    neutral placeholders (a_score * 1.0 + 0.0 == risk_score, so the row is at
    least internally consistent with the formula's own shape), and `decision`
    is recomputed from that normalized score using the SAME >=0.80/>=0.50
    thresholds the formula-based rows use -- not a hand mapping of
    risk_level's CRITICAL/HIGH/MEDIUM/LOW vocabulary -- so every row in this
    table stays comparable no matter which engine produced it. reasons/
    recommendations aren't persisted anywhere: there's no column for them.
    """
    normalized_score = round(min(1.0, max(0.0, prediction["risk_score"] / 100.0)), 4)
    decision = "CRITICAL" if normalized_score >= 0.80 else "WARNING" if normalized_score >= 0.50 else "MONITOR"
    session.add(
        CompoundRiskEvent(
            zone_id=zone_id,
            permit_id=None,
            a_score=normalized_score,
            b_multiplier=1.0,
            c_floor=0.0,
            risk_score=normalized_score,
            decision=decision,
            # Same naive-vs-aware ORM quirk as the worker_location query above.
            detected_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
    )
