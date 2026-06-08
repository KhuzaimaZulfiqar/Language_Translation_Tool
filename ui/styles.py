"""
Design tokens and style constants for the Translation Tool GUI.

All component files import from here to ensure visual consistency.
Edit this file to retheme the entire application.
"""

# ─────────────────────────────────────────────────────────────────────────────
# Color Palette  (Premium obsidian dark mode with glowing indigo accents)
# ─────────────────────────────────────────────────────────────────────────────

COLORS: dict[str, tuple[str, str]] = {
    # Backgrounds (Light mode, Dark mode)
    "bg_primary":       ("#F1F5F9", "#0B0F19"),   # Slate-100 vs Deep Space Navy
    "bg_secondary":     ("#FFFFFF", "#111827"),   # Pure White Panel vs Slate-900 Card
    "surface":          ("#F8FAFC", "#1F2937"),   # Elevated Slate-50 vs Medium-gray surface
    "surface_alt":      ("#FFFFFF", "#0F172A"),   # Clean Input Area vs Dark Input Area
    "surface_hover":    ("#E2E8F0", "#374151"),   # Hover state for interactive items

    # Borders
    "border":           ("#E2E8F0", "#1F2937"),   # Delicate Slate-200 border vs Dark border
    "border_focus":     ("#4F46E5", "#6366F1"),   # Vibrant macOS Indigo vs Glowing Indigo

    # Text
    "text_primary":     ("#0F172A", "#F9FAFB"),   # Slate-900 vs Pearl white
    "text_secondary":   ("#475569", "#CBD5E1"),   # Slate-600 vs Slate-300
    "text_muted":       ("#64748B", "#94A3B8"),   # Slate-500 vs Slate-400
    "text_disabled":    ("#94A3B8", "#4B5563"),   # Slate-400 vs Slate-600

    # Accents
    "accent_blue":       ("#4F46E5", "#6366F1"),   # Premium Indigo/Blue primary accent
    "accent_blue_hover": ("#4338CA", "#4F46E5"),   # Deeper Indigo hover state
    "accent_green":      ("#059669", "#10B981"),   # Vibrant Emerald for natural flow & output
    "accent_purple":     ("#7C3AED", "#8B5CF6"),   # Modern Royal Violet for accuracy & badges
    "accent_red":        ("#E11D48", "#F43F5E"),   # Soft Rose Red for errors & destructive acts
    "accent_amber":      ("#D97706", "#F59E0B"),   # Warm Amber warning color

    # Gradients (used as solid colors in CTk; real gradients via canvas)
    "gradient_start":   ("#4F46E5", "#6366F1"),
    "gradient_end":     ("#7C3AED", "#8B5CF6"),
}

# ─────────────────────────────────────────────────────────────────────────────
# Typography (Premium, clean typographic scale)
# ─────────────────────────────────────────────────────────────────────────────

FONTS: dict[str, tuple] = {
    "heading":       ("Segoe UI", 22, "bold"),      # Clean, standard system sans-serif
    "subheading":    ("Segoe UI", 14, "bold"),      # High readability
    "body":          ("Segoe UI", 12),              # Consistent body sizing
    "body_bold":     ("Segoe UI", 12, "bold"),
    "small":         ("Segoe UI", 10),
    "small_bold":    ("Segoe UI", 10, "bold"),
    "mono":          ("Consolas", 11),              # Highly precise developer font for text areas
    "large_mono":    ("Consolas", 12),
    "hero":          ("Segoe UI", 26, "bold"),
    "stat_val":      ("Segoe UI", 28, "bold"),      # Stat counter numbers
    "sidebar_btn":   ("Segoe UI", 12, "bold"),     # Sidebar navigation buttons
}

# ─────────────────────────────────────────────────────────────────────────────
# Spacing & Layout
# ─────────────────────────────────────────────────────────────────────────────

PAD: dict[str, int] = {
    "xs": 4,
    "sm": 8,
    "md": 16,
    "lg": 24,
    "xl": 32,
}

CORNER_RADIUS: dict[str, int] = {
    "card":    14,
    "button":   10,
    "input":    10,
    "small":    8,
    "pill":    24,
}

# ─────────────────────────────────────────────────────────────────────────────
# CustomTkinter Theme Configuration
# ─────────────────────────────────────────────────────────────────────────────

CTK_THEME: dict = {
    "CTk": {
        "fg_color": COLORS["bg_primary"],
    },
    "CTkFrame": {
        "fg_color": COLORS["bg_secondary"],
        "border_color": COLORS["border"],
    },
    "CTkButton": {
        "fg_color": COLORS["accent_blue"],
        "hover_color": COLORS["accent_blue_hover"],
        "text_color": ("#FFFFFF", "#FFFFFF"),
        "corner_radius": CORNER_RADIUS["button"],
    },
    "CTkTextbox": {
        "fg_color": COLORS["surface_alt"],
        "text_color": COLORS["text_primary"],
        "border_color": COLORS["border"],
    },
}
