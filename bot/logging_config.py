"""
Centralized logging configuration.

Design goals:
- One rotating log file (`logs/trading_bot.log`) that captures request/response/
  error events in a structured, greppable format.
- Console output stays terse (INFO+) so day-to-day use isn't noisy; the file
  captures DEBUG-level detail (full request payloads, raw responses) for
  audit/debugging purposes.
"""

import logging
import logging.handlers
import os

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def setup_logging(log_file: str = LOG_FILE, console_level: int = logging.INFO) -> logging.Logger:
    """
    Configure and return the root 'trading_bot' logger.

    - File handler: DEBUG and above, rotates at 2MB, keeps 5 backups.
    - Console handler: INFO and above (keeps CLI output clean).
    """
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    logger = logging.getLogger("trading_bot")
    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    # Avoid duplicate handlers if setup_logging() is called more than once
    # (e.g. in tests or interactive sessions).
    if logger.handlers:
        return logger

    formatter = logging.Formatter(_LOG_FORMAT)

    file_handler = logging.handlers.RotatingFileHandler(
        log_file, maxBytes=2 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the 'trading_bot' namespace."""
    return logging.getLogger(f"trading_bot.{name}")
