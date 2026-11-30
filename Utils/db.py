from contextlib import contextmanager
import psycopg2
from psycopg2.extras import RealDictCursor
from Utils.environment_config import Config


def _build_dsn() -> str:
    """Build a psycopg2-compatible PostgreSQL DSN."""
    if Config.DATABASE_URL:
        # Convert asyncpg URL if copied directly from HRM-backend .env
        return Config.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
    return (
        f"host={Config.HRM_DB_HOST} "
        f"port={Config.HRM_DB_PORT} "
        f"dbname={Config.HRM_DB_NAME} "
        f"user={Config.HRM_DB_USER} "
        f"password={Config.HRM_DB_PASSWORD} "
        f"sslmode={Config.HRM_DB_SSLMODE}"
    )


@contextmanager
def get_db_cursor(commit: bool = False):
    """Yield a RealDictCursor and manage connection lifecycle safely."""
    conn = psycopg2.connect(_build_dsn())
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            yield cur
        if commit:
            conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
