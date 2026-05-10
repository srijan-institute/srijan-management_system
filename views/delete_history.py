"""
views/delete_history.py
-----------------------
Delete History page — shows all archived/deleted students.
Admin-only. Provides Restore, Clear from Local, and Clear from Both actions.
"""

import json
import customtkinter as ctk
from tkinter import ttk, messagebox

NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"
ORANGE     = "#f97316"
ORANGE_HOV = "#ea580c"


class DeleteHistoryView(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self._records = []
        self._build_ui()

    # ── Build ─────────────────────────────────────────────────────────── #

    def _build_ui(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=30, pady=(24, 4))

        ctk.CTkLabel(
            hdr, text="🗑  Delete History",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=26, weight="bold"),
            text_color="white", anchor="w",
        ).pack(side="left")

        ctk.CTkLabel(
            hdr,
            text="Archived student records — restore or permanently remove them",
            font=ctk.CTkFont(size=13), text_color="#64748b", anchor="w",
        ).pack(side="left", padx=(16, 0), pady=(6, 0))

        ctk.CTkButton(
            hdr, text="🔄 Refresh", width=100, height=34, corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#334155", hover_color="#475569",
            command=self.refresh,
        ).pack(side="right")

        # Stats bar
        self.stats_frame = ctk.CTkFrame(
            self, fg_color=(NAVY_LIGHT, NAVY_LIGHT), corner_radius=10
        )
        self.stats_frame.pack(fill="x", padx=30, pady=(0, 12))
        self.lbl_stats = ctk.CTkLabel(
            self.stats_frame,
            text="Loading...",
            font=ctk.CTkFont(size=13), text_color="#94a3b8",
        )
        self.lbl_stats.pack(padx=20, pady=10, anchor="w")

        # Table card
        table_card = ctk.CTkFrame(
            self, fg_color=(NAVY_LIGHT, NAVY_LIGHT),
            corner_radius=14, border_width=1,
            border_color="#334155",
        )
        table_card.pack(fill="both", expand=True, padx=30, pady=(0, 20))

        # Treeview style
        style = ttk.Style()
        try: style.theme_use("clam")
        except Exception: pass
        style.configure(
            "DelHist.Treeview",
            background=NAVY_LIGHT, foreground="#f8fafc",
            rowheight=52, fieldbackground=NAVY_LIGHT, borderwidth=0,
            font=("Segoe UI", 12),
        )
        style.configure(
            "DelHist.Treeview.Heading",
            background=NAVY, foreground="#cbd5e1",
            relief="flat", font=("Segoe UI", 12, "bold"), padding=(6, 12),
        )
        style.map(
            "DelHist.Treeview",
            background=[("selected", ORANGE)],
            foreground=[("selected", "white")],
        )

        cols = ("name", "course", "total_paid", "installments", "deleted_at", "deleted_by")
        self.tree = ttk.Treeview(
            table_card, columns=cols, show="headings", style="DelHist.Treeview"
        )

        headers = {
            "name":         ("Student Name",    180, "w"),
            "course":       ("Course",          120, "w"),
            "total_paid":   ("Total Paid",       110, "e"),
            "installments": ("Installments",     100, "center"),
            "deleted_at":   ("Deleted On",       140, "center"),
            "deleted_by":   ("Deleted By",        90, "center"),
        }
        for col, (text, width, anchor) in headers.items():
            self.tree.heading(col, text=text, anchor=anchor)
            self.tree.column(col, width=width, anchor=anchor, minwidth=60)

        scroll_y = ctk.CTkScrollbar(table_card, orientation="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)
        scroll_y.pack(side="right", fill="y", padx=(0, 8), pady=10)
        self.tree.pack(fill="both", expand=True, padx=(10, 0), pady=10)

        self.tree.tag_configure("even", background="#1e293b")
        self.tree.tag_configure("odd",  background="#0f172a")

        # Action bar
        action_bar = ctk.CTkFrame(self, fg_color="transparent")
        action_bar.pack(fill="x", padx=30, pady=(0, 20))

        ctk.CTkLabel(
            action_bar,
            text="💡 Select a record to restore or permanently delete",
            font=ctk.CTkFont(size=12), text_color="#64748b",
        ).pack(side="left")

        ctk.CTkButton(
            action_bar, text="💥 Clear from Both",
            width=160, height=38, corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#7f1d1d", hover_color="#991b1b",
            command=self._clear_from_both,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            action_bar, text="🖥 Clear from Local",
            width=155, height=38, corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#374151", hover_color="#4b5563",
            command=self._clear_from_local,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            action_bar, text="🔄 Restore Student",
            width=155, height=38, corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#065f46", hover_color="#047857",
            command=self._restore_student,
        ).pack(side="right", padx=(8, 0))

    # ── Data ──────────────────────────────────────────────────────────── #

    def refresh(self):
        try:
            self._records = self.db.get_deleted_students()
        except Exception as e:
            self._records = []
            print(f"[DeleteHistory] Fetch error: {e}")
        self.after(0, self._render)

    def _render(self):
        self.tree.delete(*self.tree.get_children())

        if not self._records:
            self.lbl_stats.configure(text="No deleted students in archive.")
            return

        total_paid_sum = 0
        for i, rec in enumerate(self._records):
            try:
                student_data = json.loads(rec.get("student_data") or "{}")
                payments     = json.loads(rec.get("payments_snapshot") or "[]")
                installments = json.loads(rec.get("installments_snapshot") or "[]")

                total_paid = sum(float(p.get("amount_paid", 0)) for p in payments)
                total_paid_sum += total_paid

                inst_count = len(installments)
                paid_count = sum(
                    1 for inst in installments
                    if float(inst.get("amount_paid", 0)) >= float(inst.get("amount_due", 0)) - 0.01
                )

                del_at  = str(rec.get("deleted_at", "N/A"))[:16]
                del_by  = rec.get("deleted_by", "admin")
                course  = student_data.get("course", "N/A")
                name    = rec.get("student_name", "Unknown")

                tag = "even" if i % 2 == 0 else "odd"
                self.tree.insert("", "end", iid=rec["id"], values=(
                    name,
                    course,
                    f"₹{total_paid:,.0f}",
                    f"{paid_count}/{inst_count}",
                    del_at,
                    del_by,
                ), tags=(tag,))

            except Exception as e:
                print(f"[DeleteHistory] Row render error: {e}")

        self.lbl_stats.configure(
            text=f"📦  {len(self._records)} archived student(s)  ·  "
                 f"Total Paid (archived): ₹{total_paid_sum:,.0f}"
        )

    # ── Actions ───────────────────────────────────────────────────────── #

    def _get_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a record first.", parent=self)
            return None, None
        archive_id = sel[0]
        rec = next((r for r in self._records if r["id"] == archive_id), None)
        return archive_id, rec

    def _restore_student(self):
        archive_id, rec = self._get_selected()
        if not rec:
            return
        name = rec.get("student_name", "this student")
        if not messagebox.askyesno(
            "Restore Student",
            f'Restore "{name}" back to Student Directory?\n\n'
            f'All their installments and payment history will be fully restored.',
            parent=self
        ):
            return
        try:
            self.db.restore_student(archive_id)
            messagebox.showinfo(
                "✅ Restored",
                f'"{name}" has been successfully restored to the Student Directory!',
                parent=self
            )
            self.refresh()
        except Exception as e:
            messagebox.showerror("Error", f"Restore failed:\n{e}", parent=self)

    def _clear_from_local(self):
        archive_id, rec = self._get_selected()
        if not rec:
            return
        name = rec.get("student_name", "this student")
        student_id = rec.get("student_id", "")
        if not messagebox.askyesno(
            "Clear from Local",
            f'Remove "{name}" from THIS COMPUTER\'s database only?\n\n'
            f'⚠ The record will remain on Supabase Cloud and other synced devices.\n'
            f'Use this option on a secondary (laptop) device after the main PC has already deleted.',
            parent=self
        ):
            return
        try:
            self.db.clear_deleted_student(archive_id, student_id, local_only=True)
            messagebox.showinfo(
                "✅ Cleared Locally",
                f'"{name}" removed from this device\'s database.',
                parent=self
            )
            self.refresh()
        except Exception as e:
            messagebox.showerror("Error", f"Clear failed:\n{e}", parent=self)

    def _clear_from_both(self):
        archive_id, rec = self._get_selected()
        if not rec:
            return
        name = rec.get("student_name", "this student")
        student_id = rec.get("student_id", "")
        if not messagebox.askyesno(
            "⚠ PERMANENT DELETE",
            f'PERMANENTLY delete "{name}" from ALL databases?\n\n'
            f'This will remove data from:\n'
            f'  • This computer (Local MySQL)\n'
            f'  • Supabase Cloud\n\n'
            f'❌ This action CANNOT be undone!\n\n'
            f'Are you absolutely sure?',
            parent=self
        ):
            return
        # Double confirmation for destructive action
        if not messagebox.askyesno(
            "Final Confirmation",
            f'Last chance! Permanently delete "{name}"?',
            parent=self
        ):
            return
        try:
            self.db.clear_deleted_student(archive_id, student_id, local_only=False)
            messagebox.showinfo(
                "✅ Permanently Deleted",
                f'"{name}" has been permanently removed from all databases.',
                parent=self
            )
            self.refresh()
        except Exception as e:
            messagebox.showerror("Error", f"Permanent delete failed:\n{e}", parent=self)

    # ── Detail Popup ──────────────────────────────────────────────────── #

    def _show_detail(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        archive_id = sel[0]
        rec = next((r for r in self._records if r["id"] == archive_id), None)
        if not rec:
            return
        self._open_detail_popup(rec)

    def _open_detail_popup(self, rec):
        try:
            student_data = json.loads(rec.get("student_data") or "{}")
            payments     = json.loads(rec.get("payments_snapshot") or "[]")
            installments = json.loads(rec.get("installments_snapshot") or "[]")
        except Exception:
            student_data, payments, installments = {}, [], []

        modal = ctk.CTkToplevel(self)
        modal.title(f"Archive Details — {rec.get('student_name', 'Unknown')}")
        modal.geometry("620x640")
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        scroll = ctk.CTkScrollableFrame(modal, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        # Header
        hdr = ctk.CTkFrame(scroll, fg_color=(ORANGE, ORANGE_HOV), corner_radius=12)
        hdr.pack(fill="x", pady=(0, 16))
        ctk.CTkLabel(
            hdr, text=rec.get("student_name", "Unknown"),
            font=ctk.CTkFont(size=20, weight="bold"), text_color="white", anchor="w",
        ).pack(padx=20, pady=(16, 4), anchor="w")
        ctk.CTkLabel(
            hdr, text=f"Deleted on: {str(rec.get('deleted_at', ''))[:16]}  ·  By: {rec.get('deleted_by', 'admin')}",
            font=ctk.CTkFont(size=12), text_color="#fde8d8", anchor="w",
        ).pack(padx=20, pady=(0, 16), anchor="w")

        def _row(parent, label, value, color=None):
            r = ctk.CTkFrame(parent, fg_color="transparent")
            r.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(r, text=label, font=ctk.CTkFont(size=12), text_color="#94a3b8").pack(side="left")
            ctk.CTkLabel(r, text=str(value), font=ctk.CTkFont(size=13, weight="bold"),
                         text_color=color or "white").pack(side="right")

        # Student Info card
        info = ctk.CTkFrame(scroll, fg_color=NAVY_LIGHT, corner_radius=10)
        info.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(info, text="Student Info", font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=ORANGE).pack(anchor="w", padx=16, pady=(14, 6))
        _row(info, "Course", student_data.get("course", "N/A"))
        _row(info, "Phone", student_data.get("phone", "N/A"))
        _row(info, "Guardian", student_data.get("father_name", "N/A"))
        _row(info, "Address", student_data.get("address", "N/A"))
        ctk.CTkFrame(info, height=10, fg_color="transparent").pack()

        # Payments card
        if payments:
            pay_card = ctk.CTkFrame(scroll, fg_color=NAVY_LIGHT, corner_radius=10)
            pay_card.pack(fill="x", pady=(0, 12))
            ctk.CTkLabel(pay_card, text=f"Payment History ({len(payments)} records)",
                         font=ctk.CTkFont(size=14, weight="bold"), text_color=ORANGE).pack(
                anchor="w", padx=16, pady=(14, 6))
            for p in payments:
                _row(pay_card, str(p.get("payment_date", "N/A")),
                     f"₹{float(p.get('amount_paid', 0)):,.0f}", "#10b981")
            ctk.CTkFrame(pay_card, height=10, fg_color="transparent").pack()

        # Installments card
        if installments:
            inst_card = ctk.CTkFrame(scroll, fg_color=NAVY_LIGHT, corner_radius=10)
            inst_card.pack(fill="x", pady=(0, 12))
            ctk.CTkLabel(inst_card, text=f"Installment Schedule ({len(installments)} rows)",
                         font=ctk.CTkFont(size=14, weight="bold"), text_color=ORANGE).pack(
                anchor="w", padx=16, pady=(14, 6))
            for inst in installments:
                paid = float(inst.get("amount_paid", 0))
                due  = float(inst.get("amount_due", 0))
                status = "PAID" if paid >= due - 0.01 else "UNPAID"
                color  = "#10b981" if status == "PAID" else "#f87171"
                _row(inst_card,
                     f"Inst #{inst.get('inst_no', '?')} — Due: {inst.get('due_date', 'N/A')}",
                     f"₹{paid:,.0f} / ₹{due:,.0f}  [{status}]", color)
            ctk.CTkFrame(inst_card, height=10, fg_color="transparent").pack()

        ctk.CTkButton(
            scroll, text="Close", height=38, corner_radius=8,
            fg_color="#334155", hover_color="#475569",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=modal.destroy
        ).pack(fill="x", pady=(8, 0))
