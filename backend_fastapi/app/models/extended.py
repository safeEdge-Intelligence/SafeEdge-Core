"""ORM models mirroring data_simulation/db/schema_extended.sql."""

from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Worker(Base):
    __tablename__ = "worker"

    worker_id: Mapped[str] = mapped_column(primary_key=True)
    full_name: Mapped[str]
    role: Mapped[str]
    assigned_zone_id: Mapped[str | None] = mapped_column(ForeignKey("zone.zone_id"))
    ppe_required: Mapped[str]


class WorkerLocation(Base):
    """TimescaleDB hypertable — no single-row primary key."""

    __tablename__ = "worker_location"

    worker_id: Mapped[str] = mapped_column(ForeignKey("worker.worker_id"), primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    pos_x: Mapped[float]
    pos_y: Mapped[float]
    recorded_at: Mapped[datetime] = mapped_column(primary_key=True)


class CctvEvent(Base):
    __tablename__ = "cctv_event"

    event_id: Mapped[int] = mapped_column(primary_key=True)
    camera_id: Mapped[str]
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    event_type: Mapped[str]
    confidence: Mapped[float]
    recorded_at: Mapped[datetime]
    details: Mapped[str | None]


class ShiftLog(Base):
    __tablename__ = "shift_log"

    shift_log_id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    operator_name: Mapped[str]
    shift_start: Mapped[datetime]
    shift_end: Mapped[datetime]
    equipment_status: Mapped[str]
    safety_observations: Mapped[str | None]
    handover_notes: Mapped[str | None]


class NearMissReport(Base):
    __tablename__ = "near_miss_report"

    report_id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[str] = mapped_column(ForeignKey("zone.zone_id"))
    reported_by: Mapped[str]
    reported_at: Mapped[datetime]
    category: Mapped[str]
    description: Mapped[str]
    severity: Mapped[str]


class IncidentReport(Base):
    __tablename__ = "incident_report"

    incident_id: Mapped[int] = mapped_column(primary_key=True)
    zone_id: Mapped[str | None] = mapped_column(ForeignKey("zone.zone_id"))
    occurred_at: Mapped[datetime]
    title: Mapped[str]
    description: Mapped[str]
    root_cause: Mapped[str]
    regulatory_ref: Mapped[str | None]
    severity: Mapped[str]
