"""ORM models mirroring data_simulation/db/schema.sql (the core Agent A/B/C dataset)."""

from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Zone(Base):
    __tablename__ = "zone"

    zone_id: Mapped[str] = mapped_column(primary_key=True)
    zone_name: Mapped[str]
    description: Mapped[str | None]


class WorkPermit(Base):
    __tablename__ = "work_permit"

    permit_id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    permit_type: Mapped[str]
    status: Mapped[str]
    issued_to: Mapped[str | None]
    valid_from: Mapped[datetime]
    valid_until: Mapped[datetime]
    hazard_multiplier: Mapped[float]
    baseline_risk: Mapped[float]


class SensorReading(Base):
    """TimescaleDB hypertable — no single-row primary key."""

    __tablename__ = "sensor_reading"

    sensor_id: Mapped[str] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    metric: Mapped[str]
    value: Mapped[float]
    status: Mapped[str | None]
    recorded_at: Mapped[datetime] = mapped_column(primary_key=True)


class MaintenanceRecord(Base):
    __tablename__ = "maintenance_record"

    maintenance_id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    sensor_id: Mapped[str | None]
    performed_by: Mapped[str]
    action: Mapped[str]
    outcome: Mapped[str | None]
    recorded_at: Mapped[datetime]


class CompoundRiskEvent(Base):
    __tablename__ = "compound_risk_event"

    event_id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    permit_id: Mapped[int | None] = mapped_column(ForeignKey("work_permit.permit_id"))
    a_score: Mapped[float]
    b_multiplier: Mapped[float]
    c_floor: Mapped[float]
    risk_score: Mapped[float]
    decision: Mapped[str | None]
    detected_at: Mapped[datetime]


class RagMatch(Base):
    __tablename__ = "rag_match"

    match_id: Mapped[int] = mapped_column(primary_key=True)
    risk_event_id: Mapped[int] = mapped_column(ForeignKey("compound_risk_event.event_id"))
    regulatory_ref: Mapped[str]
    rule_summary: Mapped[str | None]
    similarity_score: Mapped[float | None]
