"""
Cloud Gaming Platform - Structured Logging
Provides consistent, structured logging across the application.
"""

import logging
import sys
from datetime import datetime, timezone


class CloudGamingFormatter(logging.Formatter):
    """Custom formatter with color support and structured output."""

    COLORS = {
        "DEBUG": "\033[36m",     # Cyan
        "INFO": "\033[32m",      # Green
        "WARNING": "\033[33m",   # Yellow
        "ERROR": "\033[31m",     # Red
        "CRITICAL": "\033[35m",  # Magenta
    }
    RESET = "\033[0m"

    def format(self, record):
        color = self.COLORS.get(record.levelname, self.RESET)
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        module = record.module[:20].ljust(20)
        level = record.levelname.ljust(8)
        message = record.getMessage()

        formatted = (
            f"{color}[{timestamp}] {level}{self.RESET} "
            f"\033[90m{module}\033[0m | {message}"
        )

        if record.exc_info and record.exc_info[0]:
            formatted += f"\n{self.formatException(record.exc_info)}"

        return formatted


def get_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    Get a configured logger instance.
    
    Args:
        name: Logger name (typically __name__)
        level: Log level string
    
    Returns:
        Configured logger
    """
    logger = logging.getLogger(f"cloud_gaming.{name}")

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(CloudGamingFormatter())
        logger.addHandler(handler)

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    return logger


# Pre-configured loggers for common modules
api_logger = get_logger("api")
vm_logger = get_logger("vm_manager")
stream_logger = get_logger("streaming")
db_logger = get_logger("database")
