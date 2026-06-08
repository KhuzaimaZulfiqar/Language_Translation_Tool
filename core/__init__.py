"""
Core module for the Language Translation Tool.
Contains the multi-agent orchestration logic powered by Google Gemini.
"""

from .agents import TranslationAgent, QualityAnalystAgent, AgentOrchestrator
from .config import Config
from .prompts import PromptLibrary

__all__ = [
    "TranslationAgent",
    "QualityAnalystAgent",
    "AgentOrchestrator",
    "Config",
    "PromptLibrary",
]
