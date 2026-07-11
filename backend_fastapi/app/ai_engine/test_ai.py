from app.ai_engine.models import *

from app.ai_engine.service import AIService

data = AIInput(

    zone=ZoneInput(
        zone_id="ZONE_A"
    ),

    sensor_readings=[
        SensorReading(
            sensor_type="GAS",
            value=82
        ),
        SensorReading(
            sensor_type="TEMPERATURE",
            value=48
        )
    ],

    cctv_events=[
        CCTVEvent(
            event_type="PPE_VIOLATION",
            confidence=0.96
        ),
        CCTVEvent(
            event_type="SMOKE",
            confidence=0.91
        )
    ],

    workers=[
        Worker(worker_id="W001"),
        Worker(worker_id="W002"),
        Worker(worker_id="W003"),
        Worker(worker_id="W004"),
        Worker(worker_id="W005"),
        Worker(worker_id="W006"),
    ],

    alarms=[
        Alarm(severity="HIGH"),
        Alarm(severity="HIGH")
    ],

    maintenance=[
        Maintenance(active=True)
    ]

)

result = AIService.predict(data)

print(result.model_dump())