import argparse
import json
import sys
import time
from pathlib import Path

# Allow running directly via `python report_automation/main.py`
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from Utils.db import get_db_cursor
from Utils.logging_config import logger
from Utils.s3_utils import upload_files_to_s3
from report_automation.csv_maker import create_csv
from report_automation.excel_maker import create_branded_excel
from report_automation.get_data import fetch_metrics_for_automation
from report_automation.send_report import dispatch_report


def run(frequency: str) -> None:
    """Execute all active report automations for the given frequency."""
    logger.info("Starting HRM-Crons report_automation run for frequency=%s", frequency)

    with get_db_cursor() as cur:
        cur.execute(
            """
            SELECT *
            FROM report_automations
            WHERE frequency = %s AND is_active = true
            ORDER BY id ASC
            """,
            (frequency,),
        )
        automations = [dict(r) for r in cur.fetchall()]

    logger.info("Found %d active %s automations", len(automations), frequency)

    for auto in automations:
        started = time.monotonic()
        with get_db_cursor(commit=True) as cur:
            cur.execute(
                """
                INSERT INTO report_automation_logs (automation_id, triggered_at, status, channels_dispatched, file_urls)
                VALUES (%s, NOW(), 'RUNNING', '{}'::jsonb, '[]'::jsonb)
                RETURNING id
                """,
                (auto["id"],),
            )
            log_id = cur.fetchone()["id"]

        try:
            with get_db_cursor() as cur:
                data = fetch_metrics_for_automation(
                    cur=cur,
                    client_id=auto["client_id"],
                    outlet_id=auto["outlet_id"],
                    selected_metrics=auto.get("selected_metrics") or ["room_revenue"],
                    date_range_preset=auto.get("date_range_preset") or "yesterday",
                    group_by=auto.get("group_by") or "daily",
                )

            files = []
            formats = auto.get("export_formats") or ["excel"]
            if "excel" in formats:
                files.append(create_branded_excel(data, auto))
            if "csv" in formats:
                files.append(create_csv(data, auto))

            file_urls = upload_files_to_s3(
                files, prefix=f"reports/{auto['client_id']}/{auto['outlet_id']}"
            )
            result = dispatch_report(auto, data, files, file_urls)

            duration_ms = int((time.monotonic() - started) * 1000)
            errors = result["errors"]
            status = "PARTIAL" if errors and any(result["channels"].values()) else ("FAILED" if errors else "SUCCESS")
            error_text = "; ".join(errors) if errors else None

            with get_db_cursor(commit=True) as cur:
                cur.execute(
                    """
                    UPDATE report_automation_logs
                    SET completed_at = NOW(),
                        duration_ms = %s,
                        status = %s,
                        channels_dispatched = %s::jsonb,
                        file_urls = %s::jsonb,
                        error_details = %s
                    WHERE id = %s
                    """,
                    (
                        duration_ms,
                        status,
                        json.dumps(result["channels"]),
                        json.dumps(file_urls),
                        error_text,
                        log_id,
                    ),
                )
                cur.execute(
                    """
                    UPDATE report_automations
                    SET last_run_at = NOW(), last_status = %s
                    WHERE id = %s
                    """,
                    (status, auto["id"]),
                )

            logger.info("Automation #%s finished with status=%s in %dms", auto["id"], status, duration_ms)

        except Exception as exc:
            duration_ms = int((time.monotonic() - started) * 1000)
            logger.exception("Automation #%s crashed", auto["id"])
            with get_db_cursor(commit=True) as cur:
                cur.execute(
                    """
                    UPDATE report_automation_logs
                    SET completed_at = NOW(), duration_ms = %s, status = 'FAILED', error_details = %s
                    WHERE id = %s
                    """,
                    (duration_ms, str(exc), log_id),
                )
                cur.execute(
                    """
                    UPDATE report_automations
                    SET last_run_at = NOW(), last_status = 'FAILED'
                    WHERE id = %s
                    """,
                    (auto["id"],),
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run scheduled DeskFloow HRM reports")
    parser.add_argument(
        "--frequency",
        required=True,
        choices=["DAILY", "WEEKLY", "MONTHLY"],
        help="Schedule frequency to process",
    )
    args = parser.parse_args()
    run(args.frequency)
