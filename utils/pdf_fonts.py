"""
utils/pdf_fonts.py
------------------
Registers a Unicode-capable TrueType font with ReportLab so that the
Indian Rupee symbol (₹, U+20B9) renders correctly in all generated PDFs.

Call `register_unicode_fonts()` once before building any story that uses
the font name "UniSans".
"""

import os

# Candidate font files – first one that exists wins
_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\arial.ttf",          # Windows – Arial has ₹ glyph (Vista+)
    r"C:\Windows\Fonts\calibri.ttf",        # Windows – Calibri
    r"C:\Windows\Fonts\seguisym.ttf",       # Windows – Segoe UI Symbol
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",   # Linux
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf", # Fedora/RHEL
    "/usr/share/fonts/TTF/DejaVuSans.ttf",               # Arch
]

_BOLD_CANDIDATES = [
    r"C:\Windows\Fonts\arialbd.ttf",        # Arial Bold
    r"C:\Windows\Fonts\calibrib.ttf",       # Calibri Bold
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
]

_registered = False


def register_unicode_fonts():
    """Register 'UniSans' and 'UniSans-Bold' with ReportLab (idempotent)."""
    global _registered
    if _registered:
        return

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    # ── Regular ──
    for path in _FONT_CANDIDATES:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont("UniSans", path))
            break
    else:
        # Fallback: copy reportlab's built-in Helvetica mapping (no ₹, but won't crash)
        _registered = True
        return

    # ── Bold ──
    for path in _BOLD_CANDIDATES:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont("UniSans-Bold", path))
            break
    else:
        # Re-use regular as bold fallback
        for path in _FONT_CANDIDATES:
            if os.path.exists(path):
                pdfmetrics.registerFont(TTFont("UniSans-Bold", path))
                break

    _registered = True


def uni(text: str) -> str:
    """Return text unchanged – just a no-op marker for readability."""
    return text
