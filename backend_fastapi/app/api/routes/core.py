"""Routes for the core Agent A/B/C dataset: zone, work_permit, sensor_reading,
maintenance_record, compound_risk_event, rag_match.
"""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import PaginationDep, SessionDep
from app.api.wiring import make_mutable_service, make_service
from app.core.exceptions import IntegrityConflictError
from app.models import CompoundRiskEvent, MaintenanceRecord, RagMatch, SensorReading, WorkPermit, Zone
from app.schemas import (
    CompoundRiskEventOut,
    MaintenanceRecordOut,
    RagMatchOut,
    SensorReadingOut,
    WorkPermitOut,
    ZoneCreate,
    ZoneOut,
    ZoneUpdate,
    SensorReadingCreate,
    MaintenanceRecordCreate,
)
from app.schemas.common import PageResponse

router = APIRouter()

zone_service = make_mutable_service(Zone, order_by="zone_id", id_field="zone_id")
permit_service = make_service(WorkPermit, order_by="valid_from", id_field="permit_id")
sensor_reading_service = make_service(SensorReading, order_by="recorded_at")
maintenance_service = make_service(MaintenanceRecord, order_by="recorded_at", id_field="maintenance_id")
risk_event_service = make_service(CompoundRiskEvent, order_by="detected_at", id_field="event_id")
rag_match_service = make_service(RagMatch, order_by="match_id", id_field="match_id")


@router.get("/zones", response_model=PageResponse[ZoneOut], tags=["Zones"], summary="List plant zones")
async def list_zones(session: SessionDep, pagination: PaginationDep):
    return await zone_service.list_items(session, skip=pagination.skip, limit=pagination.limit)


@router.get("/zones/{zone_id}", response_model=ZoneOut, tags=["Zones"], summary="Get a plant zone")
async def get_zone(zone_id: str, session: SessionDep):
    zone = await zone_service.get_by_id(session, zone_id)
    if zone is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zone '{zone_id}' not found")
    return zone


@router.post(
    "/zones", response_model=ZoneOut, status_code=status.HTTP_201_CREATED, tags=["Zones"], summary="Create a zone"
)
async def create_zone(payload: ZoneCreate, session: SessionDep):
    try:
        return await zone_service.create_item(session, payload.model_dump())
    except IntegrityConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.patch("/zones/{zone_id}", response_model=ZoneOut, tags=["Zones"], summary="Update a zone")
async def update_zone(zone_id: str, payload: ZoneUpdate, session: SessionDep):
    values = payload.model_dump(exclude_unset=True)
    try:
        zone = await zone_service.update_item(session, zone_id, values)
    except IntegrityConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    if zone is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zone '{zone_id}' not found")
    return zone


@router.delete("/zones/{zone_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Zones"], summary="Delete a zone")
async def delete_zone(zone_id: str, session: SessionDep):
    try:
        deleted = await zone_service.delete_item(session, zone_id)
    except IntegrityConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    if not deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Zone '{zone_id}' not found")


@router.get("/permits", response_model=PageResponse[WorkPermitOut], tags=["Permits"], summary="List work permits")
async def list_permits(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    status_filter: str | None = Query(None, alias="status", description="ACTIVE | SUSPENDED | CLOSED"),
    permit_type: str | None = Query(None, description="HOT_WORK | ELECTRICAL | CONFINED_SPACE | STANDARD"),
):
    filters = {"zone_id": zone_id, "status": status_filter, "permit_type": permit_type}
    return await permit_service.list_items(session, skip=pagination.skip, limit=pagination.limit, filters=filters)


@router.get("/permits/{permit_id}", response_model=WorkPermitOut, tags=["Permits"], summary="Get a work permit")
async def get_permit(permit_id: int, session: SessionDep):
    permit = await permit_service.get_by_id(session, permit_id)
    if permit is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Permit {permit_id} not found")
    return permit


