from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ZoneCreate(BaseModel):
    zone_id: str
    zone_name: str
    description: str | None = None


class ZoneUpdate(BaseModel):
    """All fields optional: PATCH semantics, only supplied fields change. zone_id
    (the primary key) is intentionally not updatable here."""

    zone_name: str | None = None
    description: str | None = None


class ZoneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    zone_id: str
    zone_name: str
    description: str | None = None


class WorkPermitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    permit_id: int
    zone_id: str
    permit_type: str
    status: str
    issued_to: str | None = None
    valid_from: datetime
    valid_until: datetime
    hazard_multiplier: float
    baseline_risk: float


class SensorReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sensor_id: str
    zone_id: str
    metric: str
    value: float
    status: str | None = None
    recorded_at: datetime


class MaintenanceRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    maintenance_id: int
    zone_id: str
    sensor_id: str | None = None
    performed_by: str
    action: str
    outcome: str | None = None
    recorded_at: datetime


class CompoundRiskEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_id: int
    zone_id: str
    permit_id: int | None = None
    a_score: float
    b_multiplier: float
    c_floor: float
    risk_score: float
    decision: str | None = None
    detected_at: datetime


class RagMatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    match_id: int
    risk_event_id: int
    regulatory_ref: str
    rule_summary: str | None = None
    similarity_score: float | None = None


class SensorReadingCreate(BaseModel):
    sensor_id: str
    zone_id: str
    metric: str
    value: float
    status: str | None = None
    recorded_at: datetime


class MaintenanceRecordCreate(BaseModel):
    zone_id: str
    sensor_id: str | None = None
    performed_by: str
    action: str
    outcome: str | None = None
    recorded_at: datetime

