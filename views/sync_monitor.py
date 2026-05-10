"""
views/sync_monitor.py
---------------------
System Sync Monitor — displays real-time connectivity status,
sync statistics, and activity logs between Local MySQL and Supabase.
"""

import customtkinter as ctk
from tkinter import ttk
import threading

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"
CARD_BG    = ("#ffffff", NAVY_LIGHT)
CARD_BD    = ("#e2e8f0", "#334155")


class SyncMonitorView(ctk.CTkFrame):
    def __init__(self, parent, sync_worker, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.sync_worker = sync_worker
        self._build_ui()
        self._auto_refresh()

    def _build_ui(self):
        # ── Header ──
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 10))

        ctk.CTkLabel(
            header, text="System Sync Monitor",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(side="left")

        ctk.CTkLabel(
            header, text="Offline-First Hybrid Sync Engine",
            font=ctk.CTkFont(size=12), text_color="#64748b",
        ).pack(side="left", padx=(12, 0), pady=(8, 0))

        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(0, 16)
        )

        # ── Top Cards Row ──
        cards_row = ctk.CTkFrame(self, fg_color="transparent")
        cards_row.pack(fill="x", padx=30, pady=(0, 16))
        cards_row.columnconfigure((0, 1, 2, 3), weight=1)

        # Card 1: Server Status
        self.card_status = self._make_card(cards_row, "☁  Supabase Status", "Checking...", "#64748b")
        self.card_status.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        # Card 2: Local Records
        self.card_local = self._make_card(cards_row, "💾  Local Records", "—", "#3b82f6")
        self.card_local.grid(row=0, column=1, sticky="nsew", padx=4)

        # Card 3: Cloud Records
        self.card_cloud = self._make_card(cards_row, "☁  Cloud Records", "—", "#8b5cf6")
        self.card_cloud.grid(row=0, column=2, sticky="nsew", padx=4)

        # Card 4: Pending Sync
        self.card_pending = self._make_card(cards_row, "⏳  Pending Sync", "—", "#f59e0b")
        self.card_pending.grid(row=0, column=3, sticky="nsew", padx=(8, 0))

        # ── Action Bar ──
        action_bar = ctk.CTkFrame(
            self, fg_color=CARD_BG, corner_radius=14,
            border_width=1, border_color=CARD_BD
        )
        action_bar.pack(fill="x", padx=30, pady=(0, 16))
        inner = ctk.CTkFrame(action_bar, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=14)

        self.lbl_last_check = ctk.CTkLabel(
            inner, text="Last check: —",
            font=ctk.CTkFont(size=12), text_color="#94a3b8",
        )
        self.lbl_last_check.pack(side="left")

        self.lbl_syncing = ctk.CTkLabel(
            inner, text="",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#f59e0b",
        )
        self.lbl_syncing.pack(side="left", padx=(12, 0))

        self.btn_push = ctk.CTkButton(
            inner, text="⟳  Push Local Changes", width=160, height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            state="disabled",
            command=self._on_force_sync,
        )
        self.btn_push.pack(side="right")
        
        self.btn_pull = ctk.CTkButton(
            inner, text="⬇  Pull Cloud Updates", width=160, height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#8b5cf6", hover_color="#7c3aed",
            state="disabled",
            command=self._on_force_pull,
        )
        self.btn_pull.pack(side="right", padx=(0, 10))

        self.btn_test = ctk.CTkButton(
            inner, text="🌐  Test Internet Connection", width=180, height=40,
            corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#3b82f6", hover_color="#2563eb",
            command=self._test_internet,
        )
        self.btn_test.pack(side="right", padx=(0, 10))

        # ── Sync Activity Table ──
        table_card = ctk.CTkFrame(
            self, fg_color=CARD_BG, corner_radius=14,
            border_width=1, border_color=CARD_BD
        )
        table_card.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        ctk.CTkLabel(
            table_card, text="📋  Recent Sync Activity",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=20, pady=(16, 8))

        tf = ctk.CTkFrame(table_card, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Sync.Treeview",
            background=NAVY_LIGHT, foreground="#f8fafc",
            rowheight=40, fieldbackground=NAVY_LIGHT, borderwidth=0,
            font=("Segoe UI", 11),
        )
        style.configure(
            "Sync.Treeview.Heading",
            background=NAVY, foreground="#cbd5e1",
            relief="flat", font=("Segoe UI", 12, "bold"), padding=(6, 10),
        )
        style.map(
            "Sync.Treeview",
            background=[("selected", ORANGE)],
            foreground=[("selected", "white")],
        )

        cols = ("Timestamp", "Table", "Action", "Status", "Details")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", style="Sync.Treeview")
        for col in cols:
            self.tree.heading(col, text=col, anchor="center")
        self.tree.column("Timestamp", width=160, anchor="center")
        self.tree.column("Table",     width=160, anchor="center")
        self.tree.column("Action",    width=80,  anchor="center")
        self.tree.column("Status",    width=100, anchor="center")
        self.tree.column("Details",   width=300, anchor="w")

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

    # ─── Card Builder ────────────────────────────────────────────── #

    def _make_card(self, parent, title, value, accent):
        card = ctk.CTkFrame(
            parent, fg_color=CARD_BG, corner_radius=14,
            border_width=1, border_color=CARD_BD,
        )
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=20, pady=16)

        ctk.CTkLabel(
            inner, text=title,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#94a3b8",
        ).pack(anchor="w")

        lbl_val = ctk.CTkLabel(
            inner, text=value,
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=accent,
        )
        lbl_val.pack(anchor="w", pady=(4, 0))

        # Store reference for updating
        card._value_label = lbl_val
        return card

    # ─── Data Refresh ────────────────────────────────────────────── #

    def _refresh_data(self):
        """Refresh all stats in a background thread."""
        def _do():
            online = self.sync_worker.is_online
            pending = self.sync_worker.get_pending_count()
            local_c = self.sync_worker.get_local_count()
            cloud_c = self.sync_worker.get_cloud_count()
            last_t = self.sync_worker.last_check_time

            self.after(0, lambda: self._update_ui(online, pending, local_c, cloud_c, last_t))

        threading.Thread(target=_do, daemon=True).start()

    def _update_ui(self, online, pending, local_c, cloud_c, last_t):
        # Server Status
        if online:
            self.card_status._value_label.configure(text="🟢  ONLINE", text_color="#10b981")
        else:
            self.card_status._value_label.configure(text="🔴  OFFLINE", text_color="#ef4444")

        # Local count
        self.card_local._value_label.configure(text=f"{local_c:,}")

        # Cloud count
        self.card_cloud._value_label.configure(text=f"{cloud_c:,}")

        # Pending
        color = "#ef4444" if pending > 0 else "#10b981"
        self.card_pending._value_label.configure(text=f"{pending:,}", text_color=color)

        # Last check
        if last_t:
            self.lbl_last_check.configure(text=f"Last check: {last_t.strftime('%H:%M:%S')}")

        # Syncing indicator
        try:
            if self.sync_worker.is_syncing:
                self.lbl_syncing.configure(text="⟳ Syncing...")
            else:
                self.lbl_syncing.configure(text="")
        except Exception:
            pass

        # Activity log table
        for row in self.tree.get_children():
            self.tree.delete(row)

        self.tree.tag_configure("success", foreground="#10b981")
        self.tree.tag_configure("failed",  foreground="#ef4444")

        for entry in self.sync_worker.sync_log[:30]:
            tag = "success" if entry["status"] == "SUCCESS" else "failed"
            status_icon = "✅" if entry["status"] == "SUCCESS" else "❌"
            self.tree.insert("", "end", values=(
                entry["timestamp"],
                entry["table"],
                entry["action"],
                f"{status_icon} {entry['status']}",
                entry.get("detail", ""),
            ), tags=(tag,))

    def _test_internet(self):
        """Manually test internet and enable buttons if successful."""
        self.btn_test.configure(text="Testing...", state="disabled")
        
        def _do_test():
            self.sync_worker._check_connectivity()
            is_online = self.sync_worker.is_online
            self.after(0, lambda: self._on_test_result(is_online))
            
        threading.Thread(target=_do_test, daemon=True).start()
        
    def _on_test_result(self, is_online):
        self.btn_test.configure(text="🌐  Test Internet Connection", state="normal")
        if is_online:
            self.btn_push.configure(state="normal")
            self.btn_pull.configure(state="normal")
            # Automatically refresh stats when online
            self._refresh_data()
            if self.sync_worker.toast_callback:
                try: self.sync_worker.toast_callback("🟢 Internet Connected!", False)
                except: pass
        else:
            self.btn_push.configure(state="disabled")
            self.btn_pull.configure(state="disabled")
            if self.sync_worker.toast_callback:
                try: self.sync_worker.toast_callback("🔴 Connection Failed!", True)
                except: pass
                
        # Update server status card
        if is_online:
            self.card_status._value_label.configure(text="🟢  ONLINE", text_color="#10b981")
        else:
            self.card_status._value_label.configure(text="🔴  OFFLINE", text_color="#ef4444")

    def _on_force_sync(self):
        """Trigger sync worker PUSH and refresh UI after a short delay."""
        self.sync_worker.force_sync_now()
        self.lbl_syncing.configure(text="⟳ Pushing...")
        self.after(3000, self._refresh_data)

    def _on_force_pull(self):
        """Trigger sync worker PULL and refresh UI after a short delay."""
        self.sync_worker.force_pull_now()
        self.lbl_syncing.configure(text="⟳ Pulling...")
        self.after(3000, self._refresh_data)

    def _auto_refresh(self):
        """Auto-refresh stats every 10 seconds if on screen."""
        if self.winfo_exists():
            self._refresh_data()
        self.after(10000, self._auto_refresh)

    def refresh(self):
        self._refresh_data()
