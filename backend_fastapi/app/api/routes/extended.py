"""Routes for the extended dataset: worker, worker_location, cctv_event,
shift_log, near_miss_report, incident_report.
"""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import PaginationDep, SessionDep
from app.api.wiring import make_mutable_service, make_service
from app.core.exceptions import IntegrityConflictError
from app.models import CctvEvent, IncidentReport, NearMissReport, ShiftLog, Worker, WorkerLocation
from app.schemas import (
    CctvEventOut,
    IncidentReportOut,
    NearMissReportOut,
    ShiftLogOut,
    WorkerCreate,
    WorkerLocationOut,
    WorkerOut,
    WorkerUpdate,
    CctvEventCreate,
    WorkerLocationCreate,
)
from app.schemas.common import PageResponse

router = APIRouter()

worker_service = make_mutable_service(Worker, order_by="worker_id", id_field="worker_id")
worker_location_service = make_service(WorkerLocation, order_by="recorded_at")
cctv_service = make_service(CctvEvent, order_by="recorded_at", id_field="event_id")
shift_log_service = make_service(ShiftLog, order_by="shift_start", id_field="shift_log_id")
near_miss_service = make_service(NearMissReport, order_by="reported_at", id_field="report_id")
incident_service = make_service(IncidentReport, order_by="occurred_at", id_field="incident_id")


@router.get("/workers", response_model=PageResponse[WorkerOut], tags=["Workers"], summary="List plant personnel")
async def list_workers(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None, description="Filter by assigned_zone_id"),
    role: str | None = Query(None),
):
    filters = {"assigned_zone_id": zone_id, "role": role}
    return await worker_service.list_items(session, skip=pagination.skip, limit=pagination.limit, filters=filters)


@router.get("/workers/{worker_id}", response_model=WorkerOut, tags=["Workers"], summary="Get a worker")
async def get_worker(worker_id: str, session: SessionDep):
    worker = await worker_service.get_by_id(session, worker_id)
    if worker is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Worker '{worker_id}' not found")
    return worker


@router.post(
    "/workers", response_model=WorkerOut, status_code=status.HTTP_201_CREATED, tags=["Workers"], summary="Add a worker"
)
async def create_worker(payload: WorkerCreate, session: SessionDep):
    try:
        return await worker_service.create_item(session, payload.model_dump())
    except IntegrityConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.patch("/workers/{worker_id}", response_model=WorkerOut, tags=["Workers"], summary="Update a worker")
async def update_worker(worker_id: str, payload: WorkerUpdate, session: SessionDep):
    values = payload.model_dump(exclude_unset=True)
    try:
        worker = await worker_service.update_item(session, worker_id, values)
    except IntegrityConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    if worker is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Worker '{worker_id}' not found")
    return worker


@router.delete("/workers/{worker_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Workers"], summary="Remove a worker")
async def delete_worker(worker_id: str, session: SessionDep):
    try:
        deleted = await worker_service.delete_item(session, worker_id)
    except IntegrityConflictError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    if not deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Worker '{worker_id}' not found")


@router.get(
    "/worker-locations",
    response_model=PageResponse[WorkerLocationOut],
    tags=["Geospatial"],
    summary="List worker position pings (geospatial heatmap feed)",
)
async def list_worker_locations(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    worker_id: str | None = Query(None),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "worker_id": worker_id}
    time_range = ("recorded_at", since, until) if (since or until) else None
    return await worker_location_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get(
    "/cctv-events",
    response_model=PageResponse[CctvEventOut],
    tags=["CCTV"],
    summary="List AI-extracted CCTV analytics events",
)
async def list_cctv_events(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    event_type: str | None = Query(None, description="PPE_VIOLATION | INTRUSION | FIRE_SMOKE | PERSON_DETECTED"),
    camera_id: str | None = Query(None),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "event_type": event_type, "camera_id": camera_id}
    time_range = ("recorded_at", since, until) if (since or until) else None
    return await cctv_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get("/cctv-events/{event_id}", response_model=CctvEventOut, tags=["CCTV"], summary="Get a CCTV event")
