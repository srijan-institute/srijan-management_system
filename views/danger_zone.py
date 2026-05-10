"""
views/danger_zone.py
---------------------
Danger Zone — clear all student data after admin password verification.
"""

import customtkinter as ctk
from tkinter import messagebox

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"
RED        = "#dc2626"
RED_HOV    = "#b91c1c"
RED_DIM    = "#450a0a"


class DangerZoneView(ctk.CTkScrollableFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self._build_ui()

    def _build_ui(self):
        # ── Page Header ──
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=30, pady=(22, 6))
        ctk.CTkLabel(hdr, text="⚠  Danger Zone",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
            text_color=RED,
        ).pack(anchor="w")
        ctk.CTkLabel(hdr,
            text="Irreversible actions — read carefully before proceeding",
            font=ctk.CTkFont(size=12), text_color="#64748b",
        ).pack(anchor="w")

        ctk.CTkFrame(self, height=2, fg_color=RED_DIM).pack(fill="x", padx=30, pady=(6, 20))

        # ── Tabs ──
        self.tabs = ctk.CTkTabview(self, fg_color="transparent", 
                                   segmented_button_selected_color=RED, 
                                   segmented_button_selected_hover_color=RED_HOV)
        self.tabs.pack(fill="both", expand=True, padx=30)
        
        tab_all = self.tabs.add("Wipe All Data")
        tab_year = self.tabs.add("Wipe Specific Year")

        # ── Warning card ──
        card = ctk.CTkFrame(tab_all, fg_color=RED_DIM, corner_radius=14,
                            border_width=2, border_color=RED)
        card.pack(fill="x", pady=(10, 20))

        icon_row = ctk.CTkFrame(card, fg_color="transparent")
        icon_row.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(icon_row, text="🗑",
            font=ctk.CTkFont(size=32),
        ).pack(side="left", padx=(0, 12))
        title_col = ctk.CTkFrame(icon_row, fg_color="transparent")
        title_col.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(title_col, text="Clear All Student Data",
            font=ctk.CTkFont(size=17, weight="bold"), text_color="#fca5a5", anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(title_col,
            text="Permanently deletes ALL students, their installments, payments, and invoices.\n⚠ Requires active internet — Cloud is deleted first.",
            font=ctk.CTkFont(size=11), text_color="#f87171", anchor="w", wraplength=480, justify="left",
        ).pack(anchor="w", pady=(2, 0))

        # What gets deleted checklist
        info = ctk.CTkFrame(card, fg_color="#3b0a0a", corner_radius=8)
        info.pack(fill="x", padx=24, pady=(4, 16))
        for line in [
            "✖  All student profiles and Member IDs",
            "✖  All installment schedules",
            "✖  All payment records",
            "✖  All invoices",
            "✖  All staff members and payroll records",
            "✖  All inquiries",
            "✔  Admin/user login credentials (kept safe)",
        ]:
            color = "#fca5a5" if line.startswith("✖") else "#86efac"
            ctk.CTkLabel(info, text=f"  {line}",
                font=ctk.CTkFont(size=12), text_color=color, anchor="w",
            ).pack(fill="x", padx=14, pady=3)

        # ── Auth section ──
        auth = ctk.CTkFrame(card, fg_color="transparent")
        auth.pack(fill="x", padx=24, pady=(0, 20))

        ctk.CTkLabel(auth, text="Enter your Username:",
            font=ctk.CTkFont(size=12), text_color="#94a3b8", anchor="w",
        ).pack(fill="x")
        self.ent_user = ctk.CTkEntry(auth, placeholder_text="admin username",
            height=38, corner_radius=8,
            border_width=1, border_color="#7f1d1d",
        )
        self.ent_user.pack(fill="x", pady=(4, 10))

        ctk.CTkLabel(auth, text="Enter your Password:",
            font=ctk.CTkFont(size=12), text_color="#94a3b8", anchor="w",
        ).pack(fill="x")
        self.ent_pass = ctk.CTkEntry(auth, placeholder_text="admin password",
            height=38, corner_radius=8, show="●",
            border_width=1, border_color="#7f1d1d",
        )
        self.ent_pass.pack(fill="x", pady=(4, 10))

        ctk.CTkLabel(auth,
            text='Type  CONFIRM DELETE  exactly in the box below to proceed:',
            font=ctk.CTkFont(size=12), text_color="#f87171", anchor="w",
        ).pack(fill="x")
        self.ent_confirm = ctk.CTkEntry(auth, placeholder_text="CONFIRM DELETE",
            height=38, corner_radius=8,
            border_width=1, border_color="#7f1d1d",
        )
        self.ent_confirm.pack(fill="x", pady=(4, 0))

        self.lbl_status = ctk.CTkLabel(auth, text="",
            font=ctk.CTkFont(size=12), anchor="w",
        )
        self.lbl_status.pack(fill="x", pady=(8, 0))

        # ── Action button ──
        ctk.CTkButton(card,
            text="🗑  ERASE ALL STUDENT DATA",
            height=46, corner_radius=10,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=RED, hover_color=RED_HOV,
            command=self._confirm_and_clear,
        ).pack(fill="x", padx=24, pady=(0, 24))

        # ── Warning card 2: Selective Year Wipe ──
        card2 = ctk.CTkFrame(tab_year, fg_color=RED_DIM, corner_radius=14,
                             border_width=2, border_color="#f59e0b")
        card2.pack(fill="x", pady=(10, 40))

        icon_row2 = ctk.CTkFrame(card2, fg_color="transparent")
        icon_row2.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(icon_row2, text="📅",
            font=ctk.CTkFont(size=32),
        ).pack(side="left", padx=(0, 12))
        title_col2 = ctk.CTkFrame(icon_row2, fg_color="transparent")
        title_col2.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(title_col2, text="Clear Data by Academic Year",
            font=ctk.CTkFont(size=17, weight="bold"), text_color="#fcd34d", anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(title_col2,
            text="Permanently deletes students and their related data ONLY for the selected academic year.",
            font=ctk.CTkFont(size=11), text_color="#fde047", anchor="w", wraplength=480, justify="left",
        ).pack(anchor="w", pady=(2, 0))

        # Dropdown
        from datetime import date as _d
        y = _d.today().year
        default_years = [f"{i}-{i+1}" for i in range(y-2, y+5)]
        try:
            current_app_year = self.winfo_toplevel()._current_academic_year
            if current_app_year and current_app_year not in default_years:
                default_years.insert(0, current_app_year)
        except Exception:
            pass

        dropdown_frame = ctk.CTkFrame(card2, fg_color="transparent")
        dropdown_frame.pack(fill="x", padx=24, pady=(10, 20))
        ctk.CTkLabel(dropdown_frame, text="Select Academic Year to Wipe:",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#fef08a", anchor="w",
        ).pack(side="left", padx=(0, 10))
        self.var_wipe_year = ctk.StringVar(value=default_years[0])
        self.cmb_wipe_year = ctk.CTkComboBox(dropdown_frame, values=default_years, variable=self.var_wipe_year, height=36, width=180)
        self.cmb_wipe_year.pack(side="left")

        # Auth section
        auth2 = ctk.CTkFrame(card2, fg_color="transparent")
        auth2.pack(fill="x", padx=24, pady=(0, 20))

        ctk.CTkLabel(auth2, text="Enter your Username:", font=ctk.CTkFont(size=12), text_color="#94a3b8", anchor="w").pack(fill="x")
        self.ent_user2 = ctk.CTkEntry(auth2, placeholder_text="admin username", height=38, corner_radius=8, border_width=1, border_color="#b45309")
        self.ent_user2.pack(fill="x", pady=(4, 10))

        ctk.CTkLabel(auth2, text="Enter your Password:", font=ctk.CTkFont(size=12), text_color="#94a3b8", anchor="w").pack(fill="x")
        self.ent_pass2 = ctk.CTkEntry(auth2, placeholder_text="admin password", height=38, corner_radius=8, show="●", border_width=1, border_color="#b45309")
        self.ent_pass2.pack(fill="x", pady=(4, 10))

        ctk.CTkLabel(auth2, text='Type  CLEAR YEAR  exactly in the box below to proceed:', font=ctk.CTkFont(size=12), text_color="#fbbf24", anchor="w").pack(fill="x")
        self.ent_confirm2 = ctk.CTkEntry(auth2, placeholder_text="CLEAR YEAR", height=38, corner_radius=8, border_width=1, border_color="#b45309")
        self.ent_confirm2.pack(fill="x", pady=(4, 0))

        self.lbl_status2 = ctk.CTkLabel(auth2, text="", font=ctk.CTkFont(size=12), anchor="w")
        self.lbl_status2.pack(fill="x", pady=(8, 0))

        # Action button
        ctk.CTkButton(card2,
            text="🗑  ERASE SELECTED YEAR DATA",
            height=46, corner_radius=10,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#ea580c", hover_color="#c2410c",
            command=self._confirm_and_clear_year,
        ).pack(fill="x", padx=24, pady=(0, 24))

    def _confirm_and_clear_year(self):
        username = self.ent_user2.get().strip()
        password = self.ent_pass2.get().strip()
        confirm  = self.ent_confirm2.get().strip()
        year     = self.var_wipe_year.get().strip()

        # Step 1: check confirmation phrase
        if confirm != "CLEAR YEAR":
            self.lbl_status2.configure(
                text='⚠  Type exactly: CLEAR YEAR', text_color="#f97316")
            return

        if not year:
            self.lbl_status2.configure(text='⚠  Please select an Academic Year.', text_color="#f97316")
            return

        # Step 2: verify danger zone credentials (separate from login)
        import hashlib as _hl
        _DANGER_USER = "srijan123"
        _DANGER_HASH = _hl.sha256("Navin@2612".encode()).hexdigest()
        if username != _DANGER_USER or _hl.sha256(password.encode()).hexdigest() != _DANGER_HASH:
            self.lbl_status2.configure(
                text="✖  Invalid username or password.", text_color=RED)
            return

        # Step 3: final messagebox double-check
        ok = messagebox.askyesno(
            "⚠ FINAL WARNING",
            f"You are about to permanently delete ALL student data for the academic year '{year}'.\n\n"
            f"This CANNOT be undone.\n\nProceed?",
            icon="warning",
            parent=self,
        )
        if not ok:
            self.lbl_status2.configure(text="Cancelled.", text_color="#64748b")
            return

        # Step 4: execute
        try:
            count = self.db.clear_student_data_by_year(year)
            self.ent_user2.delete(0, "end")
            self.ent_pass2.delete(0, "end")
            self.ent_confirm2.delete(0, "end")
            self.lbl_status2.configure(
                text=f"✔  Done. {count} student record(s) erased for {year}.",
                text_color="#10b981",
            )
            messagebox.showinfo(
                "Cleared",
                f"✔ {count} student record(s) and related data for '{year}' have been permanently deleted.",
                parent=self,
            )
        except Exception as e:
            self.lbl_status2.configure(text=f"✖  Error: {e}", text_color=RED)

    def _confirm_and_clear(self):
        username = self.ent_user.get().strip()
        password = self.ent_pass.get().strip()
        confirm  = self.ent_confirm.get().strip()

        # Step 1: check confirmation phrase
        if confirm != "CONFIRM DELETE":
            self.lbl_status.configure(
                text='⚠  Type exactly: CONFIRM DELETE', text_color="#f97316")
            return

        # Step 2: verify danger zone credentials (separate from login)
        import hashlib as _hl
        _DANGER_USER = "srijan123"
        _DANGER_HASH = _hl.sha256("Navin@2612".encode()).hexdigest()
        if username != _DANGER_USER or _hl.sha256(password.encode()).hexdigest() != _DANGER_HASH:
            self.lbl_status.configure(
                text="✖  Invalid username or password.", text_color=RED)
            return

        # Step 3: final messagebox double-check
        ok = messagebox.askyesno(
            "⚠ FINAL WARNING",
            f"You are about to permanently delete ALL student data.\n\n"
            f"This CANNOT be undone.\n\nProceed?",
            icon="warning",
            parent=self,
        )
        if not ok:
            self.lbl_status.configure(text="Cancelled.", text_color="#64748b")
            return

        # Step 4: execute
        try:
            count = self.db.clear_all_student_data()
            self.ent_user.delete(0, "end")
            self.ent_pass.delete(0, "end")
            self.ent_confirm.delete(0, "end")
            self.lbl_status.configure(
                text=f"✔  Done. {count} student record(s) erased.",
                text_color="#10b981",
            )
            messagebox.showinfo(
                "Cleared",
                f"✔ {count} student record(s) and all related data have been permanently deleted.",
                parent=self,
            )
        except Exception as e:
            self.lbl_status.configure(text=f"✖  Error: {e}", text_color=RED)
