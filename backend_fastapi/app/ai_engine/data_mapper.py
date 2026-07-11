from app.ai_engine.models import (
    AIInput,
    ZoneInput,
    SensorReading,
    CCTVEvent,
    Worker,
    Alarm,
    Maintenance,
)


class DataMapper:

    @staticmethod
    def map(
        zone,
        sensor_readings,
        cctv_events,
        workers,
        alarms,
        maintenance_records,
    ) -> AIInput:

        return AIInput(

            zone=ZoneInput(
                zone_id=zone.zone_id,
                zone_name=zone.zone_name,
            ),

            sensor_readings=[
                SensorReading(
                    sensor_type=s.metric,
                    value=s.value,
                )
                for s in sensor_readings
            ],

            cctv_events=[
                CCTVEvent(
                    event_type=e.event_type,
                    confidence=e.confidence,
                )
                for e in cctv_events
            ],

            workers=[
                Worker(
                    worker_id=w.worker_id
                )
                for w in workers
            ],

            alarms=[
                Alarm(
                    severity=a.severity
                )
                for a in alarms
            ],

            maintenance=[
                Maintenance(
                    active=True
                )
                for _ in maintenance_records
            ]

        )