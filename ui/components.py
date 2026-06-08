"""
Reusable CustomTkinter UI components for the Translation Tool.

Components:
  • ScoreBar         – animated horizontal score bar (0–100%)
  • MetricPanel      – card displaying a numeric metric with a label
  • QAReportFrame    – full QA metrics panel (flow, accuracy, confidence)
  • StatusBar        – bottom-of-window status message strip
  • LoadingSpinner   – animated "translating…" overlay
  • LanguageSelector – labeled dropdown for language selection
"""

from __future__ import annotations

import threading
import tkinter as tk
from typing import Callable

import customtkinter as ctk

from .styles import COLORS, FONTS, CORNER_RADIUS, PAD


# ─────────────────────────────────────────────────────────────────────────────
# Score Bar
# ─────────────────────────────────────────────────────────────────────────────

class ScoreBar(ctk.CTkFrame):
    """Animated horizontal bar that fills from 0 → value over ~600ms."""

    def __init__(
        self,
        master,
        label: str,
        color: str = COLORS["accent_blue"],
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self._target = 0.0
        self._current = 0.0
        self._color = color
        self._animating = False

        self._label = ctk.CTkLabel(
            self, text=label, font=FONTS["small"], text_color=COLORS["text_muted"]
        )
        self._label.pack(anchor="w")

        self._bar_bg = ctk.CTkFrame(
            self,
            height=8,
            fg_color=COLORS["surface_alt"],
            corner_radius=4,
        )
        self._bar_bg.pack(fill="x", pady=(2, 4))

        self._bar_fill = ctk.CTkFrame(
            self._bar_bg,
            height=8,
            fg_color=color,
            corner_radius=4,
            width=0,
        )
        self._bar_fill.place(x=0, y=0, relheight=1.0, relwidth=0.0)

        self._pct_label = ctk.CTkLabel(
            self, text="—", font=FONTS["small_bold"], text_color=color
        )
        self._pct_label.pack(anchor="e")

    def set_value(self, value: float) -> None:
        """Set score to *value* (0.0 – 1.0) and animate the bar."""
        self._target = max(0.0, min(1.0, value))
        self._current = 0.0
        if not self._animating:
            self._animate()

    def _animate(self) -> None:
        self._animating = True
        step = 0.04
        self._current = min(self._current + step, self._target)
        self._bar_fill.place(relwidth=self._current)
        pct = int(self._current * 100)
        self._pct_label.configure(text=f"{pct}%")

        if self._current < self._target:
            self.after(16, self._animate)   # ~60fps
        else:
            self._animating = False


# ─────────────────────────────────────────────────────────────────────────────
# QA Report Frame
# ─────────────────────────────────────────────────────────────────────────────

class QAReportFrame(ctk.CTkFrame):
    """
    Panel showing three animated score bars and a QA notes section.
    Appears below the translation output.
    """

    def __init__(self, master, **kwargs) -> None:
        super().__init__(
            master,
            fg_color=COLORS["surface"],
            corner_radius=CORNER_RADIUS["card"],
            **kwargs,
        )

        header = ctk.CTkLabel(
            self,
            text="🔍  Quality Analysis Report",
            font=FONTS["subheading"],
            text_color=COLORS["text_primary"],
        )
        header.pack(anchor="w", padx=PAD["md"], pady=(PAD["md"], PAD["sm"]))

        # Divider
        ctk.CTkFrame(self, height=1, fg_color=COLORS["border"]).pack(
            fill="x", padx=PAD["md"], pady=(0, PAD["sm"])
        )

        bars_frame = ctk.CTkFrame(self, fg_color="transparent")
        bars_frame.pack(fill="x", padx=PAD["md"], pady=(0, PAD["sm"]))
        bars_frame.columnconfigure((0, 1, 2), weight=1, uniform="bar")

        self._flow_bar = ScoreBar(bars_frame, "Natural Flow", COLORS["accent_green"])
        self._flow_bar.grid(row=0, column=0, padx=(0, PAD["sm"]), sticky="ew")

        self._accuracy_bar = ScoreBar(
            bars_frame, "Contextual Accuracy", COLORS["accent_purple"]
        )
        self._accuracy_bar.grid(row=0, column=1, padx=PAD["xs"], sticky="ew")

        self._confidence_bar = ScoreBar(
            bars_frame, "Overall Confidence", COLORS["accent_blue"]
        )
        self._confidence_bar.grid(row=0, column=2, padx=(PAD["sm"], 0), sticky="ew")

        # QA notes
        notes_label = ctk.CTkLabel(
            self,
            text="QA Notes",
            font=FONTS["small_bold"],
            text_color=COLORS["text_muted"],
        )
        notes_label.pack(anchor="w", padx=PAD["md"])

        self._notes_text = ctk.CTkTextbox(
            self,
            height=70,
            font=FONTS["mono"],
            fg_color=COLORS["surface_alt"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_secondary"],
            corner_radius=CORNER_RADIUS["small"],
            wrap="word",
        )
        self._notes_text.pack(fill="x", padx=PAD["md"], pady=(PAD["xs"], PAD["md"]))
        self._notes_text.configure(state="disabled")

        # Time label
        self._time_label = ctk.CTkLabel(
            self,
            text="",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="e",
        )
        self._time_label.pack(anchor="e", padx=PAD["md"], pady=(0, PAD["sm"]))

    def update_scores(
        self,
        flow: float,
        accuracy: float,
        confidence: float,
        notes: str,
        elapsed: float = 0.0,
    ) -> None:
        self._flow_bar.set_value(flow)
        self._accuracy_bar.set_value(accuracy)
        self._confidence_bar.set_value(confidence)

        self._notes_text.configure(state="normal")
        self._notes_text.delete("1.0", "end")
        self._notes_text.insert("1.0", notes or "No changes were necessary.")
        self._notes_text.configure(state="disabled")

        if elapsed:
            self._time_label.configure(text=f"⏱  Completed in {elapsed:.2f}s")

    def reset(self) -> None:
        self._flow_bar.set_value(0)
        self._accuracy_bar.set_value(0)
        self._confidence_bar.set_value(0)
        self._notes_text.configure(state="normal")
        self._notes_text.delete("1.0", "end")
        self._notes_text.configure(state="disabled")
        self._time_label.configure(text="")


# ─────────────────────────────────────────────────────────────────────────────
# Status Bar
# ─────────────────────────────────────────────────────────────────────────────

class StatusBar(ctk.CTkFrame):
    """Thin status strip at the bottom of the window."""

    def __init__(self, master, **kwargs) -> None:
        super().__init__(
            master,
            height=28,
            fg_color=COLORS["surface_alt"],
            corner_radius=0,
            **kwargs,
        )
        self._label = ctk.CTkLabel(
            self,
            text="Ready",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self._label.pack(side="left", padx=PAD["md"])

        self._right_label = ctk.CTkLabel(
            self,
            text="CodeAlpha Language Translation Tool",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="e",
        )
        self._right_label.pack(side="right", padx=PAD["md"])

    def set_status(self, message: str, color: str = COLORS["text_muted"]) -> None:
        self._label.configure(text=message, text_color=color)

    def set_ready(self) -> None:
        self.set_status("✓  Ready", COLORS["accent_green"])

    def set_translating(self) -> None:
        self.set_status("⟳  Translating…", COLORS["accent_blue"])

    def set_error(self, message: str) -> None:
        self.set_status(f"✗  {message}", COLORS["accent_red"])


# ─────────────────────────────────────────────────────────────────────────────
# Loading Spinner (text-based)
# ─────────────────────────────────────────────────────────────────────────────

class LoadingSpinner(ctk.CTkLabel):
    """Animated spinner label that shows while translation is in progress."""

    _FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

    def __init__(self, master, message: str = "Translating…", **kwargs) -> None:
        super().__init__(
            master,
            text="",
            font=FONTS["body"],
            text_color=COLORS["accent_blue"],
            **kwargs,
        )
        self._message = message
        self._frame_idx = 0
        self._running = False

    def start(self) -> None:
        self._running = True
        self._tick()

    def stop(self) -> None:
        self._running = False
        self.configure(text="")

    def _tick(self) -> None:
        if not self._running:
            return
        frame = self._FRAMES[self._frame_idx % len(self._FRAMES)]
        self.configure(text=f"{frame}  {self._message}")
        self._frame_idx += 1
        self.after(80, self._tick)


# ─────────────────────────────────────────────────────────────────────────────
# Language Selector
# ─────────────────────────────────────────────────────────────────────────────

# ─────────────────────────────────────────────────────────────────────────────
# Searchable Dropdown Popup & Language Selector
# ─────────────────────────────────────────────────────────────────────────────

class SearchableDropdownPopup(ctk.CTkToplevel):
    """
    A custom searchable, scrollable dropdown popup window.
    Positions itself relative to the button that triggered it, supports fuzzy search,
    custom scrollbar style, and robust mouse-wheel scroll forwarding.
    """
    def __init__(
        self,
        master_button: ctk.CTkButton,
        values: list[str],
        current_value: str,
        callback: Callable[[str], None]
    ) -> None:
        super().__init__()
        self.master_button = master_button
        self.values = values
        self.callback = callback
        self.current_value = current_value
        
        # Configure window: borderless window popover
        self.overrideredirect(True)
        
        # Style setup
        self.configure(fg_color=COLORS["bg_secondary"])
        
        # Keep on top
        self.attributes("-topmost", True)
        
        # Main layout container with thin premium border
        self.border_frame = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
        )
        self.border_frame.pack(fill="both", expand=True)
        
        # Search Container
        search_container = ctk.CTkFrame(self.border_frame, fg_color="transparent")
        search_container.pack(fill="x", padx=10, pady=(10, 6))
        
        # Real-time search string variable
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._on_search_change)
        
        self.search_entry = ctk.CTkEntry(
            search_container,
            textvariable=self.search_var,
            placeholder_text="🔍 Search language...",
            font=FONTS["body"],
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            text_color=COLORS["text_primary"],
            placeholder_text_color=COLORS["text_muted"],
            height=38,
            corner_radius=CORNER_RADIUS["input"]
        )
        self.search_entry.pack(fill="x")
        
        # Scrollable container for list of items
        self.scroll_frame = ctk.CTkScrollableFrame(
            self.border_frame,
            fg_color="transparent",
            scrollbar_button_color=COLORS["accent_blue"],
            scrollbar_button_hover_color=COLORS["accent_blue_hover"],
            corner_radius=CORNER_RADIUS["small"],
            height=200
        )
        self.scroll_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # Populate buttons once to avoid latency when filtering
        self.buttons: dict[str, ctk.CTkButton] = {}
        self._create_all_buttons()
        self._populate_list()
        
        # Setup specific scrolling event handlers recursively
        self._setup_scrolling()
        
        # Handle position
        self._reposition()
        
        # Bind focus out to close
        self.bind("<FocusOut>", self._on_focus_out)
        self.search_entry.bind("<FocusOut>", self._on_focus_out)
        
        # Bind mouse enter to grab focus for scrolling automatically on hover
        self.bind("<Enter>", lambda e: self._grab_focus())
        self.scroll_frame.bind("<Enter>", lambda e: self._grab_focus())
        
        # Bind window moves to auto-close popup
        root = self.master_button.winfo_toplevel()
        self._root_bind_id = root.bind("<Configure>", lambda e: self._on_root_configure(), add="+")
        
        # Grab local focus immediately
        self.after(10, self._grab_focus)

    def _setup_scrolling(self) -> None:
        """Bind scroll wheel events recursively to the entire popup and all its children."""
        self._bind_mousewheel_recursive(self)

    def _bind_mousewheel_recursive(self, widget) -> None:
        try:
            widget.bind("<MouseWheel>", self._forward_mousewheel, add="+")
            widget.bind("<Button-4>", self._forward_mousewheel, add="+")
            widget.bind("<Button-5>", self._forward_mousewheel, add="+")
        except Exception:
            pass
        for child in widget.winfo_children():
            self._bind_mousewheel_recursive(child)

    def _forward_mousewheel(self, event) -> None:
        try:
            canvas = self.scroll_frame._parent_canvas
            if event.num == 4:
                canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                canvas.yview_scroll(1, "units")
            else:
                if hasattr(event, "delta") and event.delta:
                    canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        except Exception:
            pass

    def _create_all_buttons(self) -> None:
        for val in self.values:
            is_selected = (val == self.current_value)
            fg = COLORS["accent_blue"] if is_selected else "transparent"
            txt_color = "#FFFFFF" if is_selected else COLORS["text_primary"]
            hover = COLORS["accent_blue_hover"] if is_selected else COLORS["surface"]
            
            btn = ctk.CTkButton(
                self.scroll_frame,
                text=val,
                anchor="w",
                font=FONTS["body_bold"] if is_selected else FONTS["body"],
                fg_color=fg,
                text_color=txt_color,
                hover_color=hover,
                height=32,
                corner_radius=CORNER_RADIUS["small"],
                command=lambda v=val: self._select_value(v)
            )
            self.buttons[val] = btn

    def _populate_list(self, query: str = "") -> None:
        query = query.strip().lower()
        for val in self.values:
            btn = self.buttons[val]
            if not query or query in val.lower():
                btn.pack(fill="x", pady=1)
            else:
                btn.pack_forget()

    def _on_search_change(self, *args) -> None:
        query = self.search_var.get()
        self._populate_list(query)

    def _select_value(self, value: str) -> None:
        self.callback(value)
        self.withdraw()
        self.destroy()

    def _grab_focus(self) -> None:
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
            self.search_entry.focus_force()
        except Exception:
            pass



    def _reposition(self) -> None:
        self.master_button.update_idletasks()
        
        # Absolute button coords
        x = self.master_button.winfo_rootx()
        y = self.master_button.winfo_rooty()
        w = self.master_button.winfo_width()
        h = self.master_button.winfo_height()
        
        popup_w = max(w, 280)
        popup_h = 300
        
        # Below the button
        popup_x = x
        popup_y = y + h + 4
        
        # Keep inside screen boundaries
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        
        if popup_x + popup_w > screen_w:
            popup_x = screen_w - popup_w - 10
        if popup_y + popup_h > screen_h:
            popup_y = y - popup_h - 4  # Display above if no space below
            
        self.geometry(f"{popup_w}x{popup_h}+{popup_x}+{popup_y}")

    def _on_focus_out(self, event=None) -> None:
        self.after(100, self._check_focus)

    def _check_focus(self) -> None:
        try:
            focused = self.focus_get()
            if focused is None or (focused != self and not self._is_child_of(focused, self)):
                self.withdraw()
                self.destroy()
        except Exception:
            self.destroy()

    def _is_child_of(self, child, parent) -> bool:
        temp = child
        while temp is not None:
            if temp == parent:
                return True
            try:
                temp = temp.master
            except AttributeError:
                break
        return False

    def _on_root_configure(self) -> None:
        self.withdraw()
        self.destroy()

    def destroy(self) -> None:
        try:
            root = self.master_button.winfo_toplevel()
            root.unbind("<Configure>", self._root_bind_id)
        except Exception:
            pass
        super().destroy()


class LanguageSelector(ctk.CTkFrame):
    """Labeled custom button that opens a beautiful searchable dropdown popover."""

    def __init__(
        self,
        master,
        label: str,
        values: list[str],
        default: str = "",
        command: Callable | None = None,
        **kwargs,
    ) -> None:
        super().__init__(master, fg_color="transparent", **kwargs)
        self.values = values
        self.command = command
        self._current_value = default or (values[0] if values else "")

        # Top label
        ctk.CTkLabel(
            self, text=label, font=FONTS["small_bold"], text_color=COLORS["text_muted"]
        ).pack(anchor="w", pady=(0, 4))

        # Modern selector button that acts like a select element
        self._button = ctk.CTkButton(
            self,
            text=f"{self._current_value}      ▼",
            font=FONTS["body_bold"],
            fg_color=COLORS["surface_alt"],
            hover_color=COLORS["surface_hover"],
            border_color=COLORS["border"],
            border_width=1,
            text_color=COLORS["text_primary"],
            corner_radius=CORNER_RADIUS["input"],
            height=38,
            anchor="w",
            command=self._on_click,
        )
        self._button.pack(fill="x")

    def _on_click(self) -> None:
        # Create and open the searchable popover dropdown
        SearchableDropdownPopup(
            master_button=self._button,
            values=self.values,
            current_value=self._current_value,
            callback=self._on_select,
        )

    def _on_select(self, value: str) -> None:
        self._current_value = value
        self._button.configure(text=f"{value}      ▼")
        if self.command:
            self.command(value)

    def get(self) -> str:
        return self._current_value

    def set(self, value: str) -> None:
        self._current_value = value
        self._button.configure(text=f"{value}      ▼")


# ─────────────────────────────────────────────────────────────────────────────
# Dashboard Card Component
# ─────────────────────────────────────────────────────────────────────────────

class DashboardCard(ctk.CTkFrame):
    """
    A premium card displaying a statistical metric (e.g. Translations count).
    Has responsive background, clean borders, and big bold gradient-like text.
    """
    def __init__(self, master, title: str, initial_value: str, **kwargs) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
            **kwargs,
        )
        
        self.columnconfigure(0, weight=1)
        self.rowconfigure((0, 1), weight=1)

        self._title_label = ctk.CTkLabel(
            self,
            text=title.upper(),
            font=FONTS["small_bold"],
            text_color=COLORS["text_muted"],
            anchor="w",
        )
        self._title_label.grid(row=0, column=0, padx=20, pady=(18, 4), sticky="ew")

        self._value_label = ctk.CTkLabel(
            self,
            text=initial_value,
            font=FONTS["stat_val"],
            text_color=COLORS["accent_blue"],
            anchor="w",
        )
        self._value_label.grid(row=1, column=0, padx=20, pady=(0, 18), sticky="ew")

    def update_value(self, value: str) -> None:
        self._value_label.configure(text=value)


