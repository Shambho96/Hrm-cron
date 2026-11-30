import os
from typing import Optional
import requests
from Utils.environment_config import Config
from Utils.logging_config import logger


def send_whatsapp_document(
    phone_number: str,
    document_url: str,
    filename: str,
    report_name: str,
    period_label: str,
) -> Optional[dict]:
    """Send a document template message via Meta WhatsApp Cloud API."""
    if not Config.WHATSAPP_PHONE_NUMBER_ID or not Config.WHATSAPP_ACCESS_TOKEN:
        logger.warning("WhatsApp credentials not configured; skipping %s", phone_number)
        return None

    clean_phone = phone_number.lstrip("+").replace(" ", "")
    url = f"{Config.WHATSAPP_API_URL}/{Config.WHATSAPP_PHONE_NUMBER_ID}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": clean_phone,
        "type": "template",
        "template": {
            "name": Config.WHATSAPP_TEMPLATE_NAME,
            "language": {"code": "en"},
            "components": [
                {
                    "type": "header",
                    "parameters": [
                        {
                            "type": "document",
                            "document": {
                                "link": document_url,
                                "filename": filename,
                            },
                        }
                    ],
                },
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": report_name},
                        {"type": "text", "text": period_label},
                    ],
                },
            ],
        },
    }

    resp = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {Config.WHATSAPP_ACCESS_TOKEN}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=20,
    )
    resp.raise_for_status()
    data = resp.json()
    logger.info("WhatsApp document sent to %s", clean_phone)
    return data
