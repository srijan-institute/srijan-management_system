"""
utils/canvas_charts.py
-----------------------
Pure-tkinter chart widgets — no matplotlib, no numpy, no extra dependencies.
Exe size mein koi fark nahi padta.

Includes:
  - BarChart   : animated vertical bar chart (updates on every refresh)
  - DonutChart : animated donut/pie chart
"""

import tkinter as tk
import math


# ── Colour helpers ────────────────────────────────────────────────────────────

def _hex_to_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def _lerp_color(c1: str, c2: str, t: float) -> str:
    r1, g1, b1 = _hex_to_rgb(c1)
    r2, g2, b2 = _hex_to_rgb(c2)
    r = int(r1 + (r2 - r1) * t)
    g = int(g1 + (g2 - g1) * t)
    b = int(b1 + (b2 - b1) * t)
    return f"#{r:02x}{g:02x}{b:02x}"


# ── Bar Chart ─────────────────────────────────────────────────────────────────

class BarChart(tk.Canvas):
    """
    Animated vertical bar chart.

    Usage:
        chart = BarChart(parent, title="Revenue", width=400, height=260)
        chart.pack(...)
        chart.set_data({"Collected": 50000, "Pending": 20000})
        # On new data → call set_data() again, chart auto-animates.
    """

    PALETTE = ["#10b981", "#ef4444", "#3b82f6", "#f59e0b", "#8b5cf6", "#c2410c"]

    def __init__(self, parent, title="", bg="#1e293b",
                 bar_gap=0.35, font_family="Segoe UI Variable Display",
                 width=400, height=260, **kwargs):
        super().__init__(parent, width=width, height=height,
                         bg=bg, highlightthickness=0, **kwargs)
        self._title   = title
        self._bg      = bg
        self._gap     = bar_gap
        self._font    = font_family
        self._data    = {}          # label → target value
        self._current = {}          # label → animated value (float)
        self._anim_id = None

        self.bind("<Configure>", lambda e: self._draw())

    # ── Public API ──────────────────────────────────────────────────────────

    def set_data(self, data: dict):
        """Pass a dict of {label: numeric_value}.  Chart animates to new values."""
        self._data = {k: float(v) for k, v in data.items() if v is not None}
        if not self._current:
            self._current = {k: 0.0 for k in self._data}
        # Add any new keys
        for k in self._data:
            if k not in self._current:
                self._current[k] = 0.0
        # Remove gone keys
        self._current = {k: v for k, v in self._current.items() if k in self._data}
        self._cancel_anim()
        self._animate()

    # ── Animation ───────────────────────────────────────────────────────────

    def _animate(self, step=0, total=16):
        t = step / total
        ease = 1 - (1 - t) ** 3          # ease-out cubic
        done = True
        for k in self._data:
            target = self._data[k]
            curr   = self._current.get(k, 0.0)
            new    = curr + (target - curr) * (ease if step == 0 else 0.18)
            if abs(new - target) < 0.5:
                new = target
            else:
                done = False
            self._current[k] = new
        self._draw()
        if not done or step < total:
            self._anim_id = self.after(20, lambda: self._animate(step + 1, total))

    def _cancel_anim(self):
        if self._anim_id:
            self.after_cancel(self._anim_id)
            self._anim_id = None

    # ── Drawing ─────────────────────────────────────────────────────────────

    def _draw(self):
        self.delete("all")
        W = self.winfo_width()  or int(self["width"])
        H = self.winfo_height() or int(self["height"])
        if not self._current:
            self._draw_empty(W, H)
            return

        PAD_L, PAD_R, PAD_T, PAD_B = 40, 20, 36, 48

        # Title
        if self._title:
            self.create_text(W // 2, 14, text=self._title,
                             fill="#cbd5e1", font=(self._font, 11, "bold"))

        # Axes
        x0, y0 = PAD_L, PAD_T
        x1, y1 = W - PAD_R, H - PAD_B
        chart_h = y1 - y0
        chart_w = x1 - x0

        max_val = max(self._current.values(), default=1) or 1
        n       = len(self._current)
        slot_w  = chart_w / n
        bar_w   = slot_w * (1 - self._gap)

        # Grid lines (3 horizontal)
        for i in range(1, 4):
            gy = y1 - (chart_h * i / 3)
            self.create_line(x0, gy, x1, gy, fill="#334155", dash=(4, 4))
            gv = max_val * i / 3
            lbl = f"₹{gv/1000:.0f}k" if gv >= 1000 else f"{gv:.0f}"
            self.create_text(x0 - 4, gy, text=lbl,
                             fill="#64748b", font=(self._font, 8), anchor="e")

        # Bars
        for idx, (label, val) in enumerate(self._current.items()):
            color = self.PALETTE[idx % len(self.PALETTE)]
            bx    = x0 + idx * slot_w + (slot_w - bar_w) / 2
            bh    = (val / max_val) * chart_h if max_val else 0
            by    = y1 - bh

            # Bar body
            self.create_rectangle(bx, by, bx + bar_w, y1,
                                  fill=color, outline="", width=0)
            # Rounded top highlight
            self.create_rectangle(bx, by, bx + bar_w, by + 4,
                                  fill=_lerp_color(color, "#ffffff", 0.35),
                                  outline="", width=0)
            # Value label on top
            disp = f"₹{val/1000:.1f}k" if val >= 1000 else f"{val:.0f}"
            self.create_text(bx + bar_w / 2, by - 8, text=disp,
                             fill="#e2e8f0", font=(self._font, 9, "bold"))
            # X-axis label
            self.create_text(bx + bar_w / 2, y1 + 14, text=label,
                             fill="#94a3b8", font=(self._font, 9))

        # Axis line
        self.create_line(x0, y1, x1, y1, fill="#475569", width=1)

    def _draw_empty(self, W, H):
        self.create_text(W // 2, H // 2, text="No Data",
                         fill="#475569", font=(self._font, 12))


