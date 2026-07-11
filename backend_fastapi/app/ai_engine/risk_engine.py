from app.ai_engine.models import FeatureVector, RiskResult
from app.ai_engine.config import *

class RiskEngine:

    @staticmethod
    def calculate(features: FeatureVector) -> RiskResult:

        score = 0.0
        reasons = []

        # -------------------------
        # Gas Level
        # -------------------------
        if features.gas_level >= GAS_CRITICAL:
            score += GAS_CRITICAL_WEIGHT
            reasons.append("Critical gas concentration detected")

        elif features.gas_level >= GAS_WARNING:
            score += GAS_WARNING_WEIGHT
            reasons.append("Gas concentration above normal")

        # -------------------------
        # Temperature
        # -------------------------
        if features.temperature >= TEMPERATURE_CRITICAL:
            score += TEMP_CRITICAL_WEIGHT
            reasons.append("High temperature detected")

        elif features.temperature >= TEMPERATURE_WARNING:
            score += TEMP_WARNING_WEIGHT
            reasons.append("Temperature above safe range")

        # -------------------------
        # Pressure
        # -------------------------
        if features.pressure >= PRESSURE_CRITICAL:
            score += PRESSURE_WEIGHT
            reasons.append("High pressure detected")

        # -------------------------
        # CCTV
        # -------------------------
        if features.helmet_violations > 0:
            score += features.helmet_violations * PPE_WEIGHT
            reasons.append(
                f"{features.helmet_violations} PPE violation(s)"
            )

        if features.fire_detected:
            score += FIRE_WEIGHT
            reasons.append("Fire detected")

        if features.smoke_detected:
            score += SMOKE_WEIGHT
            reasons.append("Smoke detected")

        # -------------------------
        # Workers
        # -------------------------
        if features.worker_count > WORKER_COUNT_THRESHOLD:
            score += WORKER_WEIGHT
            reasons.append("High worker occupancy")

        # -------------------------
        # PLC Alarm
        # -------------------------
        if features.alarm_count > 0:
            score += features.alarm_count * ALARM_WEIGHT
            reasons.append(
                f"{features.alarm_count} active alarm(s)"
            )

        # -------------------------
        # Maintenance
        # -------------------------
        if features.maintenance_active:
            score += MAINTENANCE_WEIGHT
            reasons.append("Maintenance activity in progress")

        # -------------------------
        # Cap Risk
        # -------------------------
        score = min(score, 100)

        # -------------------------
        # Risk Level
        # -------------------------
        if score >= CRITICAL_THRESHOLD:
            level = "CRITICAL"

        elif score >= HIGH_THRESHOLD:
            level = "HIGH"

        elif score >= MEDIUM_THRESHOLD:
            level = "MEDIUM"

        else:
            level = "LOW"

        return RiskResult(
            risk_score=score,
            risk_level=level,
            reasons=reasons
        )