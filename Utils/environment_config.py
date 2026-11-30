import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


class Config:
    """Centralized environment configuration for HRM-Crons."""

    # PostgreSQL (Neon / RDS)
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    HRM_DB_HOST: str = os.getenv("HRM_DB_HOST", "")
    HRM_DB_PORT: int = int(os.getenv("HRM_DB_PORT", "5432"))
    HRM_DB_NAME: str = os.getenv("HRM_DB_NAME", "neondb")
    HRM_DB_USER: str = os.getenv("HRM_DB_USER", "")
    HRM_DB_PASSWORD: str = os.getenv("HRM_DB_PASSWORD", "")
    HRM_DB_SSLMODE: str = os.getenv("HRM_DB_SSLMODE", "require")

    # Resend Email
    RESEND_API_KEY: str = os.getenv("RESEND_API_KEY", "")
    EMAIL_FROM: str = os.getenv(
        "EMAIL_FROM", "DeskFloow Reports <reports@deskfloow.in>"
    )
    EMAIL_REPLY_TO: str = os.getenv("EMAIL_REPLY_TO", "support@deskfloow.in")

    # WhatsApp Cloud API
    WHATSAPP_API_URL: str = os.getenv(
        "WHATSAPP_API_URL", "https://graph.facebook.com/v21.0"
    )
    WHATSAPP_PHONE_NUMBER_ID: str = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
    WHATSAPP_ACCESS_TOKEN: str = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
    WHATSAPP_TEMPLATE_NAME: str = os.getenv(
        "WHATSAPP_TEMPLATE_NAME", "scheduled_hotel_report"
    )

    # AWS S3 (Optional archive for generated reports)
    AWS_S3_BUCKET: str = os.getenv("AWS_S3_BUCKET", "")
    AWS_S3_REGION: str = os.getenv("AWS_S3_REGION", "ap-southeast-2")

    # Temp output directory
    TMP_DIR: Path = Path(os.getenv("TMP_DIR", "/tmp/hrm_crons"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
