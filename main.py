"""
Entry point for the CodeAlpha Language Translation Tool.

Usage:
    python main.py

Environment Variables (set in .env file):
    GEMINI_API_KEY   : Required. Your Google Gemini API key.
    GEMINI_MODEL     : Optional. Default: gemini-1.5-flash
    LOG_LEVEL        : Optional. Default: INFO
"""

import logging
import sys

from core.config import Config
from ui.app import TranslationApp


def configure_logging(level: str = "INFO") -> None:
    """Set up root logger with a clean, readable format."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)-8s] %(name)s — %(message)s",
        datefmt="%H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def main() -> None:
    config = Config()
    configure_logging(config.log_level)

    logger = logging.getLogger(__name__)
    logger.info("Starting Language Translation Tool")
    logger.info("Config: %r", config)

    app = TranslationApp(config=config)
    app.mainloop()

    logger.info("Application closed.")


if __name__ == "__main__":
    main()