# ── Donut Chart ───────────────────────────────────────────────────────────────

class DonutChart(tk.Canvas):
    """
    Animated donut/pie chart with centre label.

    Usage:
        chart = DonutChart(parent, title="Students by Course", width=300, height=260)
        chart.set_data({"IIT": 12, "NEET": 20, "Foundation": 8})
    """

    PALETTE = ["#3b82f6", "#c2410c", "#10b981", "#8b5cf6", "#f59e0b", "#06b6d4", "#ec4899"]

    def __init__(self, parent, title="", bg="#1e293b",
                 font_family="Segoe UI Variable Display",
                 width=300, height=260, **kwargs):
        super().__init__(parent, width=width, height=height,
                         bg=bg, highlightthickness=0, **kwargs)
        self._title   = title
        self._bg      = bg
        self._font    = font_family
        self._data    = {}
        self._sweep   = {}   # label → animated sweep angle
        self._anim_id = None

        self.bind("<Configure>", lambda e: self._draw())

    def set_data(self, data: dict):
        self._data = {k: float(v) for k, v in data.items() if v and float(v) > 0}
        if not self._data:
            self._draw()
            return
        total = sum(self._data.values()) or 1
        # Target sweep angles (degrees). Cap at 359.99 to avoid tkinter extent=360 bug
        self._target_sweep = {k: min(359.99, (v / total) * 360) for k, v in self._data.items()}
        if not self._sweep:
            self._sweep = {k: 0.0 for k in self._data}
        for k in self._data:
            if k not in self._sweep:
                self._sweep[k] = 0.0
        self._sweep = {k: v for k, v in self._sweep.items() if k in self._data}
        self._cancel_anim()
        self._animate()

    def _animate(self):
        done = True
        for k, target in self._target_sweep.items():
            curr = self._sweep.get(k, 0.0)
            diff = target - curr
            step = diff * 0.18
            if abs(diff) < 0.3:
                self._sweep[k] = target
            else:
                self._sweep[k] = curr + step
                done = False
        self._draw()
        if not done:
            self._anim_id = self.after(20, self._animate)

    def _cancel_anim(self):
        if self._anim_id:
            self.after_cancel(self._anim_id)
            self._anim_id = None

    def _draw(self):
        self.delete("all")
        W = self.winfo_width()  or int(self["width"])
        H = self.winfo_height() or int(self["height"])

        # Title
        if self._title:
            self.create_text(W // 2, 14, text=self._title,
                             fill="#cbd5e1", font=(self._font, 11, "bold"))

        if not self._sweep:
            self.create_text(W // 2, H // 2, text="No Data",
                             fill="#475569", font=(self._font, 12))
            return

        # Legend height estimate
        legend_h = len(self._data) * 20
        donut_area_h = H - 28 - legend_h - 8
        cx = W // 2
        cy = 28 + donut_area_h // 2
        r_outer = min(W // 2 - 20, donut_area_h // 2 - 4)
        r_inner = int(r_outer * 0.55)
        if r_outer < 20:
            return

        start = -90.0
        total = sum(self._data.values()) or 1
        items = list(self._data.items())

        for idx, (label, val) in enumerate(items):
            sweep = self._sweep.get(label, 0.0)
            color = self.PALETTE[idx % len(self.PALETTE)]
            if sweep > 0.1:
                self.create_arc(
                    cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer,
                    start=start, extent=sweep,
                    fill=color, outline=self._bg, width=2, style=tk.PIESLICE
                )
            start += sweep

        # Donut hole
        self.create_oval(cx - r_inner, cy - r_inner,
                         cx + r_inner, cy + r_inner,
                         fill=self._bg, outline="")

        # Centre label: total
        self.create_text(cx, cy - 8, text=str(int(total)),
                         fill="white", font=(self._font, 16, "bold"))
        self.create_text(cx, cy + 12, text="students",
                         fill="#64748b", font=(self._font, 9))

        # Legend
        ly = 28 + donut_area_h + 8
        for idx, (label, val) in enumerate(items):
            color = self.PALETTE[idx % len(self.PALETTE)]
            pct   = val / total * 100
            lx    = 16
            self.create_rectangle(lx, ly + idx*20, lx+10, ly + idx*20 + 10,
                                  fill=color, outline="")
            self.create_text(lx + 16, ly + idx*20 + 5,
                             text=f"{label}  {pct:.0f}%",
                             fill="#94a3b8", font=(self._font, 9), anchor="w")
