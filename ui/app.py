"""
Main CustomTkinter GUI Application for the Language Translation Tool.

Layout (top → bottom):
  ┌─────────────────────────────────────────────┐
  │ Header bar (title + model badge)            │
  ├──────────────────┬──────────────────────────┤
  │  Source Panel    │  Target Panel            │
  │  [Language Drop] │  [Language Drop]         │
  │  [Text Input   ] │  [Text Output   ]        │
  ├──────────────────┴──────────────────────────┤
  │ Action bar: [Translate] [Swap] [Clear] …    │
  ├─────────────────────────────────────────────┤
  │ QA Report Frame (score bars + notes)        │
  ├─────────────────────────────────────────────┤
  │ Status Bar                                   │
  └─────────────────────────────────────────────┘
"""

from __future__ import annotations

import logging
import threading
import tkinter as tk
from typing import Optional

import customtkinter as ctk
import pyperclip

from api.language_codes import get_code, list_languages
from core.agents import AgentOrchestrator, TranslationResult
from core.config import Config
from .components import (
    LanguageSelector,
    LoadingSpinner,
    QAReportFrame,
    StatusBar,
    DashboardCard,
    RecentActivityList,
)
from .styles import COLORS, CORNER_RADIUS, FONTS, PAD

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# Main Application Window
# ─────────────────────────────────────────────────────────────────────────────