async def get_cctv_event(event_id: int, session: SessionDep):
    event = await cctv_service.get_by_id(session, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"CCTV event {event_id} not found")
    return event


@router.get(
    "/shift-logs",
    response_model=PageResponse[ShiftLogOut],
    tags=["Shift Logs"],
    summary="List shift handover records",
)
async def list_shift_logs(session: SessionDep, pagination: PaginationDep, zone_id: str | None = Query(None)):
    filters = {"zone_id": zone_id}
    return await shift_log_service.list_items(session, skip=pagination.skip, limit=pagination.limit, filters=filters)


@router.get("/shift-logs/{shift_log_id}", response_model=ShiftLogOut, tags=["Shift Logs"], summary="Get a shift log")
async def get_shift_log(shift_log_id: int, session: SessionDep):
    log = await shift_log_service.get_by_id(session, shift_log_id)
    if log is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Shift log {shift_log_id} not found")
    return log


@router.get(
    "/near-miss-reports",
    response_model=PageResponse[NearMissReportOut],
    tags=["Incident Intelligence"],
    summary="List near-miss reports (RAG grounding corpus)",
)
async def list_near_miss_reports(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    category: str | None = Query(None, description="GAS_LEAK | PERMIT_CONFLICT | PPE | EQUIPMENT_FAILURE"),
    severity: str | None = Query(None, description="LOW | MEDIUM | HIGH"),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "category": category, "severity": severity}
    time_range = ("reported_at", since, until) if (since or until) else None
    return await near_miss_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get(
    "/near-miss-reports/{report_id}",
    response_model=NearMissReportOut,
    tags=["Incident Intelligence"],
    summary="Get a near-miss report",
)
async def get_near_miss_report(report_id: int, session: SessionDep):
    report = await near_miss_service.get_by_id(session, report_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Near-miss report {report_id} not found")
    return report


@router.get(
    "/incident-reports",
    response_model=PageResponse[IncidentReportOut],
    tags=["Incident Intelligence"],
    summary="List historical incident reports (RAG grounding corpus)",
)
async def list_incident_reports(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    severity: str | None = Query(None, description="MINOR | MAJOR | FATAL"),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "severity": severity}
    time_range = ("occurred_at", since, until) if (since or until) else None
    return await incident_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get(
    "/incident-reports/{incident_id}",
    response_model=IncidentReportOut,
    tags=["Incident Intelligence"],
    summary="Get an incident report",
)
async def get_incident_report(incident_id: int, session: SessionDep):
    report = await incident_service.get_by_id(session, incident_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Incident report {incident_id} not found")
    return report


@router.post("/worker-locations", response_model=WorkerLocationOut, status_code=status.HTTP_201_CREATED, tags=["Geospatial"], summary="Add a worker position ping")
async def create_worker_location(payload: WorkerLocationCreate, session: SessionDep):
    try:
        data = payload.model_dump()
        for k, v in data.items():
            if isinstance(v, datetime) and v.tzinfo is not None:
                data[k] = v.replace(tzinfo=None)
        new_location = WorkerLocation(**data)
        session.add(new_location)
        await session.commit()
        await session.refresh(new_location)
        return new_location
    except Exception as exc:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc


@router.post("/cctv-events", response_model=CctvEventOut, status_code=status.HTTP_201_CREATED, tags=["CCTV"], summary="Add a CCTV event")
async def create_cctv_event(payload: CctvEventCreate, session: SessionDep):
    try:
        data = payload.model_dump()
        for k, v in data.items():
            if isinstance(v, datetime) and v.tzinfo is not None:
                data[k] = v.replace(tzinfo=None)
        new_event = CctvEvent(**data)
        session.add(new_event)
        await session.commit()
        await session.refresh(new_event)
        return new_event
    except Exception as exc:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
