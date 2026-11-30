import csv
import re
from typing import Any, Dict
from Utils.environment_config import Config


def _safe_slug(text: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", text).strip("_") or "report"


def create_csv(data: Dict[str, Any], automation: Dict[str, Any]) -> str:
    """Generate a .csv report file and return its path."""
    Config.TMP_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{_safe_slug(automation['name'])}_{data['date_to']}.csv"
    out_path = str(Config.TMP_DIR / filename)

    fieldnames = ["period"] + list(data["metrics"])
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in data["rows"]:
            writer.writerow({k: row.get(k, 0) for k in fieldnames})

    return out_path
