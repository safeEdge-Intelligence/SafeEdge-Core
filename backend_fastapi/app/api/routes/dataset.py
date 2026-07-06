"""Aggregate endpoint: the entire dataset (all 17 tables) in one response.

This exists for AI/agent consumption — an orchestrator that needs the whole
plant picture in one call — not for UI paging. The per-resource endpoints in
core.py/extended.py/scada.py remain the right choice for browsing.
"""

from fastapi import APIRouter, Query

from app.api.deps import SessionDep
from app.models import (
    ActuatorState,
    CctvEvent,
    CompoundRiskEvent,
    IncidentReport,
    IotSensor,
    MaintenanceRecord,
    NearMissReport,
    OtNetworkLog,
    PlcAlarmEvent,
    RagMatch,
    ScadaTagReading,
    SensorReading,
    ShiftLog,
    Worker,
    WorkerLocation,
    WorkPermit,
    Zone,
)
from app.repositories.base import SQLAlchemyRepository
from app.schemas.dataset import DatasetOut

router = APIRouter(tags=["Dataset"])

# (result key, model, sort column, column to scope by ?zone_id=).
# rag_match has no zone_id of its own (it hangs off risk_event_id), so it
# isn't scoped by the zone filter — it's returned in full every time.
_TABLES = [
    ("zones", Zone, "zone_id", "zone_id"),
    ("permits", WorkPermit, "valid_from", "zone_id"),
    ("sensor_readings", SensorReading, "recorded_at", "zone_id"),
    ("maintenance_records", MaintenanceRecord, "recorded_at", "zone_id"),
    ("risk_events", CompoundRiskEvent, "detected_at", "zone_id"),
    ("rag_matches", RagMatch, "match_id", None),
    ("workers", Worker, "worker_id", "assigned_zone_id"),
    ("worker_locations", WorkerLocation, "recorded_at", "zone_id"),
    ("cctv_events", CctvEvent, "recorded_at", "zone_id"),
    ("shift_logs", ShiftLog, "shift_start", "zone_id"),
    ("near_miss_reports", NearMissReport, "reported_at", "zone_id"),
    ("incident_reports", IncidentReport, "occurred_at", "zone_id"),
    ("iot_sensors", IotSensor, "sensor_id", "zone_id"),
    ("scada_readings", ScadaTagReading, "recorded_at", "zone_id"),
    ("actuator_states", ActuatorState, "changed_at", "zone_id"),
    ("plc_alarms", PlcAlarmEvent, "raised_at", "zone_id"),
    ("network_logs", OtNetworkLog, "recorded_at", "zone_id"),
]

MAX_ROWS_PER_TABLE = 50_000  # safety ceiling, well above any table's current row count

_repositories = [
    (key, SQLAlchemyRepository(model, order_by=order_by), zone_field) for key, model, order_by, zone_field in _TABLES
]


@router.get(
    "/dataset/all",
    response_model=DatasetOut,
    summary="Fetch every table in one payload (for LLM/agent context ingestion)",
)
async def get_full_dataset(
    session: SessionDep,
    zone_id: str | None = Query(None, description="Scope every zone-scoped table to one zone"),
) -> DatasetOut:
    results = {}
    # Sequential, not gather()'d: a single AsyncSession isn't safe to use
    # from concurrent coroutines, and this request-scoped session is shared
    # across every table fetch below.
    for key, repository, zone_field in _repositories:
        filters = {zone_field: zone_id} if zone_field else {}
        results[key] = await repository.list(session, skip=0, limit=MAX_ROWS_PER_TABLE, filters=filters, time_range=None)
    return DatasetOut(**results)
