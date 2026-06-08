"""
Comprehensive language code mapping for the Translation Tool.

Keys   : BCP-47 language codes used by Google Translate / deep-translator.
Values : Human-readable display names shown in the GUI dropdown.
"""

from __future__ import annotations


LANGUAGE_MAP: dict[str, str] = {
    "auto":  "Auto-Detect",
    "af":    "Afrikaans",
    "sq":    "Albanian",
    "am":    "Amharic",
    "ar":    "Arabic",
    "hy":    "Armenian",
    "as":    "Assamese",
    "az":    "Azerbaijani",
    "eu":    "Basque",
    "be":    "Belarusian",
    "bn":    "Bengali",
    "bs":    "Bosnian",
    "bg":    "Bulgarian",
    "ca":    "Catalan",
    "ceb":   "Cebuano",
    "zh-CN": "Chinese (Simplified)",
    "zh-TW": "Chinese (Traditional)",
    "co":    "Corsican",
    "hr":    "Croatian",
    "cs":    "Czech",
    "da":    "Danish",
    "nl":    "Dutch",
    "en":    "English",
    "eo":    "Esperanto",
    "et":    "Estonian",
    "fi":    "Finnish",
    "fr":    "French",
    "fy":    "Frisian",
    "gl":    "Galician",
    "ka":    "Georgian",
    "de":    "German",
    "el":    "Greek",
    "gu":    "Gujarati",
    "ht":    "Haitian Creole",
    "ha":    "Hausa",
    "haw":   "Hawaiian",
    "he":    "Hebrew",
    "hi":    "Hindi",
    "hmn":   "Hmong",
    "hu":    "Hungarian",
    "is":    "Icelandic",
    "ig":    "Igbo",
    "id":    "Indonesian",
    "ga":    "Irish",
    "it":    "Italian",
    "ja":    "Japanese",
    "jv":    "Javanese",
    "kn":    "Kannada",
    "kk":    "Kazakh",
    "km":    "Khmer",
    "rw":    "Kinyarwanda",
    "ko":    "Korean",
    "ku":    "Kurdish (Kurmanji)",
    "ky":    "Kyrgyz",
    "lo":    "Lao",
    "la":    "Latin",
    "lv":    "Latvian",
    "lt":    "Lithuanian",
    "lb":    "Luxembourgish",
    "mk":    "Macedonian",
    "mg":    "Malagasy",
    "ms":    "Malay",
    "ml":    "Malayalam",
    "mt":    "Maltese",
    "mi":    "Maori",
    "mr":    "Marathi",
    "mn":    "Mongolian",
    "my":    "Myanmar (Burmese)",
    "ne":    "Nepali",
    "no":    "Norwegian",
    "ny":    "Nyanja (Chichewa)",
    "or":    "Odia (Oriya)",
    "ps":    "Pashto",
    "fa":    "Persian",
    "pl":    "Polish",
    "pt":    "Portuguese",
    "pa":    "Punjabi",
    "ro":    "Romanian",
    "ru":    "Russian",
    "sm":    "Samoan",
    "gd":    "Scots Gaelic",
    "sr":    "Serbian",
    "st":    "Sesotho",
    "sn":    "Shona",
    "sd":    "Sindhi",
    "si":    "Sinhala",
    "sk":    "Slovak",
    "sl":    "Slovenian",
    "so":    "Somali",
    "es":    "Spanish",
    "su":    "Sundanese",
    "sw":    "Swahili",
    "sv":    "Swedish",
    "tl":    "Tagalog (Filipino)",
    "tg":    "Tajik",
    "ta":    "Tamil",
    "tt":    "Tatar",
    "te":    "Telugu",
    "th":    "Thai",
    "tr":    "Turkish",
    "tk":    "Turkmen",
    "uk":    "Ukrainian",
    "ur":    "Urdu",
    "ug":    "Uyghur",
    "uz":    "Uzbek",
    "vi":    "Vietnamese",
    "cy":    "Welsh",
    "xh":    "Xhosa",
    "yi":    "Yiddish",
    "yo":    "Yoruba",
    "zu":    "Zulu",
}

# Reverse map: display name → code (for GUI lookups)
_DISPLAY_TO_CODE: dict[str, str] = {v: k for k, v in LANGUAGE_MAP.items()}


def get_code(display_name: str) -> str:
    """
    Return the BCP-47 code for a human-readable display name.

    Raises:
        ValueError: if *display_name* is not in the language map.
    """
    code = _DISPLAY_TO_CODE.get(display_name)
    if code is None:
        raise ValueError(
            f"Unknown language: {display_name!r}. "
            f"Valid options: {', '.join(sorted(_DISPLAY_TO_CODE)[:5])} …"
        )
    return code


def get_display_name(code: str) -> str:
    """
    Return the human-readable name for a BCP-47 language code.

    Raises:
        ValueError: if *code* is not in the language map.
    """
    name = LANGUAGE_MAP.get(code)
    if name is None:
        raise ValueError(f"Unknown language code: {code!r}")
    return name


def list_languages(include_auto: bool = True) -> list[str]:
    """
    Return a sorted list of display names for use in GUI dropdowns.

    Args:
        include_auto: If True, 'Auto-Detect' will be first in the list.
    """
    names = sorted(
        name for code, name in LANGUAGE_MAP.items() if include_auto or code != "auto"
    )
    if include_auto and "Auto-Detect" in names:
        names.remove("Auto-Detect")
        names.insert(0, "Auto-Detect")
    return names
