from app.ai_engine.models import FeatureVector
from app.ai_engine.ml_mapper import MLMapper
from app.ai_engine.ml_engine import MLEngine


feature = FeatureVector(
    zone="ZONE_A",
    gas_level=85,
    temperature=52,
    pressure=92,
    worker_count=5,
    helmet_violations=2,
    fire_detected=False,
    smoke_detected=True,
    alarm_count=3,
    maintenance_active=True
)

df = MLMapper.to_dataframe(feature)

engine = MLEngine()

prediction = engine.predict(df)

print(prediction)