# ─────────────────────────────────────────────────────────────────────────────
# Recent Activity List Component
# ─────────────────────────────────────────────────────────────────────────────

class RecentActivityList(ctk.CTkFrame):
    """
    A premium scrollable list showing the translation history.
    """
    def __init__(self, master, **kwargs) -> None:
        super().__init__(
            master,
            fg_color=COLORS["bg_secondary"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["card"],
            **kwargs,
        )

        # Header Title
        header = ctk.CTkLabel(
            self,
            text="Recent Activity",
            font=FONTS["subheading"],
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        header.pack(anchor="w", padx=20, pady=(18, 12))

        # Divider line
        ctk.CTkFrame(self, height=1, fg_color=COLORS["border"]).pack(
            fill="x", padx=20, pady=(0, 10)
        )

        # Scrollable container inside the frame
        self._scroll_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            height=140,  # Sleek height for layout
        )
        self._scroll_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        self._items = []

        # Populate with initial items
        self.add_item("English → Spanish", "Translated via Gemini pipeline.", "Just now")
        self.add_item("Spanish → English", "Contextual flow check passed.", "12 min ago")
        self.add_item("English → Urdu", "AI translation completed.", "1 hr ago")

    def add_item(self, direction: str, description: str, time_str: str) -> None:
        """Add a dynamic history card to the scroll list."""
        item_card = ctk.CTkFrame(
            self._scroll_frame,
            fg_color=COLORS["surface"],
            border_color=COLORS["border"],
            border_width=1,
            corner_radius=CORNER_RADIUS["small"],
        )
        item_card.pack(fill="x", pady=4, padx=5)

        item_card.grid_columnconfigure(0, weight=1)
        item_card.grid_columnconfigure(1, weight=0)

        # Content frame (direction & description)
        content_frame = ctk.CTkFrame(item_card, fg_color="transparent")
        content_frame.grid(row=0, column=0, padx=14, pady=8, sticky="ew")

        dir_lbl = ctk.CTkLabel(
            content_frame,
            text=direction,
            font=FONTS["body_bold"],
            text_color=COLORS["text_primary"],
            anchor="w",
        )
        dir_lbl.pack(anchor="w")

        desc_lbl = ctk.CTkLabel(
            content_frame,
            text=description,
            font=FONTS["small"],
            text_color=COLORS["text_secondary"],
            anchor="w",
        )
        desc_lbl.pack(anchor="w", pady=(1, 0))

        # Time badge
        time_lbl = ctk.CTkLabel(
            item_card,
            text=time_str,
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
            anchor="e",
        )
        time_lbl.grid(row=0, column=1, padx=14, pady=8, sticky="e")

        # Keep track of card
        self._items.insert(0, item_card)
        if len(self._items) > 10:
            removed = self._items.pop()
            removed.destroy()

