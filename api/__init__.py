"""
API module for the Language Translation Tool.
Contains translation service wrappers and language code utilities.
"""

from .translator import GoogleTranslateWrapper, TranslationServiceFactory
from .language_codes import LANGUAGE_MAP, get_code, get_display_name, list_languages

__all__ = [
    "GoogleTranslateWrapper",
    "TranslationServiceFactory",
    "LANGUAGE_MAP",
    "get_code",
    "get_display_name",
    "list_languages",
]
