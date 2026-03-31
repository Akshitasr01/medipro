"""Twilio WhatsApp integration service.

Handles outbound message sending, inbound signature validation,
and message template management.
"""

import structlog
from twilio.request_validator import RequestValidator
from twilio.rest import Client

from app.config import settings

logger = structlog.get_logger()

_client: Client | None = None


def _get_client() -> Client:
    global _client
    if _client is None:
        if not settings.twilio_account_sid or not settings.twilio_auth_token:
            raise RuntimeError("Twilio credentials not configured")
        _client = Client(settings.twilio_account_sid, settings.twilio_auth_token)
    return _client


async def send_whatsapp_message(to_phone: str, body: str) -> dict:
    """Send a WhatsApp message via Twilio.

    Args:
        to_phone: Recipient phone in E.164 format (e.g., +1234567890).
        body: Message text (max 1600 chars for WhatsApp).

    Returns:
        Dict with message_sid and status.
    """
    client = _get_client()

    try:
        message = client.messages.create(
            from_=settings.twilio_whatsapp_from,
            to=f"whatsapp:{to_phone}",
            body=body[:1600],
        )
        logger.info(
            "WhatsApp message sent",
            to=to_phone,
            sid=message.sid,
            status=message.status,
        )
        return {
            "message_sid": message.sid,
            "status": message.status,
            "to": to_phone,
        }
    except Exception as e:
        logger.error("Failed to send WhatsApp message", to=to_phone, error=str(e))
        raise


async def send_checkin_message(to_phone: str, patient_name: str, message_body: str) -> dict:
    """Send a daily check-in message to a patient.

    Args:
        to_phone: Patient phone in E.164 format.
        patient_name: Patient's name for logging.
        message_body: The personalized check-in message.

    Returns:
        Dict with message details.
    """
    logger.info("Sending check-in", patient=patient_name, phone=to_phone)
    return await send_whatsapp_message(to_phone, message_body)


async def send_escalation_alert(
    to_phone: str,
    patient_name: str,
    red_flags: list[str],
    summary: str,
) -> dict:
    """Send an urgent escalation alert to a physician via WhatsApp.

    Args:
        to_phone: Physician phone in E.164 format.
        patient_name: Name of the patient being escalated.
        red_flags: List of detected red flags.
        summary: Clinical summary for the physician.

    Returns:
        Dict with message details.
    """
    flags_text = "\n".join(f"  - {f}" for f in red_flags)
    body = (
        f"URGENT ESCALATION - {patient_name}\n\n"
        f"Red Flags Detected:\n{flags_text}\n\n"
        f"Summary: {summary}\n\n"
        f"Please review and take immediate action."
    )
    logger.warning("Sending escalation alert", patient=patient_name, physician_phone=to_phone)
    return await send_whatsapp_message(to_phone, body)


async def send_medication_reminder(to_phone: str, patient_name: str, medications: list[str]) -> dict:
    """Send a medication reminder to a patient.

    Args:
        to_phone: Patient phone in E.164 format.
        patient_name: Patient's name.
        medications: List of medication names to remind about.

    Returns:
        Dict with message details.
    """
    meds_text = "\n".join(f"  - {m}" for m in medications)
    body = (
        f"Hi {patient_name}, this is your medication reminder.\n\n"
        f"Please remember to take:\n{meds_text}\n\n"
        f"If you have any questions or side effects, reply here and we'll help."
    )
    return await send_whatsapp_message(to_phone, body)


async def send_family_alert(to_phone: str, patient_name: str, alert_title: str, alert_description: str) -> dict:
    """Send an alert notification to a family member.

    Args:
        to_phone: Family member phone in E.164 format.
        patient_name: Name of the patient.
        alert_title: Alert title.
        alert_description: Alert details.

    Returns:
        Dict with message details.
    """
    body = (
        f"Health Update for {patient_name}\n\n"
        f"{alert_title}\n\n"
        f"{alert_description}\n\n"
        f"If you have concerns, please contact the care team."
    )
    return await send_whatsapp_message(to_phone, body)


def validate_twilio_signature(url: str, params: dict, signature: str) -> bool:
    """Validate that an inbound webhook request is genuinely from Twilio.

    Args:
        url: The full URL of the webhook endpoint.
        params: The POST parameters from the request.
        signature: The X-Twilio-Signature header value.

    Returns:
        True if the signature is valid.
    """
    if not settings.twilio_auth_token:
        logger.warning("Twilio auth token not set, skipping signature validation")
        return True

    validator = RequestValidator(settings.twilio_auth_token)
    return validator.validate(url, params, signature)
