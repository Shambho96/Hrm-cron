import base64
import os
from typing import List, Optional
import requests
from Utils.environment_config import Config
from Utils.logging_config import logger


def send_report_email(
    to_emails: List[str],
    subject: str,
    html_body: str,
    file_paths: List[str],
    reply_to: Optional[str] = None,
) -> dict:
    """Send an email with attached Excel/CSV files via Resend API."""
    if not Config.RESEND_API_KEY:
        raise RuntimeError("RESEND_API_KEY is not configured in .env")
    if not to_emails:
        raise ValueError("to_emails cannot be empty")

    attachments = []
    for path in file_paths:
        if not os.path.exists(path):
            continue
        with open(path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        attachments.append(
            {
                "filename": os.path.basename(path),
                "content": encoded,
            }
        )

    payload = {
        "from": Config.EMAIL_FROM,
        "to": to_emails,
        "subject": subject,
        "html": html_body,
        "attachments": attachments,
    }
    if reply_to or Config.EMAIL_REPLY_TO:
        payload["reply_to"] = reply_to or Config.EMAIL_REPLY_TO

    resp = requests.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {Config.RESEND_API_KEY}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    logger.info("Resend email sent to %s (id=%s)", to_emails, data.get("id"))
    return data
