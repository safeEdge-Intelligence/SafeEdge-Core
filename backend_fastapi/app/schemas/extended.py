from datetime import datetime

from pydantic import BaseModel, ConfigDict


class WorkerCreate(BaseModel):
    worker_id: str
    full_name: str
    role: str
    assigned_zone_id: str | None = None
    ppe_required: str = "Helmet,Vest,Goggles"


class WorkerUpdate(BaseModel):
    """All fields optional: PATCH semantics. worker_id (the primary key) is
    intentionally not updatable here."""

    full_name: str | None = None
    role: str | None = None
    assigned_zone_id: str | None = None
    ppe_required: str | None = None


class WorkerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: str
    full_name: str
    role: str
    assigned_zone_id: str | None = None
    ppe_required: str


class WorkerLocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    worker_id: str
    zone_id: str
    pos_x: float
    pos_y: float
    recorded_at: datetime


class CctvEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: int
    camera_id: str
    zone_id: str
    event_type: str
    confidence: float
    recorded_at: datetime
    details: str | None = None


class ShiftLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    shift_log_id: int
    zone_id: str
    operator_name: str
    shift_start: datetime
    shift_end: datetime
    equipment_status: str
    safety_observations: str | None = None
    handover_notes: str | None = None


class NearMissReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    report_id: int
    zone_id: str
    reported_by: str
    reported_at: datetime
    category: str
    description: str
    severity: str


class IncidentReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    incident_id: int
    zone_id: str | None = None
    occurred_at: datetime
    title: str
    description: str
    root_cause: str
    regulatory_ref: str | None = None
    severity: str


class WorkerLocationCreate(BaseModel):
    worker_id: str
    zone_id: str
    pos_x: float
    pos_y: float
    recorded_at: datetime


class CctvEventCreate(BaseModel):
    camera_id: str
    zone_id: str
    event_type: str
    confidence: float
    recorded_at: datetime
    details: str | None = None

