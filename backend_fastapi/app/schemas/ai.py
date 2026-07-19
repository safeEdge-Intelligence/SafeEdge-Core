from pydantic import BaseModel


class AIPredictionOut(BaseModel):
    zone: str
    risk_score: float
    risk_level: str
    alarm: bool
    reasons: list[str]
    recommendations: list[str]


class AIPredictResponse(BaseModel):
    engine: str
    version: str
    generated_at: str
    prediction: AIPredictionOut
    email_alert_sent: bool = False
