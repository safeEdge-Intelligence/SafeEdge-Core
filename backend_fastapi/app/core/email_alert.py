"""CRITICAL AI-prediction email alerts.

Plain smtplib (stdlib) rather than Nodemailer -- Nodemailer is a Node.js
library and this backend is Python/FastAPI, so it can't be used directly.
This is the Python equivalent of the same job: log in to an SMTP server and
send a message.

Best-effort by design: a failed/unconfigured send logs a warning and returns
False rather than raising, so a flaky mail server never breaks the actual
prediction API response.
"""

import asyncio
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def _build_message(zone_id: str, prediction: dict, generated_at: str) -> EmailMessage:
    settings = get_settings()

    reasons = "\n".join(f"  - {reason}" for reason in prediction["reasons"]) or "  (none listed)"
    recommendations = "\n".join(f"  - {rec}" for rec in prediction["recommendations"]) or "  (none listed)"

    message = EmailMessage()
    message["Subject"] = f"[SafeEdge] CRITICAL risk predicted — {zone_id}"
    message["From"] = settings.smtp_username
    message["To"] = settings.alert_email_to
    message.set_content(
        f"SafeEdge AI engine flagged a CRITICAL risk level.\n\n"
        f"Zone:        {zone_id}\n"
        f"Risk score:  {prediction['risk_score']}\n"
        f"Risk level:  {prediction['risk_level']}\n"
        f"Generated:   {generated_at}\n\n"
        f"Reasons:\n{reasons}\n\n"
        f"Recommendations:\n{recommendations}\n"
    )
    return message


def _send_sync(message: EmailMessage) -> None:
    settings = get_settings()
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
        server.starttls()
        server.login(settings.smtp_username, settings.smtp_password)
        server.send_message(message)


async def send_critical_alert(zone_id: str, prediction: dict, generated_at: str) -> bool:
    """Fire-and-forget: returns True if sent, False if skipped/failed (never raises)."""
    settings = get_settings()
    if not settings.email_alerts_enabled:
        logger.info(
            "SKIPPED CRITICAL alert email for zone %s -- SMTP not configured "
            "(set SMTP_USERNAME/SMTP_PASSWORD/ALERT_EMAIL_TO in .env)",
            zone_id,
        )
        return False

    message = _build_message(zone_id, prediction, generated_at)
    try:
        # smtplib is blocking; keep it off the event loop.
        await asyncio.to_thread(_send_sync, message)
    except Exception:
        logger.exception("FAILED to send CRITICAL alert email for zone %s to %s", zone_id, settings.alert_email_to)
        return False

    logger.info("SENT CRITICAL alert email for zone %s to %s", zone_id, settings.alert_email_to)
    return True
