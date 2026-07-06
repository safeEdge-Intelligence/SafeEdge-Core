from pydantic import BaseModel, ConfigDict

from app.schemas.core import (
    CompoundRiskEventOut,
    MaintenanceRecordOut,
    RagMatchOut,
    SensorReadingOut,
    WorkPermitOut,
    ZoneOut,
)
from app.schemas.extended import (
    CctvEventOut,
    IncidentReportOut,
    NearMissReportOut,
    ShiftLogOut,
    WorkerLocationOut,
    WorkerOut,
)
from app.schemas.scada import (
    ActuatorStateOut,
    IotSensorOut,
    OtNetworkLogOut,
    PlcAlarmEventOut,
    ScadaTagReadingOut,
)


class DatasetOut(BaseModel):
    """Full-dataset snapshot: every table, unpaginated (capped at a safety
    ceiling), shaped for one-shot ingestion into an LLM/agent's context
    rather than for UI paging.
    """

    model_config = ConfigDict(from_attributes=True)

    zones: list[ZoneOut]
    permits: list[WorkPermitOut]
    sensor_readings: list[SensorReadingOut]
    maintenance_records: list[MaintenanceRecordOut]
    risk_events: list[CompoundRiskEventOut]
    rag_matches: list[RagMatchOut]
    workers: list[WorkerOut]
    worker_locations: list[WorkerLocationOut]
    cctv_events: list[CctvEventOut]
    shift_logs: list[ShiftLogOut]
    near_miss_reports: list[NearMissReportOut]
    incident_reports: list[IncidentReportOut]
    iot_sensors: list[IotSensorOut]
    scada_readings: list[ScadaTagReadingOut]
    actuator_states: list[ActuatorStateOut]
    plc_alarms: list[PlcAlarmEventOut]
    network_logs: list[OtNetworkLogOut]
