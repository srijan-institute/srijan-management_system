"""
views/dashboard.py
------------------
Premium Dashboard — Srijan Institute theme (Navy + Reddish-Orange).
Animated counter roll-up, collection progress bar, clickable overdue card.
Charts use pure-tkinter Canvas (no matplotlib needed — exe stays lean).
"""

import customtkinter as ctk
from utils.canvas_charts import BarChart, DonutChart
from utils.path_utils import resource_path

# ── Institute Palette ──────────────────────────────────────────────────────
ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"
CARD_DARK  = "#1e293b"
CARD_LIGHT = "#ffffff"


class DashboardView(ctk.CTkScrollableFrame):
    """Statistics dashboard with animated metric cards and charts."""

    CARD_CONFIGS = [
        {
            "title": "Total Students",
            "key":   "total_students",
            "icon":  "\uE77B",
            "color": "#3b82f6",
            "fmt":   lambda v: str(int(v)),
            "suffix": "enrolled",
        },
        {
            "title": "Total Collected",
            "key":   "total_collected",
            "icon":  "\uE825",
            "color": "#10b981",
            "fmt":   lambda v: f"\u20b9{v:,.0f}",
            "suffix": "received",
        },
        {
            "title": "Students Left",
            "key":   "total_left_students",
            "icon":  "\uE7BA",
            "color": "#f97316",
            "fmt":   lambda v: str(int(v)),
            "suffix": "left",
            "sub_key": "total_left_amount",
        },
        {
            "title": "Remaining Balance",
            "key":   "total_pending",
            "icon":  "\uE81C",
            "color": ORANGE,
            "fmt":   lambda v: f"\u20b9{v:,.0f}",
            "suffix": "total pending",
        },
        {
            "title": "Overdue Now",
            "key":   "total_overdue",
            "icon":  "\uE7BA",
            "color": "#ef4444",
            "fmt":   lambda v: f"\u20b9{v:,.0f}",
            "suffix": "click to view",
        },
    ]

    def __init__(self, parent, db, user_role="staff", **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self.user_role = user_role
        self._stats = {}
        self._build_ui()
        self.refresh()
        self._schedule_auto_refresh()

    def _schedule_auto_refresh(self):
        """Auto-refresh dashboard every 30 seconds to keep data current."""
        if not self.winfo_exists(): return
        self.after(30000, self._do_auto_refresh)

    def _do_auto_refresh(self):
        """Called every 30s to refresh dashboard data."""
        if not self.winfo_exists(): return
        try:
            self.refresh()
        except Exception:
            pass
        if self.winfo_exists():
            self.after(30000, self._do_auto_refresh)


    # ─────────────────────────────────────────────────────────── Build ── #

    def _build_ui(self):
        # ── Header ──────────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 10))

        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left")
        ctk.CTkLabel(
            title_frame, text="Dashboard",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_frame, text="Real-time fee collection overview",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12),
            text_color="#64748b",
        ).pack(anchor="w")

        # Attempt to load the logo
        try:
            from PIL import Image
            logo_img = ctk.CTkImage(
                light_image=Image.open(resource_path("assets/logo.png")),
                dark_image=Image.open(resource_path("assets/logo.png")),
                size=(120, 85)
            )
            ctk.CTkLabel(header, image=logo_img, text="").pack(side="right", padx=(20, 0))
        except Exception:
            pass # No logo found, just skip it

        # Filter and Refresh Row
        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right", pady=10)

        self.var_inst_filter = ctk.StringVar(value="All Installments")
        self.opt_filter = ctk.CTkOptionMenu(
            controls, variable=self.var_inst_filter,
            values=["All Installments", "Inst #1", "Inst #2", "Inst #3", "Inst #4", "Inst #5", "Inst #6"],
            width=140, height=38, corner_radius=10,
            fg_color=("#f8fafc", NAVY_LIGHT), text_color="white",
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh()
        )
        self.opt_filter.pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            controls,
            text="\uE72C  Refresh",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            width=100, height=38, corner_radius=10,
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self.refresh,
        ).pack(side="left")

        # Divider
        ctk.CTkFrame(self, height=2, fg_color=(("#e2e8f0"), NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(0, 24)
        )

        # ── Stat Cards Row ───────────────────────────────────────────────
        self.cards_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.cards_frame.pack(fill="x", padx=30)
        
        # RBAC: Filter cards for staff
        filtered_configs = self.CARD_CONFIGS
        if self.user_role == "staff":
            filtered_configs = [
                c for c in self.CARD_CONFIGS 
                if c["key"] in ("total_students", "total_left_students")
            ]

        # Centering logic: if we only have a few cards, center them in the columns
        num_cards = len(filtered_configs)
        for i in range(5):
            self.cards_frame.columnconfigure(i, weight=1 if i < num_cards else 0)

        self.cards = []
        self._val_labels = []

        for i, cfg in enumerate(filtered_configs):
            card, val_lbl, sub_lbl = self._make_card(self.cards_frame, cfg)
            card.grid(row=0, column=i, sticky="ew", padx=8, pady=4)
            self.cards.append(card)
            self._val_labels.append((cfg, val_lbl, sub_lbl))

        # ── Collection Progress Bar ─────────────────────────────────────
        if self.user_role == "admin":
            prog_frame = ctk.CTkFrame(
                self, fg_color=(CARD_LIGHT, CARD_DARK),
                corner_radius=14, border_width=1,
                border_color=("#e2e8f0", NAVY_LIGHT),
            )
            prog_frame.pack(fill="x", padx=30, pady=(20, 10))

            inner = ctk.CTkFrame(prog_frame, fg_color="transparent")
            inner.pack(fill="x", padx=20, pady=16)
            inner.columnconfigure(1, weight=1)

            ctk.CTkLabel(
                inner, text="Collection Rate",
                font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
            ).grid(row=0, column=0, sticky="w")

            self.lbl_rate = ctk.CTkLabel(
                inner, text="—",
                font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
                text_color=ORANGE,
            )
            self.lbl_rate.grid(row=0, column=2, sticky="e")

            self.prog_bar = ctk.CTkProgressBar(
                inner, height=10, corner_radius=5,
                progress_color=ORANGE, fg_color=("#e2e8f0", NAVY_LIGHT),
            )
            self.prog_bar.set(0)
            self.prog_bar.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(8, 0))

        # ── Data Analytics Charts ───────────────────────────────────────
        charts_row = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        charts_row.pack(fill="x", padx=30, pady=(20, 10))
        charts_row.columnconfigure(0, weight=3)
        charts_row.columnconfigure(1, weight=2)

        if self.user_role == "admin":
            # Left — Bar chart card
            bar_card = ctk.CTkFrame(
                charts_row,
                fg_color=(CARD_LIGHT, CARD_DARK),
                corner_radius=14, border_width=1,
                border_color=("#e2e8f0", NAVY_LIGHT),
            )
            bar_card.grid(row=0, column=0, sticky="nsew", padx=(0, 10), pady=0)

            self.bar_chart = BarChart(
                bar_card, title="Revenue Overview",
                bg=NAVY_LIGHT, width=420, height=240,
            )
            self.bar_chart.pack(fill="both", expand=True, padx=12, pady=12)

        # Right — Donut chart card
        donut_card = ctk.CTkFrame(
            charts_row,
            fg_color=(CARD_LIGHT, CARD_DARK),
            corner_radius=14, border_width=1,
            border_color=("#e2e8f0", NAVY_LIGHT),
        )
        donut_card.grid(row=0, column=1 if self.user_role == "admin" else 0, 
                        columnspan=1 if self.user_role == "admin" else 2,
                        sticky="nsew", padx=(10, 0) if self.user_role == "admin" else (0, 0), pady=0)

        self.donut_chart = DonutChart(
            donut_card, title="Students by Course",
            bg=NAVY_LIGHT, width=300, height=240,
        )
        self.donut_chart.pack(fill="both", expand=True, padx=12, pady=12)

        self.charts_frame = charts_row   # keep ref for layout

        # ── Overdue Quick Panel ─────────────────────────────────────────
        self.overdue_panel = ctk.CTkFrame(
            self, fg_color=(CARD_LIGHT, CARD_DARK),
            corner_radius=14, border_width=1,
            border_color=("#e2e8f0", NAVY_LIGHT),
        )
        self.overdue_panel.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        od_header = ctk.CTkFrame(self.overdue_panel, fg_color="transparent")
        od_header.pack(fill="x", padx=20, pady=(16, 8))
        ctk.CTkLabel(
            od_header, text="\uE7BA  Overdue Students",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=15, weight="bold"),
            text_color=("#ef4444", "#f87171"),
        ).pack(side="left")
        ctk.CTkFrame(self.overdue_panel, height=1,
                     fg_color=("#e2e8f0", NAVY_LIGHT)).pack(fill="x", padx=20, pady=(0, 8))

        self.overdue_scroll = ctk.CTkScrollableFrame(
            self.overdue_panel, fg_color="transparent",
        )
        self.overdue_scroll.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        self.lbl_no_overdue = ctk.CTkLabel(
            self.overdue_scroll,
            text="✅  All students are up-to-date!",
            font=ctk.CTkFont(size=13), text_color="#10b981",
        )
        self.lbl_no_overdue.pack(pady=20)

    def _make_card(self, parent, cfg: dict):
        card = ctk.CTkFrame(
            parent,
            fg_color=(CARD_LIGHT, CARD_DARK),
            corner_radius=14,
            border_width=0,
            height=130,
        )
        card.grid_propagate(False)

        # Clickable overdue card
        if cfg["key"] == "total_overdue":
            card.configure(cursor="hand2")

        # Top-colored stripe
        stripe = ctk.CTkFrame(card, width=5, corner_radius=3, fg_color=cfg["color"])
        stripe.pack(side="left", fill="y", pady=18, padx=(12, 0))

        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True, padx=16, pady=14)

        # Icon
        ctk.CTkLabel(
            content, text=cfg["icon"],
            font=ctk.CTkFont(family="Segoe Fluent Icons", size=36),
            text_color=cfg["color"],
        ).pack(anchor="w")

        # Value
        val_lbl = ctk.CTkLabel(
            content, text="—",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=26, weight="bold"),
            text_color=(("#0f172a"), "white"),
            anchor="w",
        )
        val_lbl.pack(anchor="w")

        # Title + suffix
        bottom = ctk.CTkFrame(content, fg_color="transparent")
        bottom.pack(anchor="w", fill="x")
        ctk.CTkLabel(
            bottom, text=cfg["title"],
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=11, weight="bold"),
            text_color=("#64748b", "#94a3b8"), anchor="w",
        ).pack(side="left")
        ctk.CTkLabel(
            bottom, text=f" · {cfg['suffix']}",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=11),
            text_color=("#94a3b8", "#64748b"), anchor="w",
        ).pack(side="left")

        # Sub-label for extra info (e.g. total amount for Students Left card)
        sub_lbl = None
        if cfg.get("sub_key"):
            sub_lbl = ctk.CTkLabel(
                content, text="",
                font=ctk.CTkFont(family="Segoe UI Variable Display", size=11),
                text_color=("#f97316", "#fb923c"), anchor="w",
            )
            sub_lbl.pack(anchor="w")

        return card, val_lbl, sub_lbl

    # ─────────────────────────────────────────────────────────── Data ── #

    def refresh(self):
        import threading
        threading.Thread(target=self._refresh_thread, daemon=True).start()

    def _refresh_thread(self):
        try:
            filt_val = self.var_inst_filter.get()
            inst_num = None
            if filt_val != "All Installments":
                inst_num = int(filt_val.replace("Inst #", ""))

            # Add academic year filter
            try:
                academic_year_filter = self.winfo_toplevel()._current_academic_year
            except Exception:
                academic_year_filter = ""

            stats = self.db.get_dashboard_stats(inst_filter=inst_num, academic_year_filter=academic_year_filter)
            self._stats = stats
        except Exception as e:
            print(f"[Dashboard] Error: {e}")
            return
            
        self.after(0, lambda: self._update_ui(stats, academic_year_filter))

    def _update_ui(self, stats, academic_year_filter):
        if not self.winfo_exists(): return
        # Animate value counters
        for cfg, lbl, sub_lbl in self._val_labels:
            val = stats.get(cfg["key"], 0)
            self._animate_counter(lbl, val, cfg["fmt"])
            if sub_lbl and cfg.get("sub_key"):
                sub_val = float(stats.get(cfg["sub_key"], 0))
                sub_lbl.configure(text=f"\u20b9{sub_val:,.0f} collected")

        # Progress bar
        if self.user_role == "admin" and hasattr(self, "prog_bar"):
            collected = float(stats.get("total_collected", 0))
            pending   = float(stats.get("total_pending", 0))
            total     = collected + pending
            rate      = (collected / total * 100) if total > 0 else 0
            self.prog_bar.set(min(rate / 100, 1.0))
            self.lbl_rate.configure(text=f"{rate:.1f}%")

        # Overdue panel
        self._render_overdue(stats.get("overdue_details", []))
        
        # Charts
        self._render_charts(collected, pending, academic_year_filter)

    def _render_charts(self, collected, pending, academic_year_filter):
        # ── Bar Chart: Revenue Overview (live data) ──────────────────────
        if self.user_role == "admin" and hasattr(self, "bar_chart"):
            self.bar_chart.set_data({
                "Collected": collected,
                "Pending":   pending,
            })

        # ── Donut Chart: Students by Course (live data) ──────────────────
        try:
            dist = self.db.get_course_distribution(
                academic_year_filter=academic_year_filter
            )
            self.donut_chart.set_data(dist if dist else {})
        except Exception as e:
            print(f"[Charts] Course distribution error: {e}")
            self.donut_chart.set_data({})

    def _animate_counter(self, label, target_val, fmt, step=0, total_steps=12):
        """Smooth roll-up animation for numeric display."""
        try:
            frac = step / total_steps
            # ease-out curve
            current = target_val * (1 - (1 - frac) ** 3)
            label.configure(text=fmt(current))
            if step < total_steps:
                label.after(25, lambda: self._animate_counter(
                    label, target_val, fmt, step + 1, total_steps))
            else:
                label.configure(text=fmt(target_val))
        except Exception:
            label.configure(text=fmt(target_val))

    def _render_overdue(self, details: list):
        for w in self.overdue_scroll.winfo_children():
            w.destroy()

        if not details:
            ctk.CTkLabel(
                self.overdue_scroll,
                text="✅  All students are up-to-date! No overdue payments.",
                font=ctk.CTkFont(size=13), text_color="#10b981",
            ).pack(pady=20)
            return

        # Column header
        hdr = ctk.CTkFrame(self.overdue_scroll,
                           fg_color=("#f8fafc", NAVY), corner_radius=8)
        hdr.pack(fill="x", pady=(0, 4))
        for txt, w in [("ID", 120), ("Student Name", 0), ("Inst. Overdue", 130), ("Amount Due", 130)]:
            ctk.CTkLabel(
                hdr, text=txt, width=w,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=("#64748b", "#94a3b8"), anchor="w",
            ).pack(side="left", padx=10, pady=8)

        for d in details:
            row = ctk.CTkFrame(
                self.overdue_scroll,
                fg_color=("#fff5f5", "#450a0a"),
                corner_radius=8, border_width=1,
                border_color=("#fca5a5", "#7f1d1d"),
            )
            row.pack(fill="x", pady=3)

            ctk.CTkLabel(row, text=d.get("member_id") or f"#{str(d['id'])[:8]}", width=120,
                         font=ctk.CTkFont(size=12), text_color=("#64748b", "#94a3b8"),
                         anchor="w").pack(side="left", padx=10, pady=10)
            ctk.CTkLabel(row, text=d["name"],
                         font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=("#0f172a", "white"), anchor="w").pack(side="left", padx=4, fill="x", expand=True)
            ctk.CTkLabel(row, text=f"{d['months']} installment{'s' if d['months'] != 1 else ''}",
                         width=130, font=ctk.CTkFont(size=12),
                         text_color=("#dc2626", "#f87171"), anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(row, text=f"₹{d['amount']:,.0f}",
                         width=130, font=ctk.CTkFont(size=13, weight="bold"),
                         text_color="#ef4444", anchor="e").pack(side="right", padx=14)
