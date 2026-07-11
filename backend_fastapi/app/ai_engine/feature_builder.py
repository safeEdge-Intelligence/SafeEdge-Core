from app.ai_engine.models import AIInput, FeatureVector


class FeatureBuilder:

    @staticmethod
    def build(data: AIInput) -> FeatureVector:

        feature = FeatureVector(
            zone=data.zone.zone_id
        )

        # -----------------------------
        # Sensor Readings
        # -----------------------------
        for sensor in data.sensor_readings:

            sensor_type = sensor.sensor_type.upper()

            if sensor_type == "TEMPERATURE":
                feature.temperature = sensor.value

            elif sensor_type == "GAS":
                feature.gas_level = sensor.value

            elif sensor_type == "PRESSURE":
                feature.pressure = sensor.value

        # -----------------------------
        # CCTV Events
        # -----------------------------
        feature.worker_count = len(data.workers)

        for event in data.cctv_events:

            event_type = event.event_type.upper()

            if event_type == "PPE_VIOLATION":
                feature.helmet_violations += 1

            elif event_type == "FIRE":
                feature.fire_detected = True

            elif event_type == "SMOKE":
                feature.smoke_detected = True

        # -----------------------------
        # PLC Alarms
        # -----------------------------
        feature.alarm_count = len(data.alarms)

        # -----------------------------
        # Maintenance
        # -----------------------------
        feature.maintenance_active = any(
            maintenance.active
            for maintenance in data.maintenance
        )

        return feature