"""
Configuration management for the Language Translation Tool.
Loads settings from environment variables and provides centralized config access.
"""

import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    """Centralized configuration for all modules."""

    # --- Gemini LLM Settings ---
    gemini_api_key: str = field(
        default_factory=lambda: os.environ.get("GEMINI_API_KEY", "")
    )
    gemini_model: str = field(
        default_factory=lambda: os.environ.get("GEMINI_MODEL", "gemini-1.5-flash")
    )
    gemini_temperature: float = 0.3
    gemini_timeout: int = 30  # seconds

    # --- Translation Service Settings ---
    translation_provider: str = field(
        default_factory=lambda: os.environ.get("TRANSLATION_PROVIDER", "google")
    )
    translation_timeout: int = 10  # seconds

    # --- Quality Analyst Settings ---
    qa_enabled: bool = True
    qa_min_confidence: float = 0.75  # 0.0 – 1.0

    # --- UI Settings ---
    ui_theme: str = "dark"
    ui_color_theme: str = "blue"
    ui_font_family: str = "Inter"
    ui_window_title: str = "🌐 Multi-Agent Language Translator"
    ui_window_size: str = "1100x720"

    # --- Application Settings ---
    max_input_chars: int = 5000
    supported_languages_cache_ttl: int = 86400  # 24 hours in seconds
    log_level: str = field(
        default_factory=lambda: os.environ.get("LOG_LEVEL", "INFO")
    )

    def validate(self) -> None:
        """Raise ValueError if critical settings are missing."""
        if not self.gemini_api_key:
            raise ValueError(
                "GEMINI_API_KEY environment variable is not set. "
                "Please create a .env file or export the variable."
            )

    def __repr__(self) -> str:  # pragma: no cover
        key_preview = self.gemini_api_key[:6] + "..." if self.gemini_api_key else "NOT SET"
        return (
            f"Config(model={self.gemini_model!r}, "
            f"provider={self.translation_provider!r}, "
            f"gemini_key={key_preview!r})"
        )
