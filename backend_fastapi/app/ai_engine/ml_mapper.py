import pandas as pd

from app.ai_engine.models import FeatureVector


class MLMapper:

    @staticmethod
    def to_dataframe(features: FeatureVector) -> pd.DataFrame:
        """
        Convert Rule Engine FeatureVector into the exact feature
        format expected by the trained Random Forest model.
        """

        row = {
            "lel_pct": features.gas_level,
            "curr": 0.0,
            "flow": 0.0,
            "pres": features.pressure,
            "tank": 0.0,
            "temp": features.temperature,
            "vib": 0.0,
            "volt": 0.0,

            "worker_count": features.worker_count,

            "alarm_count": features.alarm_count,
            "critical_alarm_count": features.alarm_count,

            "maintenance_count": 1 if features.maintenance_active else 0,

            "fire_smoke": int(
                features.fire_detected or features.smoke_detected
            ),

            "intrusion": 0,

            "person_detected": features.worker_count,

            "ppe_violation": features.helmet_violations,
        }

        return pd.DataFrame([row])