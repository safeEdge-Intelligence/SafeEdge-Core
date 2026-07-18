from typing import List, Optional
from pydantic import BaseModel


# ---------- INPUT MODELS ----------

class SensorReading(BaseModel):
    sensor_type: str
    value: float


class CCTVEvent(BaseModel):
    event_type: str
    confidence: float


class Worker(BaseModel):
    worker_id: str


class Alarm(BaseModel):
    severity: str


class Maintenance(BaseModel):
    active: bool = False


class ZoneInput(BaseModel):
    zone_id: str
    zone_name: Optional[str] = None


class AIInput(BaseModel):
    zone: ZoneInput
    sensor_readings: List[SensorReading]
    cctv_events: List[CCTVEvent]
    workers: List[Worker]
    alarms: List[Alarm]
    maintenance: List[Maintenance]


# ---------- FEATURE VECTOR ----------

class FeatureVector(BaseModel):
    zone: str

    temperature: float = 0
    gas_level: float = 0
    pressure: float = 0

    worker_count: int = 0
    helmet_violations: int = 0
    fire_detected: bool = False
    smoke_detected: bool = False

    alarm_count: int = 0

    maintenance_active: bool = False


# ---------- RISK OUTPUT ----------

class RiskResult(BaseModel):
    risk_score: float
    risk_level: str
    reasons: List[str]


class RecommendationResult(BaseModel):
    recommendations: List[str]


class AIResponse(BaseModel):
    zone: str

    # Rule Engine Output
    risk_score: float
    risk_level: str

    # ML Output
    ml_prediction: str

    # Explanation
    reasons: List[str]

    # Recommendation
    recommendations: List[str]