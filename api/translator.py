"""
Translation service wrappers for the Language Translation Tool.

Provides:
  • GoogleTranslateWrapper  – thin, typed wrapper around deep-translator
  • TranslationServiceFactory – creates the correct service based on config

Design Goals:
  - All exceptions are caught and re-raised as typed errors (TimeoutError, ValueError)
  - Retry logic is built in (exponential back-off, max 3 attempts)
  - Services are stateless; create one instance per request or reuse safely
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from typing import Optional

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Abstract base
# ─────────────────────────────────────────────────────────────────────────────

class BaseTranslationService(ABC):
    """Abstract interface that all translation service wrappers must implement."""

    MAX_RETRIES: int = 3
    RETRY_BACKOFF: float = 1.5  # seconds between retries (exponential)

    @abstractmethod
    def translate(
        self,
        text: str,
        source: str,
        target: str,
    ) -> str:
        """Return the translated string."""
        ...

    def _retry_translate(self, fn, *args, **kwargs) -> str:
        """
        Execute *fn* with exponential back-off retry on transient failures.
        Raises the last exception if all retries are exhausted.
        """
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                return fn(*args, **kwargs)
            except (TimeoutError, ConnectionError, OSError) as exc:
                last_exc = exc
                wait = self.RETRY_BACKOFF ** attempt
                logger.warning(
                    "Attempt %d/%d failed (%s). Retrying in %.1fs …",
                    attempt, self.MAX_RETRIES, exc, wait,
                )
                time.sleep(wait)
            except Exception:
                raise  # Non-transient errors propagate immediately

        raise TimeoutError(
            f"All {self.MAX_RETRIES} translation attempts failed. "
            f"Last error: {last_exc}"
        ) from last_exc


# ─────────────────────────────────────────────────────────────────────────────
# Google Translate Wrapper
# ─────────────────────────────────────────────────────────────────────────────

class GoogleTranslateWrapper(BaseTranslationService):
    """
    Typed wrapper around deep-translator's GoogleTranslator.

    Features:
      • Validates language codes before making API calls
      • Splits large texts (> 4900 chars) to respect API limits
      • Retry logic inherited from BaseTranslationService
      • Detailed logging at each stage
    """

    # Google Translate free API limit per request
    CHUNK_SIZE: int = 4900

    def translate(
        self,
        text: str,
        source: str = "auto",
        target: str = "en",
    ) -> str:
        """
        Translate *text* from *source* to *target* using Google Translate.

        Args:
            text:   Input text (up to 5 000 chars; larger texts are chunked).
            source: BCP-47 source language code, or 'auto' for detection.
            target: BCP-47 target language code.

        Returns:
            Translated string.

        Raises:
            ValueError:   Invalid language code or empty text.
            TimeoutError: Network timeout after retries exhausted.
            RuntimeError: Unexpected API failure.
        """
        if not text or not text.strip():
            raise ValueError("Input text must not be empty.")

        self._validate_codes(source, target)

        # Split text if needed
        chunks = self._chunk_text(text)
        logger.debug("Translating %d chunk(s), total %d chars", len(chunks), len(text))

        translated_chunks: list[str] = []
        for i, chunk in enumerate(chunks, 1):
            logger.debug("Translating chunk %d/%d …", i, len(chunks))
            translated = self._retry_translate(
                self._translate_chunk, chunk, source, target
            )
            translated_chunks.append(translated)

        return " ".join(translated_chunks)

    # ── Private helpers ──────────────────────────────────────────────────────

    def _translate_chunk(self, chunk: str, source: str, target: str) -> str:
        """Translate a single chunk of text."""
        from deep_translator import GoogleTranslator
        from deep_translator.exceptions import (
            LanguageNotSupportedException,
            NotValidPayload,
            RequestError,
        )

        try:
            result = GoogleTranslator(source=source, target=target).translate(chunk)
            if result is None:
                raise RuntimeError("Google Translate returned null result.")
            return result

        except LanguageNotSupportedException as exc:
            raise ValueError(
                f"Language code not supported by Google Translate: {exc}"
            ) from exc

        except NotValidPayload as exc:
            raise ValueError(f"Invalid input payload: {exc}") from exc

        except RequestError as exc:
            # Map to TimeoutError so retry logic triggers
            raise TimeoutError(f"Google Translate request error: {exc}") from exc

    @staticmethod
    def _validate_codes(source: str, target: str) -> None:
        """Basic guard against obviously invalid codes."""
        from api.language_codes import LANGUAGE_MAP

        if source != "auto" and source not in LANGUAGE_MAP:
            raise ValueError(f"Invalid source language code: {source!r}")
        if target not in LANGUAGE_MAP or target == "auto":
            raise ValueError(f"Invalid target language code: {target!r}")

    def _chunk_text(self, text: str) -> list[str]:
        """Split *text* into chunks that fit within the API limit."""
        if len(text) <= self.CHUNK_SIZE:
            return [text]

        chunks: list[str] = []
        while text:
            # Break at a sentence boundary if possible
            boundary = text.rfind(". ", 0, self.CHUNK_SIZE)
            if boundary == -1 or boundary < self.CHUNK_SIZE // 2:
                boundary = self.CHUNK_SIZE
            else:
                boundary += 1  # include the period

            chunks.append(text[:boundary].strip())
            text = text[boundary:].strip()

        return chunks


# ─────────────────────────────────────────────────────────────────────────────
# Factory
# ─────────────────────────────────────────────────────────────────────────────

class TranslationServiceFactory:
    """
    Creates the appropriate translation service wrapper.
    Extend this factory when adding new providers (e.g., DeepL, LibreTranslate).
    """

    _REGISTRY: dict[str, type[BaseTranslationService]] = {
        "google": GoogleTranslateWrapper,
    }

    @classmethod
    def create(cls, provider: str = "google") -> BaseTranslationService:
        """
        Instantiate and return a translation service by *provider* name.

        Args:
            provider: One of the registered provider keys.

        Raises:
            ValueError: If the provider is not registered.
        """
        klass = cls._REGISTRY.get(provider.lower())
        if klass is None:
            supported = ", ".join(cls._REGISTRY.keys())
            raise ValueError(
                f"Unknown translation provider: {provider!r}. "
                f"Supported providers: {supported}"
            )
        logger.info("TranslationServiceFactory ▶ created %s", klass.__name__)
        return klass()

    @classmethod
    def register(cls, name: str, service_class: type[BaseTranslationService]) -> None:
        """Register a custom translation service provider."""
        cls._REGISTRY[name.lower()] = service_class
        logger.info("TranslationServiceFactory ▶ registered provider %r", name)
