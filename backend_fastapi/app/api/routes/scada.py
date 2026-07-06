"""Routes for the SCADA/IoT dataset: iot_sensor, scada_tag_reading,
actuator_state, plc_alarm_event, ot_network_log.
"""

from datetime import datetime

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import PaginationDep, SessionDep
from app.api.wiring import make_service
from app.models import ActuatorState, IotSensor, OtNetworkLog, PlcAlarmEvent, ScadaTagReading
from app.schemas import ActuatorStateOut, IotSensorOut, OtNetworkLogOut, PlcAlarmEventOut, ScadaTagReadingOut
from app.schemas.common import PageResponse

router = APIRouter(tags=["SCADA"])

iot_sensor_service = make_service(IotSensor, order_by="sensor_id", id_field="sensor_id")
scada_reading_service = make_service(ScadaTagReading, order_by="recorded_at")
actuator_service = make_service(ActuatorState, order_by="changed_at")
plc_alarm_service = make_service(PlcAlarmEvent, order_by="raised_at", id_field="alarm_id")
network_log_service = make_service(OtNetworkLog, order_by="recorded_at", id_field="packet_id")


@router.get("/iot-sensors", response_model=PageResponse[IotSensorOut], summary="List registered IoT/process sensors")
async def list_iot_sensors(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    sensor_type: str | None = Query(None, description="TEMPERATURE | PRESSURE | FLOW_RATE | VIBRATION | TANK_LEVEL | VOLTAGE | CURRENT"),
):
    filters = {"zone_id": zone_id, "sensor_type": sensor_type}
    return await iot_sensor_service.list_items(session, skip=pagination.skip, limit=pagination.limit, filters=filters)


@router.get("/iot-sensors/{sensor_id}", response_model=IotSensorOut, summary="Get an IoT sensor")
async def get_iot_sensor(sensor_id: str, session: SessionDep):
    sensor = await iot_sensor_service.get_by_id(session, sensor_id)
    if sensor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Sensor '{sensor_id}' not found")
    return sensor


@router.get(
    "/scada-readings",
    response_model=PageResponse[ScadaTagReadingOut],
    summary="List general SCADA process telemetry (temperature/pressure/flow/vibration/etc.)",
)
async def list_scada_readings(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    sensor_id: str | None = Query(None),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "sensor_id": sensor_id}
    time_range = ("recorded_at", since, until) if (since or until) else None
    return await scada_reading_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get(
    "/actuator-states",
    response_model=PageResponse[ActuatorStateOut],
    summary="List PLC-driven equipment (valve/pump/VFD) state changes",
)
async def list_actuator_states(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    actuator_id: str | None = Query(None),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "actuator_id": actuator_id}
    time_range = ("changed_at", since, until) if (since or until) else None
    return await actuator_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get(
    "/plc-alarms",
    response_model=PageResponse[PlcAlarmEventOut],
    summary="List discrete PLC/SCADA historian alarms",
)
async def list_plc_alarms(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    severity: str | None = Query(None, description="INFO | WARNING | CRITICAL"),
    acknowledged: bool | None = Query(None),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "severity": severity, "acknowledged": acknowledged}
    time_range = ("raised_at", since, until) if (since or until) else None
    return await plc_alarm_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get("/plc-alarms/{alarm_id}", response_model=PlcAlarmEventOut, summary="Get a PLC alarm")
async def get_plc_alarm(alarm_id: int, session: SessionDep):
    alarm = await plc_alarm_service.get_by_id(session, alarm_id)
    if alarm is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"PLC alarm {alarm_id} not found")
    return alarm


@router.get(
    "/network-logs",
    response_model=PageResponse[OtNetworkLogOut],
    summary="List sampled OT network traffic (Modbus/OPC-UA/DNP3)",
)
async def list_network_logs(
    session: SessionDep,
    pagination: PaginationDep,
    zone_id: str | None = Query(None),
    protocol: str | None = Query(None, description="MODBUS | OPC_UA | DNP3"),
    flagged_anomalous: bool | None = Query(None),
    since: datetime | None = Query(None),
    until: datetime | None = Query(None),
):
    filters = {"zone_id": zone_id, "protocol": protocol, "flagged_anomalous": flagged_anomalous}
    time_range = ("recorded_at", since, until) if (since or until) else None
    return await network_log_service.list_items(
        session, skip=pagination.skip, limit=pagination.limit, filters=filters, time_range=time_range
    )


@router.get("/network-logs/{packet_id}", response_model=OtNetworkLogOut, summary="Get a network log entry")
async def get_network_log(packet_id: int, session: SessionDep):
    log = await network_log_service.get_by_id(session, packet_id)
    if log is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"Network log {packet_id} not found")
    return log