@router.get(
    "/sensor-readings",
    response_model=PageResponse[SensorReadingOut],
    tags=["Telemetry"],
    summary="List LEL gas sensor readings (Agent A input)",
)
async def list_sensor_readings(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    sensor_id: str | None = Query(None),
    metric: str | None = Query(None),
    since: datetime | None = Query(None, description="Inclusive lower bound on recorded_at"),
    until: datetime | None = Query(None, description="Inclusive upper bound on recorded_at"),
):
    filters = {"zone_id": zone_id, "sensor_id": sensor_id, "metric": metric}
    time_range = ("recorded_at", since, until) if (since or until) else None
    return await sensor_reading_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get(
    "/maintenance-records",
    response_model=PageResponse[MaintenanceRecordOut],
    tags=["Maintenance"],
    summary="List maintenance records (Agent C input)",
)
async def list_maintenance_records(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    sensor_id: str | None = Query(None),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "sensor_id": sensor_id}
    time_range = ("recorded_at", since, until) if (since or until) else None
    return await maintenance_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get(
    "/maintenance-records/{maintenance_id}",
    response_model=MaintenanceRecordOut,
    tags=["Maintenance"],
    summary="Get a maintenance record",
)
async def get_maintenance_record(maintenance_id: int, session: SessionDep):
    record = await maintenance_service.get_by_id(session, maintenance_id)
    if record is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Maintenance record {maintenance_id} not found")
    return record


@router.get(
    "/risk-events",
    response_model=PageResponse[CompoundRiskEventOut],
    tags=["Risk Events"],
    summary="List orchestrator-fused compound risk events (Agent A/B/C output)",
)
async def list_risk_events(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    decision: str | None = Query(None, description="MONITOR | WARNING | CRITICAL"),
    since: datetime | None = Query(None, description="Inclusive lower bound on detected_at"),
    until: datetime | None = Query(None, description="Inclusive upper bound on detected_at"),
):
    filters = {"zone_id": zone_id, "decision": decision}
    time_range = ("detected_at", since, until) if (since or until) else None
    return await risk_event_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get(
    "/risk-events/{event_id}",
    response_model=CompoundRiskEventOut,
    tags=["Risk Events"],
    summary="Get a compound risk event",
)
async def get_risk_event(event_id: int, session: SessionDep):
    event = await risk_event_service.get_by_id(session, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Risk event {event_id} not found")
    return event


@router.get(
    "/rag-matches",
    response_model=PageResponse[RagMatchOut],
    tags=["RAG"],
    summary="List OISD/Factory Act citations linked to risk events",
)
async def list_rag_matches(
    session: SessionDep,
    pagination: PaginationDep,
    risk_event_id: int | None = Query(None),
):
    filters = {"risk_event_id": risk_event_id}
    return await rag_match_service.list_items(session, skip=pagination.skip, limit=pagination.limit, filters=filters)


@router.get("/rag-matches/{match_id}", response_model=RagMatchOut, tags=["RAG"], summary="Get a RAG match")
async def get_rag_match(match_id: int, session: SessionDep):
    match = await rag_match_service.get_by_id(session, match_id)
    if match is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"RAG match {match_id} not found")
    return match


@router.post("/sensor-readings", response_model=SensorReadingOut, status_code=status.HTTP_201_CREATED, tags=["Telemetry"], summary="Add a sensor reading")
async def create_sensor_reading(payload: SensorReadingCreate, session: SessionDep):
    try:
        data = payload.model_dump()
        for k, v in data.items():
            if isinstance(v, datetime) and v.tzinfo is not None:
                data[k] = v.replace(tzinfo=None)
        new_reading = SensorReading(**data)
        session.add(new_reading)
        await session.commit()
        await session.refresh(new_reading)
        return new_reading
    except Exception as exc:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.post("/maintenance-records", response_model=MaintenanceRecordOut, status_code=status.HTTP_201_CREATED, tags=["Maintenance"], summary="Add a maintenance record")
async def create_maintenance_record(payload: MaintenanceRecordCreate, session: SessionDep):
    try:
        data = payload.model_dump()
        for k, v in data.items():
            if isinstance(v, datetime) and v.tzinfo is not None:
                data[k] = v.replace(tzinfo=None)
        new_record = MaintenanceRecord(**data)
        session.add(new_record)
        await session.commit()
        await session.refresh(new_record)
        return new_record
    except Exception as exc:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
