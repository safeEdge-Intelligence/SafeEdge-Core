from datetime import datetime

from app.ai_engine.models import (
    AIInput,
    AIResponse
)

from app.ai_engine.feature_builder import FeatureBuilder
from app.ai_engine.risk_engine import RiskEngine
from app.ai_engine.recommendation import RecommendationEngine


class AIService:

    @staticmethod
    def predict(data: AIInput) -> AIResponse:

        # Step 1
        features = FeatureBuilder.build(data)

        # Step 2
        risk = RiskEngine.calculate(features)

        # Step 3
        recommendation = RecommendationEngine.generate(risk)

        # Step 4
        return AIResponse(
            zone=features.zone,
            risk_score=risk.risk_score,
            risk_level=risk.risk_level,
            reasons=risk.reasons,
            recommendations=recommendation.recommendations
        )