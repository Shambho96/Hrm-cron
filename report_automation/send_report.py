import os
from typing import Any, Dict, List
from Utils.email_sender import send_report_email
from Utils.whatsapp_sender import send_whatsapp_document
from Utils.logging_config import logger


def dispatch_report(
    automation: Dict[str, Any],
    data: Dict[str, Any],
    file_paths: List[str],
    file_urls: List[str],
) -> Dict[str, Any]:
    """Dispatch generated report files to configured Email and WhatsApp recipients."""
    channels = {"email": False, "whatsapp": False}
    errors: List[str] = []

    period_label = f"{data['date_from']} to {data['date_to']}"

    if automation.get("email_enabled") and automation.get("email_recipients"):
        try:
            subject = f"[DeskFloow] {automation['name']} ({period_label})"
            html_body = (
                f"<p>Hello,</p>"
                f"<p>Please find attached your scheduled <strong>{automation['name']}</strong> "
                f"report for <strong>{data['outlet_name']}</strong> ({period_label}).</p>"
                f"<p>— DeskFloow Automated Reports</p>"
            )
            send_report_email(
                to_emails=automation["email_recipients"],
                subject=subject,
                html_body=html_body,
                file_paths=file_paths,
            )
            channels["email"] = True
        except Exception as exc:
            logger.exception("Email dispatch failed for automation %s", automation["id"])
            errors.append(f"Email error: {exc}")

    if automation.get("whatsapp_enabled") and automation.get("whatsapp_recipients"):
        if not file_urls:
            errors.append("WhatsApp skipped: AWS_S3_BUCKET is not configured for document URL.")
        else:
            primary_url = file_urls[0]
            primary_name = os.path.basename(file_paths[0]) if file_paths else "report.xlsx"
            wa_ok = True
            for phone in automation["whatsapp_recipients"]:
                try:
                    res = send_whatsapp_document(
                        phone_number=phone,
                        document_url=primary_url,
                        filename=primary_name,
                        report_name=automation["name"],
                        period_label=period_label,
                    )
                    if res is None:
                        wa_ok = False
                except Exception as exc:
                    wa_ok = False
                    logger.exception("WhatsApp dispatch failed for %s", phone)
                    errors.append(f"WhatsApp ({phone}) error: {exc}")
            channels["whatsapp"] = wa_ok

    return {"channels": channels, "errors": errors}
