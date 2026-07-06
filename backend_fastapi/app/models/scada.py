"""ORM models mirroring data_simulation/db/schema_scada.sql."""

from datetime import datetime

from sqlalchemy import Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class IotSensor(Base):
    __tablename__ = "iot_sensor"

    sensor_id: Mapped[str] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    sensor_type: Mapped[str]
    unit: Mapped[str]
    install_location: Mapped[str | None]


class ScadaTagReading(Base):
    """TimescaleDB hypertable — no single-row primary key."""

    __tablename__ = "scada_tag_reading"

    sensor_id: Mapped[str] = mapped_column(ForeignKey("iot_sensor.sensor_id"), primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    value: Mapped[float]
    quality: Mapped[str]
    recorded_at: Mapped[datetime] = mapped_column(primary_key=True)


class ActuatorState(Base):
    """Composite primary key — no single synthetic id to fetch by."""

    __tablename__ = "actuator_state"

    actuator_id: Mapped[str] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    actuator_type: Mapped[str]
    state: Mapped[str]
    commanded_by: Mapped[str]
    changed_at: Mapped[datetime] = mapped_column(primary_key=True)


class PlcAlarmEvent(Base):
    __tablename__ = "plc_alarm_event"

    alarm_id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    sensor_id: Mapped[str | None]
    alarm_type: Mapped[str]
    severity: Mapped[str]
    message: Mapped[str]
    raised_at: Mapped[datetime]
    cleared_at: Mapped[datetime | None]
    acknowledged: Mapped[bool] = mapped_column(Boolean)


class OtNetworkLog(Base):
    __tablename__ = "ot_network_log"

    packet_id: Mapped[int] = mapped_column(primary_key=True)
    protocol: Mapped[str]
    source_ip: Mapped[str]
    dest_ip: Mapped[str]
    function_code: Mapped[str]
    zone_id: Mapped[str | None] = mapped_column(ForeignKey("zone.zone_id"))
    recorded_at: Mapped[datetime]
    payload_summary: Mapped[str | None]
    flagged_anomalous: Mapped[bool] = mapped_column(Boolean)
