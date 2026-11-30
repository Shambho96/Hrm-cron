import logging
import sys
from Utils.environment_config import Config


def get_logger(name: str = "hrm_crons") -> logging.Logger:
    """Return a configured stdout logger for Cronicle job capture."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(getattr(logging, Config.LOG_LEVEL.upper(), logging.INFO))
    return logger


logger = get_logger()
