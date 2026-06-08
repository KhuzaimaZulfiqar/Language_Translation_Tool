"""
Multi-Agent Translation System — Core Agent Definitions.

Agent 1 – Primary Translator  : Interfaces with Google Translate API for a
                                  fast, literal first-pass translation.
Agent 2 – Quality Analyst      : Uses Gemini LLM to review and refine the
                                  translation for Natural Flow & Contextual Accuracy.
AgentOrchestrator              : Coordinates the pipeline between both agents.
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Optional

import google.generativeai as genai

from .config import Config
from .prompts import PromptLibrary

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Data Models
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class TranslationResult:
    """Structured result returned by the orchestrator."""

    source_text: str
    source_language: str
    target_language: str
    raw_translation: str                    # Agent 1 output
    refined_translation: str               # Agent 2 output
    confidence: float = 0.0
    natural_flow_score: float = 0.0
    contextual_accuracy_score: float = 0.0
    changes_summary: str = ""
    elapsed_seconds: float = 0.0
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.error is None

    def to_display_dict(self) -> dict:
        return {
            "Translation": self.refined_translation,
            "Confidence": f"{self.confidence:.0%}",
            "Natural Flow": f"{self.natural_flow_score:.0%}",
            "Contextual Accuracy": f"{self.contextual_accuracy_score:.0%}",
            "QA Notes": self.changes_summary,
            "Time": f"{self.elapsed_seconds:.2f}s",
        }


# ─────────────────────────────────────────────────────────────────────────────
# Agent 1 – Primary Translator
# ─────────────────────────────────────────────────────────────────────────────

class TranslationAgent:
    """
    Agent 1 – Primary Translator.

    Wraps the Google Translate API (via deep-translator) to produce a
    fast, literal first-pass translation. Falls back to Gemini LLM if
    the translation service is unavailable.
    """

    def __init__(self, config: Config) -> None:
        self.config = config
        self._setup_llm()
        logger.info("TranslationAgent initialized (model=%s)", config.gemini_model)

    def _setup_llm(self) -> None:
        """Configure Gemini generative model for fallback translation."""
        genai.configure(api_key=self.config.gemini_api_key)
        self._model = genai.GenerativeModel(
            model_name=self.config.gemini_model,
            generation_config=genai.GenerationConfig(
                temperature=self.config.gemini_temperature,
                max_output_tokens=4096,
            ),
            system_instruction=PromptLibrary.TRANSLATOR_SYSTEM,
        )

    def translate(
        self,
        text: str,
        source_language: str,
        target_language: str,
    ) -> str:
        """
        Translate *text* from *source_language* to *target_language*.

        Strategy:
          1. Attempt Google Translate API (fast, low-cost).
          2. If that fails, fall back to Gemini LLM translation.

        Returns the translated string or raises a descriptive exception.
        """
        logger.info(
            "Agent 1 ▶ translating %d chars: %s → %s",
            len(text),
            source_language,
            target_language,
        )

        # Primary: Google Translate via deep-translator
        try:
            translation = self._translate_via_google(text, source_language, target_language)
            logger.info("Agent 1 ✓ Google Translate succeeded")
            return translation
        except Exception as primary_err:
            logger.warning(
                "Agent 1 ⚠ Google Translate failed (%s); falling back to Gemini.",
                primary_err,
            )

        # Fallback: Gemini LLM
        try:
            translation = self._translate_via_gemini(text, source_language, target_language)
            logger.info("Agent 1 ✓ Gemini fallback translation succeeded")
            return translation
        except Exception as fallback_err:
            raise RuntimeError(
                f"Both translation backends failed. "
                f"Primary: {primary_err}. Fallback: {fallback_err}"
            ) from fallback_err

    # ── Private helpers ──────────────────────────────────────────────────────

    def _translate_via_google(
        self,
        text: str,
        source_language: str,
        target_language: str,
    ) -> str:
        """Use deep-translator's GoogleTranslator."""
        from deep_translator import GoogleTranslator
        from deep_translator.exceptions import LanguageNotSupportedException

        try:
            translator = GoogleTranslator(
                source=source_language,
                target=target_language,
            )
            result = translator.translate(text)
            if not result:
                raise ValueError("Received empty response from Google Translate.")
            return result

        except LanguageNotSupportedException as exc:
            raise ValueError(
                PromptLibrary.UNSUPPORTED_LANGUAGE_MSG.format(
                    lang_code=f"{source_language} → {target_language}"
                )
            ) from exc

        except Exception as exc:
            # Re-raise with a timeout hint if it looks network-related
            if "timeout" in str(exc).lower() or "connection" in str(exc).lower():
                raise TimeoutError(
                    PromptLibrary.TIMEOUT_MSG.format(
                        timeout=self.config.translation_timeout
                    )
                ) from exc
            raise

    def _translate_via_gemini(
        self,
        text: str,
        source_language: str,
        target_language: str,
    ) -> str:
        """Fall back to Gemini LLM for translation."""
        prompt = PromptLibrary.TRANSLATOR_USER.format(
            source_language=source_language,
            target_language=target_language,
            source_text=text,
        )
        response = self._model.generate_content(prompt)
        return response.text.strip()


# ─────────────────────────────────────────────────────────────────────────────
# Agent 2 – Quality Analyst
# ─────────────────────────────────────────────────────────────────────────────

