"""
Weekly cleanup: prunes old AI-engine-generated compound_risk_event rows.

Scope: ONLY rows written by app/api/routes/ai.py's _record_as_risk_event
(identifiable by c_floor == 0.0 -- a value the original formula-based
generator never produces; see data_simulation/generate_core_data.py, where
c_floor is always 0.05/0.10/0.15). The core demo dataset (Zone C's hot-work
scenario etc.) is never touched by this script, regardless of age.

This exists because the auto-refreshing AI Risk Prediction dashboard polls
every 5 seconds across every zone, and even with the 30s per-zone history
cooldown (see EMAIL_COOLDOWN/HISTORY_COOLDOWN in app/api/routes/ai.py),
compound_risk_event would otherwise grow without bound if left running.

Run manually:
    cd backend_fastapi && source .venv/bin/activate
    python -m app.scripts.cleanup_ai_predictions

Scheduled weekly via crontab -- see backend_fastapi/CRON_SETUP.md.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete

from app.core.database import SessionLocal, engine
from app.models import CompoundRiskEvent

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

RETENTION = timedelta(days=7)


async def main() -> None:
    cutoff = (datetime.now(timezone.utc) - RETENTION).replace(tzinfo=None)
    async with SessionLocal() as session:
        result = await session.execute(
            delete(CompoundRiskEvent).where(
                CompoundRiskEvent.c_floor == 0.0,
                CompoundRiskEvent.detected_at < cutoff,
            )
        )
        await session.commit()
        logger.info(
            "Deleted %d AI-engine prediction row(s) older than %s (cutoff %s)",
            result.rowcount, RETENTION, cutoff,
        )
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
