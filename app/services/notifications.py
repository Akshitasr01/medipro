"""Unified notification dispatch service.

Routes alerts to the appropriate channels (WhatsApp, email, push) based on
recipient type and alert severity.
"""

import structlog

from app.models.alert import AlertResponse

logger = structlog.get_logger()


async def dispatch_alert(alert: AlertResponse) -> list[dict]:
    """Dispatch an alert to all its recipients via appropriate channels.

    Returns:
        List of notification results.
    """
    results = []

    for recipient in alert.recipients:
        try:
            if recipient.type == "patient":
                result = await _notify_patient(alert, recipient.contact)
            elif recipient.type == "family":
                result = await _notify_family(alert, recipient.contact)
            elif recipient.type == "physician":
                result = await _notify_physician(alert, recipient.contact)
            else:
                result = {"status": "skipped", "reason": f"Unknown recipient type: {recipient.type}"}
            results.append(result)
        except Exception as e:
            logger.error(
                "Failed to dispatch notification",
                alert_id=alert.id,
                recipient=recipient.contact,
                error=str(e),
            )
            results.append({"status": "failed", "error": str(e), "contact": recipient.contact})

    return results


async def _notify_patient(alert: AlertResponse, contact: str) -> dict:
    """Send notification to the patient via WhatsApp."""
    from app.services.whatsapp import send_whatsapp_message

    severity_emoji = {"critical": "🚨", "warning": "⚠️", "info": "ℹ️"}.get(alert.severity, "")

    body = (
        f"{severity_emoji} Health Alert\n\n"
        f"{alert.title}\n\n"
        f"{alert.description}\n\n"
        f"If you need help, reply to this message."
    )

    try:
        result = await send_whatsapp_message(contact, body)
        return {"status": "sent", "type": "patient", **result}
    except Exception as e:
        logger.error("Patient WhatsApp notification failed", contact=contact, error=str(e))
        return {"status": "failed", "type": "patient", "error": str(e)}


async def _notify_family(alert: AlertResponse, contact: str) -> dict:
    """Send notification to family members via WhatsApp."""
    from app.services.whatsapp import send_family_alert

    try:
        result = await send_family_alert(
            to_phone=contact,
            patient_name="Your family member",
            alert_title=alert.title,
            alert_description=alert.description,
        )
        return {"status": "sent", "type": "family", **result}
    except Exception as e:
        logger.error("Family WhatsApp notification failed", contact=contact, error=str(e))
        return {"status": "failed", "type": "family", "error": str(e)}


async def _notify_physician(alert: AlertResponse, contact: str) -> dict:
    """Send urgent notification to the physician via WhatsApp."""
    from app.services.whatsapp import send_whatsapp_message

    priority = "URGENT" if alert.severity == "critical" else "Notice"

    body = (
        f"[{priority}] Patient Alert\n\n"
        f"{alert.title}\n\n"
        f"{alert.description}\n\n"
        f"Please review and take appropriate action."
    )

    try:
        result = await send_whatsapp_message(contact, body)
        return {"status": "sent", "type": "physician", **result}
    except Exception as e:
        logger.error("Physician WhatsApp notification failed", contact=contact, error=str(e))
        return {"status": "failed", "type": "physician", "error": str(e)}
