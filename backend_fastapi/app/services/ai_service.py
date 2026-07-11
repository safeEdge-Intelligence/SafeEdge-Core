from datetime import datetime

from app.ai_engine.config import ENGINE_NAME, ENGINE_VERSION
from app.ai_engine.data_mapper import DataMapper
from app.ai_engine.service import AIService


class AIInferenceService:

    async def predict(
        self,
        zone,
        sensors,
        cctv,
        workers,
        alarms,
        maintenance,
    ):

        # Step 1: Convert backend models to AI input
        ai_input = DataMapper.map(
            zone=zone,
            sensor_readings=sensors,
            cctv_events=cctv,
            workers=workers,
            alarms=alarms,
            maintenance_records=maintenance,
        )

        # Step 2: Run AI Engine
        result = AIService.predict(ai_input)

        # Step 3: Return response
        return {
            "engine": ENGINE_NAME,
            "version": ENGINE_VERSION,
            "generated_at": datetime.utcnow().isoformat(),
            "prediction": result.model_dump(),
        }