class QualityAnalystAgent:
    """
    Agent 2 – Quality Analyst.

    Uses Gemini LLM to review a raw translation for:
      • Natural Flow  – does it sound like a native speaker wrote it?
      • Contextual Accuracy – is the meaning faithfully preserved?

    Returns a QAResult with scores and a refined translation.
    """

    def __init__(self, config: Config) -> None:
        self.config = config
        self._setup_llm()
        logger.info("QualityAnalystAgent initialized")

    def _setup_llm(self) -> None:
        genai.configure(api_key=self.config.gemini_api_key)
        self._model = genai.GenerativeModel(
            model_name=self.config.gemini_model,
            generation_config=genai.GenerationConfig(
                temperature=0.2,          # Lower temp for consistent QA scoring
                max_output_tokens=2048,
                response_mime_type="application/json",
            ),
            system_instruction=PromptLibrary.QA_SYSTEM,
        )

    def review(
        self,
        source_text: str,
        raw_translation: str,
        source_language: str,
        target_language: str,
    ) -> dict:
        """
        Review *raw_translation* and return a dict with keys:
          refined_translation, confidence, natural_flow_score,
          contextual_accuracy_score, changes_summary.
        """
        logger.info("Agent 2 ▶ reviewing translation (%d chars)", len(raw_translation))

        prompt = PromptLibrary.QA_USER.format(
            source_language=source_language,
            source_text=source_text,
            target_language=target_language,
            raw_translation=raw_translation,
        )

        try:
            response = self._model.generate_content(prompt)
            raw_json = response.text.strip()
            qa_data = json.loads(raw_json)

            # Validate required keys
            required_keys = {
                "refined_translation",
                "confidence",
                "natural_flow_score",
                "contextual_accuracy_score",
                "changes_summary",
            }
            missing = required_keys - qa_data.keys()
            if missing:
                raise ValueError(f"QA response missing keys: {missing}")

            # Clamp scores to [0, 1]
            for score_key in ("confidence", "natural_flow_score", "contextual_accuracy_score"):
                qa_data[score_key] = max(0.0, min(1.0, float(qa_data[score_key])))

            logger.info(
                "Agent 2 ✓ review complete — confidence=%.2f, flow=%.2f, accuracy=%.2f",
                qa_data["confidence"],
                qa_data["natural_flow_score"],
                qa_data["contextual_accuracy_score"],
            )
            return qa_data

        except json.JSONDecodeError as exc:
            logger.error("Agent 2 ✗ failed to parse QA JSON: %s", exc)
            # Graceful degradation: return raw_translation with neutral scores
            return self._fallback_qa(raw_translation)

        except Exception as exc:
            logger.error("Agent 2 ✗ review failed: %s", exc)
            return self._fallback_qa(raw_translation)

    @staticmethod
    def _fallback_qa(raw_translation: str) -> dict:
        """Return a safe fallback QA result when the review agent fails."""
        return {
            "refined_translation": raw_translation,
            "confidence": 0.5,
            "natural_flow_score": 0.5,
            "contextual_accuracy_score": 0.5,
            "changes_summary": "QA review unavailable — raw translation returned.",
        }


# ─────────────────────────────────────────────────────────────────────────────
# Orchestrator
# ─────────────────────────────────────────────────────────────────────────────

class AgentOrchestrator:
    """
    Pipeline coordinator for the two-agent translation system.

    Pipeline:
      Input Text
        └─► Agent 1 (TranslationAgent)  → raw_translation
              └─► Agent 2 (QualityAnalystAgent) → refined_translation + scores
                    └─► TranslationResult (returned to UI)
    """

    def __init__(self, config: Optional[Config] = None) -> None:
        self.config = config or Config()
        self.config.validate()

        self.translator = TranslationAgent(self.config)
        self.qa_agent = QualityAnalystAgent(self.config) if self.config.qa_enabled else None

        logger.info("AgentOrchestrator ready (QA=%s)", self.config.qa_enabled)

    def run(
        self,
        text: str,
        source_language: str,
        target_language: str,
    ) -> TranslationResult:
        """
        Execute the full multi-agent translation pipeline.

        Args:
            text:             The input text to translate.
            source_language:  BCP-47 language code or 'auto'.
            target_language:  BCP-47 language code.

        Returns:
            TranslationResult with both raw and refined translations plus QA metrics.
        """
        start = time.monotonic()
        result = TranslationResult(
            source_text=text,
            source_language=source_language,
            target_language=target_language,
            raw_translation="",
            refined_translation="",
        )

        # ── Step 1: Primary translation ──────────────────────────────────────
        try:
            result.raw_translation = self.translator.translate(
                text=text,
                source_language=source_language,
                target_language=target_language,
            )
        except (TimeoutError, ValueError) as exc:
            result.error = str(exc)
            result.elapsed_seconds = time.monotonic() - start
            logger.error("Orchestrator ✗ Agent 1 error: %s", exc)
            return result
        except Exception as exc:
            result.error = PromptLibrary.GENERIC_ERROR_MSG.format(error=exc)
            result.elapsed_seconds = time.monotonic() - start
            logger.exception("Orchestrator ✗ unexpected Agent 1 error")
            return result

        # ── Step 2: Quality review ────────────────────────────────────────────
        if self.qa_agent:
            try:
                qa_data = self.qa_agent.review(
                    source_text=text,
                    raw_translation=result.raw_translation,
                    source_language=source_language,
                    target_language=target_language,
                )
                result.refined_translation = qa_data["refined_translation"]
                result.confidence = qa_data["confidence"]
                result.natural_flow_score = qa_data["natural_flow_score"]
                result.contextual_accuracy_score = qa_data["contextual_accuracy_score"]
                result.changes_summary = qa_data["changes_summary"]
            except Exception as exc:
                logger.warning("Orchestrator ⚠ Agent 2 error; using raw translation: %s", exc)
                result.refined_translation = result.raw_translation
                result.changes_summary = f"QA skipped: {exc}"
        else:
            result.refined_translation = result.raw_translation

        result.elapsed_seconds = time.monotonic() - start
        logger.info("Orchestrator ✓ pipeline complete in %.2fs", result.elapsed_seconds)
        return result
