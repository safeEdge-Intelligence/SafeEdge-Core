from app.ai_engine.models import (
    AIInput,
    AIResponse
)

from app.ai_engine.feature_builder import FeatureBuilder
from app.ai_engine.risk_engine import RiskEngine
from app.ai_engine.recommendation import RecommendationEngine
from app.ai_engine.ml_mapper import MLMapper
from app.ai_engine.ml_engine import MLEngine


class AIService:

    # Load the ML model only once
    ml_engine = MLEngine()

    @staticmethod
    def predict(data: AIInput) -> AIResponse:

        # Step 1: Build Features
        features = FeatureBuilder.build(data)

        # Step 2: Rule Engine
        risk = RiskEngine.calculate(features)

        # Step 3: Convert features for ML model
        ml_features = MLMapper.to_dataframe(features)

        # Step 4: ML Prediction
        ml_prediction = AIService.ml_engine.predict(ml_features)

        # Step 5: Recommendations
        recommendation = RecommendationEngine.generate(risk)

        # Step 6: Final Response
        return AIResponse(
            zone=features.zone,
            risk_score=risk.risk_score,
            risk_level=risk.risk_level,
            ml_prediction=ml_prediction,
            reasons=risk.reasons,
            recommendations=recommendation.recommendations
        )