class TranslationApp(ctk.CTk):
    """
    Root application window.

    All heavy work (translation pipeline) runs on a daemon thread so the
    GUI never freezes. Results are posted back to the main thread via
    `after(0, callback)`.
    """

    def __init__(self, config: Optional[Config] = None) -> None:
        super().__init__()

        self.config = config or Config()
        self._orchestrator: Optional[AgentOrchestrator] = None
        self._translation_thread: Optional[threading.Thread] = None
        self._is_translating = False
        self._theme_mode = "light"

        self._setup_window()
        self._build_ui()
        self._try_init_orchestrator()

    # ── Window Setup ──────────────────────────────────────────────────────────

    def _setup_window(self) -> None:
        ctk.set_appearance_mode("light")
        ctk.set_default_color_theme("blue")

        self.title(self.config.ui_window_title)
        self.geometry("1180x760")
        self.minsize(1100, 720)
        self.configure(fg_color=COLORS["bg_primary"])

        # Root layout: 2 columns (Sidebar + Main Workspace)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

    # ── UI Construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        # 1. Left Sidebar
        self._build_sidebar()

        # 2. Main Workspace Container Frame
        self._main_workspace = ctk.CTkFrame(self, fg_color="transparent")
        self._main_workspace.grid(row=0, column=1, sticky="nsew")
        self._main_workspace.grid_columnconfigure(0, weight=1)
        self._main_workspace.grid_rowconfigure(2, weight=1)   # Editor panel expands

        # 3. Build subcomponents inside Main Workspace
        self._build_header()
        self._build_stats_grid()
        self._build_editor_panel()
        self._build_bottom_panels()
        self._build_status_bar()

    def _build_sidebar(self) -> None:
        """Create the left navigation sidebar."""
        self._sidebar = ctk.CTkFrame(
            self,
            width=260,
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=0,
        )
        self._sidebar.grid(row=0, column=0, sticky="nsew")
        self._sidebar.grid_propagate(False)

        # 1. Logo section
        logo_frame = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        logo_frame.pack(fill="x", padx=PAD["md"], pady=(PAD["lg"], PAD["lg"]))

        logo_icon = ctk.CTkLabel(
            logo_frame,
            text="T",
            width=42,
            height=42,
            font=("Segoe UI", 20, "bold"),
            text_color="#FFFFFF",
            fg_color=COLORS["accent_blue"],
            corner_radius=CORNER_RADIUS["small"],
        )
        logo_icon.pack(side="left")

        logo_text_frame = ctk.CTkFrame(logo_frame, fg_color="transparent")
        logo_text_frame.pack(side="left", padx=PAD["sm"])

        logo_title = ctk.CTkLabel(
            logo_text_frame,
            text="Translify AI",
            font=FONTS["subheading"],
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        logo_title.pack(anchor="w")

        logo_subtitle = ctk.CTkLabel(
            logo_text_frame,
            text="Premium Translator",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        logo_subtitle.pack(anchor="w")

        # 2. Navigation items
        nav_frame = ctk.CTkFrame(self._sidebar, fg_color="transparent")
        nav_frame.pack(fill="both", expand=True, padx=PAD["md"], pady=PAD["sm"])

        nav_items = ["Dashboard", "Translate", "History", "Analytics", "Settings"]
        for i, item in enumerate(nav_items):
            # Highlight 'Translate' as active since it is our primary work pane!
            is_active = (item == "Translate")
            bg = COLORS["accent_blue"] if is_active else "transparent"
            txt_c = "#FFFFFF" if is_active else COLORS["text_secondary"]
            hover_c = COLORS["accent_blue_hover"] if is_active else COLORS["surface_hover"]
            
            btn = ctk.CTkButton(
                nav_frame,
                text=f"  {item}",
                font=FONTS["sidebar_btn"],
                fg_color=bg,
                text_color=txt_c,
                hover_color=hover_c,
                height=40,
                anchor="w",
                corner_radius=CORNER_RADIUS["small"],
                command=lambda val=item: self._on_sidebar_click(val),
            )
            btn.pack(fill="x", pady=4)

        # 3. Upgrade to Pro Box
        upgrade_box = ctk.CTkFrame(
            self._sidebar,
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        upgrade_box.pack(fill="x", padx=PAD["md"], pady=PAD["md"], side="bottom")

        upgrade_title = ctk.CTkLabel(
            upgrade_box,
            text="Upgrade to Pro",
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        upgrade_title.pack(anchor="w", padx=16, pady=(16, 4))

        upgrade_desc = ctk.CTkLabel(
            upgrade_box,
            text="Unlock unlimited AI translations and premium analytics.",
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            justify="left",
            wraplength=190,
            anchor="w",
        )
        upgrade_desc.pack(anchor="w", padx=16, pady=(0, 12))

        upgrade_btn = ctk.CTkButton(
            upgrade_box,
            text="Upgrade Now",
            font=FONTS["small_bold"],
            fg_color=COLORS["accent_blue"],
            hover_color=COLORS["accent_blue_hover"],
            text_color="#FFFFFF",
            height=36,
            corner_radius=CORNER_RADIUS["small"],
            command=self._on_upgrade_click,
        )
        upgrade_btn.pack(fill="x", padx=16, pady=(0, 16))

    def _on_sidebar_click(self, item: str) -> None:
        logger.info("Sidebar item clicked: %s", item)
        self._status_bar.set_status(f"Navigated to {item} panel (Demo)", COLORS["accent_blue"])

    def _on_upgrade_click(self) -> None:
        logger.info("Upgrade to Pro clicked")
        dialog = ctk.CTkInputDialog(
            text="Translify Pro unlocks unlimited translation memory, fuzzy logic integration, and 10x larger prompt tokens.\n\nEnter promotion code or billing token:",
            title="Translify Pro Upgrade",
        )
        self._status_bar.set_status("Processing Translify Pro request...", COLORS["accent_purple"])

    def _build_header(self) -> None:
        header = ctk.CTkFrame(
            self._main_workspace,
            fg_color=COLORS["bg_secondary"],
            corner_radius=0,
            height=64,
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(0, weight=1)
        header.grid_columnconfigure(1, weight=0)
        header.grid_columnconfigure(2, weight=0)
        header.grid_columnconfigure(3, weight=0)

        # Logo / title
        title_label = ctk.CTkLabel(
            header,
            text="🌐  AI Translation Workspace",
            font=FONTS["heading"],
            text_color=COLORS["text_primary"],
        )
        title_label.grid(row=0, column=0, padx=PAD["lg"], pady=PAD["md"], sticky="w")

        # QA toggle in header
        self._qa_var = tk.BooleanVar(value=True)
        qa_toggle = ctk.CTkSwitch(
            header,
            text="Quality Review",
            variable=self._qa_var,
            font=FONTS["small_bold"],
            text_color=COLORS["text_secondary"],
            button_color=COLORS["accent_blue"],
            progress_color=COLORS["accent_blue"],
            command=self._toggle_qa,
        )
        qa_toggle.grid(row=0, column=1, padx=(0, PAD["md"]), pady=PAD["md"], sticky="e")

        # Theme toggle button
        self._theme_btn = ctk.CTkButton(
            header,
            text="☀️ Light",
            width=90,
            height=28,
            font=FONTS["small_bold"],
            fg_color=COLORS["surface"],
            hover_color=COLORS["surface_hover"],
            text_color=COLORS["text_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["pill"],
            command=self._toggle_theme_mode,
        )
        self._theme_btn.grid(row=0, column=2, padx=(0, PAD["md"]), pady=PAD["md"], sticky="e")

        # Model badge
        model_badge = ctk.CTkLabel(
            header,
            text="⚡ Multi-Agent Pipeline",
            font=FONTS["small_bold"],
            text_color=COLORS["accent_blue"],
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS["pill"],
            padx=14,
            pady=6,
        )
        model_badge.grid(row=0, column=3, padx=PAD["lg"], pady=PAD["md"], sticky="e")

    def _toggle_theme_mode(self) -> None:
        """Switch between light and dark modes dynamically."""
        if self._theme_mode == "dark":
            self._theme_mode = "light"
            ctk.set_appearance_mode("light")
            self._theme_btn.configure(text="☀️ Light")
        else:
            self._theme_mode = "dark"
            ctk.set_appearance_mode("dark")
            self._theme_btn.configure(text="🌙 Dark")

    def _build_stats_grid(self) -> None:
        """Create the stats grid displaying translation counters."""
        stats_frame = ctk.CTkFrame(self._main_workspace, fg_color="transparent")
        stats_frame.grid(row=1, column=0, sticky="ew", padx=PAD["md"], pady=(PAD["sm"], PAD["xs"]))
        stats_frame.columnconfigure((0, 1, 2), weight=1, uniform="stats")

        # Stat 1: Translations
        self._translations_count = 24582
        self._stat_translations = DashboardCard(
            stats_frame,
            title="Translations",
            initial_value=f"{self._translations_count:,}",
        )
        self._stat_translations.grid(row=0, column=0, padx=(0, PAD["sm"]), sticky="ew")

        # Stat 2: AI Accuracy
        self._stat_accuracy = DashboardCard(
            stats_frame,
            title="AI Accuracy",
            initial_value="98.7%",
        )
        self._stat_accuracy.grid(row=0, column=1, padx=PAD["xs"], sticky="ew")

        # Stat 3: Supported Languages
        lang_count = len(list_languages(include_auto=False))
        self._stat_languages = DashboardCard(
            stats_frame,
            title="Languages",
            initial_value=str(lang_count),
        )
        self._stat_languages.grid(row=0, column=2, padx=(PAD["sm"], 0), sticky="ew")

    def _build_editor_panel(self) -> None:
        """Side-by-side input/output text areas."""
        editor = ctk.CTkFrame(self._main_workspace, fg_color="transparent")
        editor.grid(row=2, column=0, sticky="nsew", padx=PAD["md"], pady=PAD["sm"])
        editor.grid_columnconfigure((0, 1), weight=1, uniform="panel")
        editor.grid_rowconfigure(0, weight=1)

        # ── Source (left) ────────────────────────────────────────────────────
        src_card = ctk.CTkFrame(
            editor,
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        src_card.grid(row=0, column=0, sticky="nsew", padx=(0, PAD["sm"]))
        src_card.grid_rowconfigure(1, weight=1)
        src_card.grid_columnconfigure(0, weight=1)

        src_header = ctk.CTkFrame(src_card, fg_color="transparent")
        src_header.grid(row=0, column=0, sticky="ew", padx=PAD["md"], pady=(PAD["md"], 0))
        src_header.grid_columnconfigure(0, weight=1)
        src_header.grid_columnconfigure(1, weight=0)

        ctk.CTkLabel(
            src_header,
            text="Input Text",
            font=FONTS["subheading"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w")

        # Source Language Selector placed in the header directly!
        self._source_selector = LanguageSelector(
            src_header,
            label="",
            values=list_languages(include_auto=True),
            default="Auto-Detect",
        )
        self._source_selector.grid(row=0, column=1, sticky="e")

        self._source_textbox = ctk.CTkTextbox(
            src_card,
            font=FONTS["large_mono"],
            fg_color=COLORS["surface_alt"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_primary"],
            corner_radius=CORNER_RADIUS["small"],
            wrap="word",
            height=180,
        )
        self._source_textbox.grid(
            row=1, column=0, sticky="nsew", padx=PAD["md"], pady=PAD["sm"]
        )
        self._source_textbox.bind("<KeyRelease>", self._on_source_key)

        # Bottom section of input card (Character count & Translate button!)
        src_bottom = ctk.CTkFrame(src_card, fg_color="transparent")
        src_bottom.grid(row=2, column=0, sticky="ew", padx=PAD["md"], pady=(0, PAD["md"]))
        src_bottom.grid_columnconfigure(0, weight=1)

        self._char_count_label = ctk.CTkLabel(
            src_bottom,
            text="0 / 5000 characters",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        )
        self._char_count_label.grid(row=0, column=0, sticky="w")

        # Translate Button inside the input card, exactly as in the React code!
        self._translate_btn = ctk.CTkButton(
            src_bottom,
            text="⟶  Translate",
            width=130,
            height=36,
            font=FONTS["body_bold"],
            fg_color=COLORS["accent_blue"],
            hover_color=COLORS["accent_blue_hover"],
            text_color="#FFFFFF",
            corner_radius=CORNER_RADIUS["button"],
            command=self._start_translation,
        )
        self._translate_btn.grid(row=0, column=1, sticky="e")

        # Placeholder text
        self._set_placeholder()

        # ── Target (right) ───────────────────────────────────────────────────
        tgt_card = ctk.CTkFrame(
            editor,
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        tgt_card.grid(row=0, column=1, sticky="nsew", padx=(PAD["sm"], 0))
        tgt_card.grid_rowconfigure(1, weight=1)
        tgt_card.grid_columnconfigure(0, weight=1)

        tgt_header = ctk.CTkFrame(tgt_card, fg_color="transparent")
        tgt_header.grid(row=0, column=0, sticky="ew", padx=PAD["md"], pady=(PAD["md"], 0))
        tgt_header.grid_columnconfigure(0, weight=1)
        tgt_header.grid_columnconfigure(1, weight=0)

        ctk.CTkLabel(
            tgt_header,
            text="Translated Output",
            font=FONTS["subheading"],
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w")

        # Target Language Selector placed in the header directly!
        self._target_selector = LanguageSelector(
            tgt_header,
            label="",
            values=list_languages(include_auto=False),
            default="Spanish",
        )
        self._target_selector.grid(row=0, column=1, sticky="e")

        self._output_textbox = ctk.CTkTextbox(
            tgt_card,
            font=FONTS["large_mono"],
            fg_color=COLORS["surface_alt"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["accent_green"],
            corner_radius=CORNER_RADIUS["small"],
            wrap="word",
            state="disabled",
            height=180,
        )
        self._output_textbox.grid(
            row=1, column=0, sticky="nsew", padx=PAD["md"], pady=PAD["sm"]
        )

        # Spinner overlay inside output area
        self._spinner = LoadingSpinner(tgt_card, message="Agent 1 translating…")
        self._spinner.grid(row=1, column=0)
        self._spinner.grid_remove()

        # Bottom section of target card (Copy, Export/Clear, AI Improve/Refine buttons)
        tgt_bottom = ctk.CTkFrame(tgt_card, fg_color="transparent")
        tgt_bottom.grid(row=2, column=0, sticky="ew", padx=PAD["md"], pady=(0, PAD["md"]))
        tgt_bottom.grid_columnconfigure((0, 1, 2), weight=0)
        tgt_bottom.grid_columnconfigure(3, weight=1)

        self._copy_btn = ctk.CTkButton(
            tgt_bottom,
            text="📋 Copy",
            width=80,
            height=36,
            font=FONTS["small_bold"],
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["accent_blue"],
            text_color=COLORS["text_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["small"],
            command=self._copy_translation,
        )
        self._copy_btn.grid(row=0, column=0, padx=(0, PAD["xs"]))

        # Clear button
        self._clear_btn = ctk.CTkButton(
            tgt_bottom,
            text="✕  Clear",
            width=80,
            height=36,
            font=FONTS["small_bold"],
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["accent_red"],
            text_color=COLORS["text_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["small"],
            command=self._clear_all,
        )
        self._clear_btn.grid(row=0, column=1, padx=PAD["xs"])

        # Swap button placed elegantly in the target bottom toolbar!
        self._swap_btn = ctk.CTkButton(
            tgt_bottom,
            text="⇆ Swap",
            width=80,
            height=36,
            font=FONTS["small_bold"],
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["accent_blue"],
            text_color=COLORS["text_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["small"],
            command=self._swap_languages,
        )
        self._swap_btn.grid(row=0, column=2, padx=PAD["xs"])

        # AI Improve button
        self._improve_btn = ctk.CTkButton(
            tgt_bottom,
            text="✨ AI Improve",
            width=110,
            height=36,
            font=FONTS["body_bold"],
            fg_color=COLORS["accent_green"],
            hover_color=COLORS["accent_green"],
            text_color="#FFFFFF",
            corner_radius=CORNER_RADIUS["button"],
            command=self._start_translation,
        )
        self._improve_btn.grid(row=0, column=3, sticky="e")

        # Bind Ctrl+Enter
        self.bind("<Control-Return>", lambda _e: self._start_translation())

    def _build_bottom_panels(self) -> None:
        """Create the bottom grid with Recent Activity (left) and QA Report (right)."""
        bottom_grid = ctk.CTkFrame(self._main_workspace, fg_color="transparent")
        bottom_grid.grid(row=3, column=0, sticky="ew", padx=PAD["md"], pady=(0, PAD["sm"]))
        bottom_grid.columnconfigure(0, weight=2, uniform="bottom")
        bottom_grid.columnconfigure(1, weight=1, uniform="bottom")

        self._activity_list = RecentActivityList(bottom_grid)
        self._activity_list.grid(row=0, column=0, padx=(0, PAD["sm"]), sticky="nsew")

        self._qa_frame = QAReportFrame(bottom_grid, border_color=COLORS["border"], border_width=1)
        self._qa_frame.grid(row=0, column=1, padx=(PAD["sm"], 0), sticky="nsew")

    def _build_status_bar(self) -> None:
        self._status_bar = StatusBar(self._main_workspace)
        self._status_bar.grid(row=4, column=0, sticky="ew")

    # ── Orchestrator Initialization ───────────────────────────────────────────

    def _try_init_orchestrator(self) -> None:
        """Initialize the AgentOrchestrator; show an error dialog if it fails."""
        try:
            self.config.validate()
            self._orchestrator = AgentOrchestrator(self.config)
            self._status_bar.set_ready()
        except ValueError as exc:
            self._status_bar.set_error(str(exc))
            self._show_api_key_dialog(str(exc))

    def _show_api_key_dialog(self, message: str) -> None:
        """Show a modal dialog asking for the GEMINI_API_KEY."""
        dialog = ctk.CTkInputDialog(
            text=(
                f"{message}\n\n"
                "Enter your Gemini API key to continue\n"
                "(get one at https://aistudio.google.com/):"
            ),
            title="API Key Required",
        )
        key = dialog.get_input()
        if key and key.strip():
            self.config.gemini_api_key = key.strip()
            try:
                self._orchestrator = AgentOrchestrator(self.config)
                self._status_bar.set_ready()
            except Exception as exc:
                self._status_bar.set_error(f"Invalid key: {exc}")
        else:
            self._status_bar.set_error("No API key provided — translation disabled.")

    # ── Translation Pipeline ──────────────────────────────────────────────────

    def _start_translation(self) -> None:
        if self._is_translating:
            return

        text = self._get_source_text()
        if not text:
            self._status_bar.set_error("Please enter some text to translate.")
            return

        if len(text) > self.config.max_input_chars:
            self._status_bar.set_error(
                f"Text exceeds {self.config.max_input_chars} character limit."
            )
            return

        if self._orchestrator is None:
            self._try_init_orchestrator()
            if self._orchestrator is None:
                return

        source_display = self._source_selector.get()
        target_display = self._target_selector.get()

        try:
            source_code = get_code(source_display)
            target_code = get_code(target_display)
        except ValueError as exc:
            self._status_bar.set_error(str(exc))
            return

        self._set_translating_state(True)

        self._translation_thread = threading.Thread(
            target=self._run_pipeline,
            args=(text, source_code, target_code),
            daemon=True,
        )
        self._translation_thread.start()

    def _run_pipeline(self, text: str, source: str, target: str) -> None:
        """Run in background thread — posts result to main thread via after()."""
        try:
            result = self._orchestrator.run(text, source, target)
        except Exception as exc:
            logger.exception("Unexpected pipeline error")
            result = None
            self.after(0, lambda: self._on_pipeline_error(str(exc)))
            return

        self.after(0, lambda: self._on_pipeline_complete(result))

    def _on_pipeline_complete(self, result: TranslationResult) -> None:
        self._set_translating_state(False)

        if not result.success:
            self._status_bar.set_error(result.error or "Unknown error")
            self._output_textbox.configure(state="normal")
            self._output_textbox.delete("1.0", "end")
            self._output_textbox.insert("1.0", f"⚠ Error: {result.error}")
            self._output_textbox.configure(state="disabled")
            return

        # Update output box
        self._output_textbox.configure(state="normal")
        self._output_textbox.delete("1.0", "end")
        self._output_textbox.insert("1.0", result.refined_translation)
        self._output_textbox.configure(state="disabled")

        # Update QA panel
        if self.config.qa_enabled:
            self._qa_frame.update_scores(
                flow=result.natural_flow_score,
                accuracy=result.contextual_accuracy_score,
                confidence=result.confidence,
                notes=result.changes_summary,
                elapsed=result.elapsed_seconds,
            )

        # Update Stats & Activity List
        self._translations_count += 1
        self._stat_translations.update_value(f"{self._translations_count:,}")

        source_display = self._source_selector.get()
        target_display = self._target_selector.get()
        self._activity_list.add_item(
            direction=f"{source_display} → {target_display}",
            description="AI-enhanced translation completed.",
            time_str="Just now"
        )

        self._status_bar.set_ready()

    def _on_pipeline_error(self, message: str) -> None:
        self._set_translating_state(False)
        self._status_bar.set_error(message)

    # ── UI Helpers ────────────────────────────────────────────────────────────

    def _set_translating_state(self, active: bool) -> None:
        self._is_translating = active
        self._translate_btn.configure(
            state="disabled" if active else "normal",
            text="⟳  Translating…" if active else "⟶  Translate",
        )
        if active:
            self._spinner.grid()
            self._spinner.start()
            self._status_bar.set_translating()
            self._qa_frame.reset()
        else:
            self._spinner.stop()
            self._spinner.grid_remove()

    def _get_source_text(self) -> str:
        text = self._source_textbox.get("1.0", "end-1c").strip()
        # Remove placeholder
        placeholder = "Type or paste text here…"
        if text == placeholder:
            return ""
        return text

    def _set_placeholder(self) -> None:
        placeholder = "Type or paste text here…"
        self._source_textbox.insert("1.0", placeholder)
        self._source_textbox.configure(text_color=COLORS["text_disabled"])

        def on_focus_in(_event):
            self._source_textbox.configure(border_color=COLORS["border_focus"])
            if self._source_textbox.get("1.0", "end-1c") == placeholder:
                self._source_textbox.delete("1.0", "end")
                self._source_textbox.configure(text_color=COLORS["text_primary"])

        def on_focus_out(_event):
            self._source_textbox.configure(border_color=COLORS["border"])
            if not self._source_textbox.get("1.0", "end-1c").strip():
                self._source_textbox.insert("1.0", placeholder)
                self._source_textbox.configure(text_color=COLORS["text_disabled"])

        self._source_textbox.bind("<FocusIn>", on_focus_in)
        self._source_textbox.bind("<FocusOut>", on_focus_out)

    def _on_source_key(self, _event=None) -> None:
        text = self._source_textbox.get("1.0", "end-1c")
        count = len(text)
        limit = self.config.max_input_chars
        color = COLORS["accent_red"] if count > limit else COLORS["text_muted"]
        self._char_count_label.configure(
            text=f"{count} / {limit}", text_color=color
        )

    def _swap_languages(self) -> None:
        """Swap source ↔ target language and transpose text content."""
        src_lang = self._source_selector.get()
        tgt_lang = self._target_selector.get()

        if src_lang == "Auto-Detect":
            return  # Cannot swap when source is auto-detect

        src_text = self._get_source_text()
        tgt_text = self._output_textbox.get("1.0", "end-1c")

        self._source_selector.set(tgt_lang)
        self._target_selector.set(src_lang)

        self._source_textbox.delete("1.0", "end")
        self._source_textbox.configure(text_color=COLORS["text_primary"])
        self._source_textbox.insert("1.0", tgt_text)

        self._output_textbox.configure(state="normal")
        self._output_textbox.delete("1.0", "end")
        self._output_textbox.insert("1.0", src_text)
        self._output_textbox.configure(state="disabled")

        self._qa_frame.reset()

    def _clear_all(self) -> None:
        self._source_textbox.delete("1.0", "end")
        self._set_placeholder()
        self._output_textbox.configure(state="normal")
        self._output_textbox.delete("1.0", "end")
        self._output_textbox.configure(state="disabled")
        self._qa_frame.reset()
        self._char_count_label.configure(text="0 / 5000")
        self._status_bar.set_ready()

    def _copy_translation(self) -> None:
        text = self._output_textbox.get("1.0", "end-1c")
        if text:
            try:
                pyperclip.copy(text)
                self._copy_btn.configure(text="✓ Copied!")
                self.after(2000, lambda: self._copy_btn.configure(text="📋 Copy"))
            except Exception:
                self._status_bar.set_error("Clipboard copy failed.")

    def _toggle_qa(self) -> None:
        enabled = self._qa_var.get()
        self.config.qa_enabled = enabled
        if self._orchestrator:
            from core.agents import QualityAnalystAgent
            self._orchestrator.qa_agent = (
                QualityAnalystAgent(self.config) if enabled else None
            )
        if not enabled:
            self._qa_frame.reset()
