from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IotSensorCreate(BaseModel):
    sensor_id: str
    zone_id: str
    sensor_type: str
    unit: str
    install_location: str | None = None


class IotSensorUpdate(BaseModel):
    """All fields optional: PATCH semantics. sensor_id (the primary key) is
    intentionally not updatable here."""

    zone_id: str | None = None
    sensor_type: str | None = None
    unit: str | None = None
    install_location: str | None = None


class IotSensorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sensor_id: str
    zone_id: str
    sensor_type: str
    unit: str
    install_location: str | None = None


class ScadaTagReadingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sensor_id: str
    zone_id: str
    value: float
    quality: str
    recorded_at: datetime


class ActuatorStateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    actuator_id: str
    zone_id: str
    actuator_type: str
    state: str
    commanded_by: str
    changed_at: datetime


class PlcAlarmEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    alarm_id: int
    zone_id: str
    sensor_id: str | None = None
    alarm_type: str
    severity: str
    message: str
    raised_at: datetime
    cleared_at: datetime | None = None
    acknowledged: bool


class OtNetworkLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    packet_id: int
    protocol: str
    source_ip: str
    dest_ip: str
    function_code: str
    zone_id: str | None = None
    recorded_at: datetime
    payload_summary: str | None = None
    flagged_anomalous: bool


class ScadaTagReadingCreate(BaseModel):
    sensor_id: str
    zone_id: str
    value: float
    quality: str
    recorded_at: datetime


class ActuatorStateCreate(BaseModel):
    actuator_id: str
    zone_id: str
    actuator_type: str
    state: str
    commanded_by: str
    changed_at: datetime


class PlcAlarmEventCreate(BaseModel):
    zone_id: str
    sensor_id: str | None = None
    alarm_type: str
    severity: str
    message: str
    raised_at: datetime
    cleared_at: datetime | None = None
    acknowledged: bool


class OtNetworkLogCreate(BaseModel):
    protocol: str
    source_ip: str
    dest_ip: str
    function_code: str
    zone_id: str | None = None
    recorded_at: datetime
    payload_summary: str | None = None
    flagged_anomalous: bool
