from app.ai_engine.models import RiskResult, RecommendationResult


class RecommendationEngine:

    @staticmethod
    def generate(risk: RiskResult) -> RecommendationResult:

        recommendations = []

        # -----------------------------
        # Risk Level Recommendations
        # -----------------------------

        if risk.risk_level == "CRITICAL":

            recommendations.extend([
                "Evacuate the affected zone immediately.",
                "Notify the safety officer.",
                "Stop all ongoing operations.",
                "Activate emergency response procedures."
            ])

        elif risk.risk_level == "HIGH":

            recommendations.extend([
                "Inspect the affected equipment.",
                "Limit worker access to the zone.",
                "Monitor sensor readings continuously."
            ])

        elif risk.risk_level == "MEDIUM":

            recommendations.extend([
                "Increase monitoring frequency.",
                "Schedule maintenance inspection."
            ])

        else:

            recommendations.append(
                "Continue normal operations with routine monitoring."
            )

        # -----------------------------
        # Reason-Based Recommendations
        # -----------------------------

        for reason in risk.reasons:

            r = reason.lower()

            if "gas" in r:
                recommendations.append(
                    "Inspect gas pipelines and ventilation systems."
                )

            elif "temperature" in r:
                recommendations.append(
                    "Inspect cooling systems."
                )

            elif "pressure" in r:
                recommendations.append(
                    "Inspect pressure valves immediately."
                )

            elif "ppe" in r:
                recommendations.append(
                    "Ensure all workers wear mandatory PPE."
                )

            elif "fire" in r:
                recommendations.append(
                    "Activate fire suppression system."
                )

            elif "smoke" in r:
                recommendations.append(
                    "Inspect the source of smoke."
                )

            elif "alarm" in r:
                recommendations.append(
                    "Verify PLC alarms."
                )

            elif "maintenance" in r:
                recommendations.append(
                    "Review ongoing maintenance activity."
                )

        # Remove duplicate recommendations
        recommendations = list(dict.fromkeys(recommendations))

        return RecommendationResult(
            recommendations=recommendations
        )