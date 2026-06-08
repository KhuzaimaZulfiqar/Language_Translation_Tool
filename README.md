# 🌐 CodeAlpha Language Translation Tool

> **Production-grade multi-agent translation system** powered by Google Gemini LLM and Google Translate API, wrapped in a polished CustomTkinter GUI.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)
![Gemini](https://img.shields.io/badge/Gemini-1.5--flash-orange?logo=google)
![CustomTkinter](https://img.shields.io/badge/UI-CustomTkinter-5.2+-purple)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 📐 Architecture Overview

```
CodeAlpha_Language_Translation_Tool/
│
├── main.py                    # Entry point — bootstraps config & launches GUI
│
├── core/                      # 🤖 Multi-Agent Orchestration Layer
│   ├── __init__.py
│   ├── agents.py              # TranslationAgent, QualityAnalystAgent, AgentOrchestrator
│   ├── config.py              # Centralized Config dataclass (env-var backed)
│   └── prompts.py             # Versioned prompt library for both agents
│
├── api/                       # 🌐 Translation Service Wrappers
│   ├── __init__.py
│   ├── translator.py          # GoogleTranslateWrapper + TranslationServiceFactory
│   └── language_codes.py      # BCP-47 code ↔ display name mappings (100+ languages)
│
├── ui/                        # 🖥️ GUI Layer (CustomTkinter)
│   ├── __init__.py
│   ├── app.py                 # TranslationApp — main window + all event handlers
│   ├── components.py          # Reusable animated widgets (ScoreBar, QAReportFrame…)
│   └── styles.py              # Design token system (colors, fonts, spacing)
│
├── .env.example               # Template for API key configuration
└── requirements.txt           # Pinned production dependencies
```

---

## 🤖 Agent Pipeline

The system uses a **two-agent sequential pipeline** coordinated by `AgentOrchestrator`:

```
User Input Text
      │
      ▼
┌─────────────────────────────────────────────────────────┐
│  Agent 1 – Primary Translator  (core/agents.py)         │
│                                                         │
│  1. Calls Google Translate API (deep-translator)        │
│  2. Falls back to Gemini LLM if API is unavailable      │
│  3. Handles: chunking, retry logic, invalid lang codes  │
│                                                         │
│  Output: raw_translation (str)                          │
└──────────────────────────┬──────────────────────────────┘
                           │  raw_translation
                           ▼
┌─────────────────────────────────────────────────────────┐
│  Agent 2 – Quality Analyst  (core/agents.py)            │
│                                                         │
│  Reviews raw_translation along two dimensions:          │
│  • Natural Flow      – sounds natural to native speaker │
│  • Contextual Accuracy – meaning faithfully preserved   │
│                                                         │
│  Powered by Gemini with JSON-mode response enforcement  │
│  Gracefully degrades if review fails (returns raw)      │
│                                                         │
│  Output: TranslationResult (refined text + 3 scores)   │
└──────────────────────────┬──────────────────────────────┘
                           │  TranslationResult
                           ▼
              GUI (ui/app.py) — displays result
              + animated QA score bars
```

### Agent 1 — Primary Translator

| Property | Value |
|---|---|
| Class | `core.agents.TranslationAgent` |
| Primary Backend | Google Translate via `deep-translator` |
| Fallback Backend | Gemini LLM (`gemini-1.5-flash`) |
| Prompt Source | `core.prompts.PromptLibrary.TRANSLATOR_*` |
| Retry Logic | 3 attempts with exponential back-off |
| Text Chunking | Auto-splits texts > 4 900 chars at sentence boundaries |

### Agent 2 — Quality Analyst

| Property | Value |
|---|---|
| Class | `core.agents.QualityAnalystAgent` |
| Backend | Gemini LLM with `response_mime_type="application/json"` |
| Evaluates | Natural Flow, Contextual Accuracy, Overall Confidence |
| Prompt Source | `core.prompts.PromptLibrary.QA_*` |
| Graceful Degradation | Returns raw translation + neutral scores on failure |
| Toggle | Can be disabled via the GUI switch or `Config.qa_enabled = False` |

---

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/CodeAlpha_Language_Translation_Tool.git
cd CodeAlpha_Language_Translation_Tool
```

### 2. Set Up a Virtual Environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Your API Key

```bash
# Copy the template
cp .env.example .env

# Edit .env and set your key
GEMINI_API_KEY=your_actual_key_here
```

> 💡 Get a free Gemini API key at https://aistudio.google.com/

### 5. Run the Application

```bash
python main.py
```

---

## 🖥️ GUI Feature Reference

| Feature | Description |
|---|---|
| **Source / Target Dropdowns** | 100+ languages; source supports Auto-Detect |
| **⇆ Swap Button** | Swaps both language selection and text content |
| **Char Counter** | Live `0 / 5000` counter; turns red when over limit |
| **Translate Button** | Runs the full 2-agent pipeline; disabled during processing |
| **Ctrl+Enter** | Keyboard shortcut to trigger translation |
| **📋 Copy Button** | Copies the refined translation to clipboard |
| **✕ Clear** | Resets both text areas and the QA panel |
| **Quality Review Toggle** | Enable / disable Agent 2 on the fly |
| **QA Score Bars** | Animated bars for Natural Flow, Contextual Accuracy, Confidence |
| **QA Notes** | Bullet-point summary of changes Agent 2 made |
| **Status Bar** | Real-time pipeline state (Ready / Translating / Error) |
| **API Key Dialog** | Prompts for key at launch if `GEMINI_API_KEY` is not set |

---

## ⚙️ Configuration

All settings live in `core/config.py` and can be overridden via environment variables:

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | *(required)* | Gemini API key |
| `GEMINI_MODEL` | `gemini-1.5-flash` | Model used by both agents |
| `TRANSLATION_PROVIDER` | `google` | Translation backend (`google` only currently) |
| `LOG_LEVEL` | `INFO` | Python logging level |

---

## 🔧 Extending the System

### Add a New Translation Provider

```python
# In api/translator.py
from api.translator import BaseTranslationService, TranslationServiceFactory

class DeepLWrapper(BaseTranslationService):
    def translate(self, text, source, target):
        # ... your implementation
        ...

TranslationServiceFactory.register("deepl", DeepLWrapper)
```

### Swap the LLM Backend

Edit `Config.gemini_model` in `core/config.py` or set the `GEMINI_MODEL` env var:

```bash
GEMINI_MODEL=gemini-1.5-pro  # For higher quality QA at higher cost
```

---

## 🛠️ Module Interaction Diagram

```
main.py
  └─► Config (core/config.py)
        └─► AgentOrchestrator (core/agents.py)
              ├─► TranslationAgent
              │     ├─► GoogleTranslateWrapper (api/translator.py)
              │     │     └─► deep-translator → Google Translate API
              │     └─► Gemini LLM (fallback)
              └─► QualityAnalystAgent
                    └─► Gemini LLM → JSON response

TranslationApp (ui/app.py)
  ├─► LanguageSelector (ui/components.py)
  │     └─► language_codes.py (api/language_codes.py)
  ├─► [Background Thread] → AgentOrchestrator.run()
  ├─► QAReportFrame + ScoreBar (ui/components.py)
  └─► StatusBar + LoadingSpinner (ui/components.py)
```

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `google-generativeai` | Gemini LLM SDK (both agents) |
| `deep-translator` | Google Translate API wrapper |
| `customtkinter` | Modern dark-mode GUI framework |
| `pyperclip` | Cross-platform clipboard operations |
| `python-dotenv` | `.env` file loading |

---

## 📄 License

MIT — free to use, modify, and distribute.

---

*Built for the CodeAlpha Internship Program.*
