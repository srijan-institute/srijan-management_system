"""
views/installment_status.py
----------------------------
Installment Status + Manager — per-row payment control with history.
Double-click or click Pay button to record Full / Partial / Delay.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import date, timedelta
import threading

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"

STATUS_CFG = {
    "PAID":     {"color": "#10b981", "label": "✔ PAID"},
    "OVERDUE":  {"color": "#ef4444", "label": "✖ OVERDUE"},
    "DUE SOON": {"color": "#eab308", "label": "⚠ DUE SOON"},
    "UPCOMING": {"color": "#3b82f6", "label": "● UPCOMING"},
}


# ── Payment Dialog ──────────────────────────────────────────────────────── #

class PaymentDialog(ctk.CTkToplevel):
    def __init__(self, parent, db, inst_row, on_done):
        super().__init__(parent)
        self.db       = db
        self.inst     = inst_row
        self.on_done  = on_done

        self.title(f"Record Payment — {inst_row['name']} Inst #{inst_row['inst_no']}")
        self.geometry("440x450")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color=NAVY)
        self._build()

    def _build(self):
        try:
            inst = self.inst
            due  = float(inst["amount_due"])
            paid = float(inst["amount_paid"])
            rem  = max(0, due - paid)

            ctk.CTkLabel(self, text=f"  {inst['name']}",
                font=ctk.CTkFont(size=16, weight="bold"), text_color="white", anchor="w",
            ).pack(fill="x", padx=20, pady=(18, 2))
            student = self.db.get_student_by_id(inst['student_id'])

            # Calculate full installment breakdown
            all_insts = self.db.get_installments(inst['student_id'])
            c_paid    = sum(1 for i in all_insts if i["status"] == "PAID")
            c_overdue = sum(1 for i in all_insts if i["status"] == "OVERDUE")
            c_pending = len(all_insts) - c_paid - c_overdue

            if student:
                total_paid   = float(student.get('total_paid', 0))
                bal          = float(student.get('balance', 0))
                summary_text = f"Total Paid: ₹{total_paid:,.0f}  |  Balance Left: ₹{bal:,.0f}"
            else:
                summary_text = ""

            ctk.CTkLabel(self,
                text=f"  {inst['course']}  ·  Inst #{inst['inst_no']}  ·  Due: {inst['_due_str']}",
                font=ctk.CTkFont(size=11), text_color="#94a3b8", anchor="w",
            ).pack(fill="x", padx=20, pady=(0, 4))

            if summary_text:
                ctk.CTkLabel(self, text=f"  {summary_text}",
                    font=ctk.CTkFont(size=11), text_color="#64748b", anchor="w",
                ).pack(fill="x", padx=20, pady=(0, 4))

            # Installment breakdown chips
            bd_frame = ctk.CTkFrame(self, fg_color="#1e293b", corner_radius=8)
            bd_frame.pack(fill="x", padx=20, pady=(0, 10))
            chips = [
                (f"Total: {len(all_insts)}", "white"),
                (f"✔ Paid: {c_paid}",        "#10b981"),
                (f"● Pending: {c_pending}",  "#f97316"),
            ]
            if c_overdue > 0:
                chips.append((f"✖ Overdue: {c_overdue}", "#ef4444"))
            for txt, clr in chips:
                ctk.CTkLabel(bd_frame, text=txt,
                    font=ctk.CTkFont(size=11, weight="bold"), text_color=clr,
                ).pack(side="left", padx=12, pady=8)

            # This-installment info bar
            bar = ctk.CTkFrame(self, fg_color="#0f172a", corner_radius=8)
            bar.pack(fill="x", padx=20, pady=(0, 10))
            for lbl, val, clr in [
                ("This Inst. Due", f"₹{due:,.0f}",  "white"),
                ("Paid So Far",    f"₹{paid:,.0f}", "#10b981"),
                ("Remaining",      f"₹{rem:,.0f}",  "#f97316"),
            ]:
                col = ctk.CTkFrame(bar, fg_color="transparent")
                col.pack(side="left", expand=True, padx=10, pady=10)
                ctk.CTkLabel(col, text=lbl, font=ctk.CTkFont(size=10),
                    text_color="#64748b").pack()
                ctk.CTkLabel(col, text=val, font=ctk.CTkFont(size=14, weight="bold"),
                    text_color=clr).pack()

            # Mode selector
            ctk.CTkLabel(self, text="Payment Mode:", font=ctk.CTkFont(size=12),
                text_color="#94a3b8", anchor="w").pack(fill="x", padx=20, pady=(0, 4))
            self.var_mode = ctk.StringVar(value="Full")
            mode_f = ctk.CTkFrame(self, fg_color="transparent")
            mode_f.pack(fill="x", padx=20, pady=(0, 10))
            for m in ["Full", "Partial", "Delay"]:
                ctk.CTkRadioButton(mode_f, text=m, variable=self.var_mode, value=m,
                    font=ctk.CTkFont(size=12), text_color="white",
                    fg_color=ORANGE, hover_color=ORANGE_HOV,
                    command=self._on_mode_change,
                ).pack(side="left", padx=(0, 18))

            # Amount entry
            amt_f = ctk.CTkFrame(self, fg_color="transparent")
            amt_f.pack(fill="x", padx=20, pady=(0, 8))
            ctk.CTkLabel(amt_f, text="Amount (₹):", font=ctk.CTkFont(size=12),
                text_color="#94a3b8", anchor="w").pack(fill="x")
            self.ent_amount = ctk.CTkEntry(amt_f, placeholder_text=f"e.g. {int(rem)}",
                height=38, corner_radius=8)
            self.ent_amount.insert(0, str(int(rem)))
            self.ent_amount.pack(fill="x", pady=(4, 0))

            # Delay date (hidden by default)
            self.delay_f = ctk.CTkFrame(self, fg_color="transparent")
            ctk.CTkLabel(self.delay_f, text="New Due Date (for Delay):",
                font=ctk.CTkFont(size=12), text_color="#94a3b8", anchor="w").pack(fill="x")
            try:
                from tkcalendar import DateEntry
                self.de_delay = DateEntry(self.delay_f, date_pattern="yyyy-mm-dd",
                    background=ORANGE, foreground="white", headersbackground=NAVY,
                    normalbackground=NAVY_LIGHT, normalforeground="white",
                    font=("Segoe UI", 11), width=18, mindate=date.today())
            except ImportError:
                self.de_delay = ctk.CTkEntry(self.delay_f, placeholder_text="YYYY-MM-DD")
            self.de_delay.pack(fill="x", pady=(4, 0))
            # delay_f is NOT packed here — shown only when Delay mode selected

            # Buttons
            ctk.CTkButton(self, text="✔  Confirm Payment", height=42, corner_radius=10,
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color=ORANGE, hover_color=ORANGE_HOV,
                command=self._confirm,
            ).pack(fill="x", padx=20, pady=(8, 4))
            ctk.CTkButton(self, text="Cancel", height=36, corner_radius=10,
                fg_color="transparent", border_width=1, border_color="#334155",
                text_color="#94a3b8", hover_color="#1e293b",
                command=self.destroy,
            ).pack(fill="x", padx=20, pady=(0, 16))

        except Exception as e:
            import traceback
            traceback.print_exc()
            ctk.CTkLabel(self,
                text=f"⚠ Could not load dialog:\n{e}",
                text_color="#ef4444", font=ctk.CTkFont(size=12),
                wraplength=380,
            ).pack(pady=30, padx=20)
            ctk.CTkButton(self, text="Close", command=self.destroy,
                fg_color=NAVY_LIGHT).pack(pady=4)

    def _on_mode_change(self):
        mode = self.var_mode.get()
        rem  = max(0, float(self.inst["amount_due"]) - float(self.inst["amount_paid"]))
        if mode == "Full":
            self.ent_amount.delete(0, "end")
            self.ent_amount.insert(0, str(int(rem)))
            self.ent_amount.configure(state="normal")
            self.delay_f.pack_forget()
        elif mode == "Partial":
            self.ent_amount.delete(0, "end")
            self.ent_amount.configure(state="normal")
            self.delay_f.pack_forget()
        else:  # Delay
            self.ent_amount.delete(0, "end")
            self.ent_amount.configure(state="disabled")
            # Pack delay_f before the Confirm button (second-to-last child)
            children = self.winfo_children()
            if len(children) >= 2:
                self.delay_f.pack(fill="x", padx=20, pady=(0, 8),
                                  before=children[-2])
            else:
                self.delay_f.pack(fill="x", padx=20, pady=(0, 8))

    def _confirm(self):
        mode    = self.var_mode.get()
        inst_id = self.inst["inst_id"]
        today   = str(date.today())

        # Read values synchronously
        if mode == "Delay":
            try:
                nd = str(self.de_delay.get_date())
            except AttributeError:
                nd = self.de_delay.get().strip()
            amt = 0
        else:
            amt_str = self.ent_amount.get().strip()
            if not amt_str:
                messagebox.showwarning("Input", "Enter an amount.", parent=self)
                return
            amt = float(amt_str)
            if amt <= 0:
                messagebox.showwarning("Input", "Amount must be positive.", parent=self)
                return
            nd = None

        def _db_task():
            if mode == "Delay":
                self.db.mark_installment_split(inst_id, nd)
                # Also update due_date
                conn_is_temp = self.db.pool.get_connection()
                cursor = conn_is_temp.cursor()
                cursor.execute(
                    "UPDATE installment_schedules SET due_date=%s WHERE id=%s",
                    (nd, inst_id))
                conn_is_temp.commit(); conn_is_temp.close()
                cursor.close()
            else:
                self.db.record_installment_payment(inst_id, amt, today, payment_info=mode)

        def _on_success(_):
            self.destroy()
            self.on_done()

        def _on_error(err):
            messagebox.showerror("Error", str(err), parent=self)

        try:
            loader = self.winfo_toplevel().loader
            loader.start_task(
                task_func=_db_task,
                status_text="Recording Payment...",
                on_complete=_on_success,
                on_error=_on_error,
                min_duration=2.0
            )
        except AttributeError:
            try:
                _db_task()
                _on_success(None)
            except Exception as e:
                _on_error(e)


# ── Student Installments Summary Dialog ─────────────────────────────────── #

class StudentInstallmentsDialog(ctk.CTkToplevel):
    """Shows ALL installments for a student with inline Pay/Later actions."""
    SCFG = {
        "PAID":     {"bg": "#022c22", "fg": "#6ee7b7", "badge": "#059669", "icon": "✔ PAID"},
        "OVERDUE":  {"bg": "#450a0a", "fg": "#fca5a5", "badge": "#dc2626", "icon": "✖ OVERDUE"},
        "DUE SOON": {"bg": "#422006", "fg": "#fde047", "badge": "#ca8a04", "icon": "⚠ DUE SOON"},
        "UPCOMING": {"bg": "#1e1b4b", "fg": "#93c5fd", "badge": "#3b82f6", "icon": "● UPCOMING"},
    }

    def __init__(self, parent, db, student_id, student_name, on_done):
        super().__init__(parent)
        self.db           = db
        self.student_id   = student_id
        self.student_name = student_name
        self.on_done      = on_done
        self._parent      = parent

        self.title(f"Installments — {student_name}")
        self.geometry("680x560")
        self.resizable(True, True)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color=NAVY)
        self._build()

    def _build(self):
        # ── Header ──
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=20, pady=(18, 6))
        ctk.CTkLabel(hdr, text=self.student_name,
            font=ctk.CTkFont(size=18, weight="bold"), text_color="white", anchor="w",
        ).pack(side="left")
        ctk.CTkButton(hdr, text="✕ Close", width=70, height=28, corner_radius=6,
            fg_color=NAVY_LIGHT, hover_color="#334155", text_color="#94a3b8",
            command=self.destroy,
        ).pack(side="right")

        # ── Overall summary bar ──
        student = self.db.get_student_by_id(self.student_id)
        if student:
            total_fee  = float(student.get("total_course_fee", 0))
            total_paid = float(student.get("total_paid", 0))
            balance    = float(student.get("balance", 0))
            bar = ctk.CTkFrame(self, fg_color="#1e293b", corner_radius=8)
            bar.pack(fill="x", padx=20, pady=(0, 10))
            for lbl, val, clr in [
                ("Total Fee",    f"₹{total_fee:,.0f}",  "white"),
                ("Total Paid",   f"₹{total_paid:,.0f}", "#10b981"),
                ("Balance Left", f"₹{balance:,.0f}",    "#f97316"),
            ]:
                col = ctk.CTkFrame(bar, fg_color="transparent")
                col.pack(side="left", expand=True, padx=10, pady=10)
                ctk.CTkLabel(col, text=lbl, font=ctk.CTkFont(size=10),
                    text_color="#64748b").pack()
                ctk.CTkLabel(col, text=val, font=ctk.CTkFont(size=15, weight="bold"),
                    text_color=clr).pack()

        ctk.CTkFrame(self, height=1, fg_color="#334155").pack(fill="x", padx=20, pady=(0, 6))

        # ── Column labels ──
        hdr2 = ctk.CTkFrame(self, fg_color="transparent")
        hdr2.pack(fill="x", padx=24)
        for txt, w in [("Inst", 40), ("Due Date", 90), ("Amount (₹)", 90),
                       ("Paid (₹)", 75), ("Remaining", 75), ("Status", 90), ("Actions", 130)]:
            ctk.CTkLabel(hdr2, text=txt, width=w,
                font=ctk.CTkFont(size=11, weight="bold"), text_color="#64748b", anchor="w",
            ).pack(side="left", padx=2)

        ctk.CTkFrame(self, height=1, fg_color="#1e293b").pack(fill="x", padx=20, pady=(4, 4))

        # ── Scrollable installment rows ──
        self.sf = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        self.sf.pack(fill="both", expand=True, padx=20, pady=(0, 8))

        # Status label
        self.lbl_status = ctk.CTkLabel(self, text="", font=ctk.CTkFont(size=11), anchor="w")
        self.lbl_status.pack(fill="x", padx=24, pady=(0, 10))

        self._render_rows()

    def _render_rows(self):
        for w in self.sf.winfo_children():
            w.destroy()

        insts = self.db.get_installments(self.student_id)
        student = self.db.get_student_by_id(self.student_id)

        if not insts:
            ctk.CTkLabel(self.sf, text="No installments found.",
                text_color="#64748b", font=ctk.CTkFont(size=13)).pack(pady=20)
            return

        for inst in insts:
            status = inst.get("status", "UPCOMING")
            if status == "PARTIAL":
                status = "UPCOMING"  # No partial in new paradigm
            cfg = self.SCFG.get(status, self.SCFG["UPCOMING"])
            is_paid = (status == "PAID")

            row = ctk.CTkFrame(self.sf, fg_color=cfg["bg"], corner_radius=8)
            row.pack(fill="x", pady=3)

            dd = inst["due_date"]
            if isinstance(dd, str):
                from datetime import date as _d
                dd = _d.fromisoformat(dd[:10])
            due_str = dd.strftime("%d %b %Y")
            due  = float(inst["amount_due"])
            paid = float(inst["amount_paid"])
            rem  = max(0.0, due - paid)

            ctk.CTkLabel(row, text=f"#{inst['inst_no']}", width=40,
                font=ctk.CTkFont(size=13, weight="bold"), text_color=cfg["fg"], anchor="w",
            ).pack(side="left", padx=(10, 2), pady=10)
            ctk.CTkLabel(row, text=due_str, width=90,
                font=ctk.CTkFont(size=11), text_color=cfg["fg"], anchor="w",
            ).pack(side="left", padx=2)

            # Editable amount entry (only for unpaid)
            ent_amt = ctk.CTkEntry(row, width=80, height=28, corner_radius=6,
                border_width=1, border_color=("#334155", "#334155"))
            ent_amt.insert(0, f"{due:,.0f}")
            if is_paid:
                ent_amt.configure(state="disabled")
            ent_amt.pack(side="left", padx=2)

            ctk.CTkLabel(row, text=f"₹{paid:,.0f}", width=75,
                font=ctk.CTkFont(size=11), text_color="#10b981", anchor="e",
            ).pack(side="left", padx=2)
            ctk.CTkLabel(row, text=f"₹{rem:,.0f}", width=75,
                font=ctk.CTkFont(size=11), text_color="#f97316" if rem > 0 else "#10b981", anchor="e",
            ).pack(side="left", padx=2)

            # Status badge
            badge = ctk.CTkFrame(row, fg_color=cfg["badge"], corner_radius=5, width=80, height=24)
            badge.pack_propagate(False)
            badge.pack(side="left", padx=(6, 2), pady=7)
            ctk.CTkLabel(badge, text=cfg["icon"],
                font=ctk.CTkFont(size=9, weight="bold"), text_color="white",
            ).pack(expand=True)

            # Action buttons for unpaid
            if not is_paid:
                ctk.CTkButton(row, text="✅ Pay", width=55, height=24, corner_radius=5,
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color="#059669", hover_color="#047857",
                    command=lambda i=inst, e=ent_amt: self._pay_row(i, e),
                ).pack(side="left", padx=(4, 2))

                ctk.CTkButton(row, text="⏳", width=32, height=24, corner_radius=5,
                    font=ctk.CTkFont(size=10, weight="bold"),
                    fg_color="#f59e0b", hover_color="#d97706",
                    command=lambda i=inst: self._later_row(i),
                ).pack(side="left", padx=(0, 4))

    def _pay_row(self, inst, ent_amt):
        """Inline pay with confirmation — matching Manage Installments logic."""
        try:
            pay_amt = float(ent_amt.get().replace(",", "").strip() or 0)
        except ValueError:
            self.lbl_status.configure(text="⚠ Invalid amount.", text_color="#dc2626")
            return

        if pay_amt <= 0:
            self.lbl_status.configure(text="⚠ Amount must be > ₹0.", text_color="#dc2626")
            return

        original_due = float(inst["amount_due"])
        if pay_amt > original_due + 0.01:
            self.lbl_status.configure(text="⚠ Cannot exceed due amount.", text_color="#dc2626")
            return

        remainder = round(original_due - pay_amt, 2) if pay_amt < original_due - 0.01 else 0

        msg = (f"Confirm Payment — Installment #{inst['inst_no']}?\n\n"
               f"  Paying Now:     ₹{pay_amt:,.2f}\n"
               f"  Original Due:   ₹{original_due:,.2f}\n")
        if remainder > 0:
            msg += f"  Remaining:      ₹{remainder:,.2f}  (new installment)\n"
        else:
            msg += f"  Remaining:      ₹0  (fully paid)\n"
        msg += "\nThis action is permanent."

        if not messagebox.askyesno("Confirm Payment", msg, parent=self):
            return

        from datetime import date as _date
        sid = inst["student_id"]

        try:
            if abs(pay_amt - original_due) > 0.01:
                self.db.update_installment(inst["id"], str(inst["due_date"]), pay_amt)

            self.db.record_installment_payment(
                inst_id=inst["id"],
                amount=pay_amt,
                payment_date=_date.today().strftime("%Y-%m-%d"),
                payment_info=f"Installment #{inst['inst_no']}"
            )

            if remainder > 0:
                all_insts = self.db.get_installments(sid)
                max_no = max((i["inst_no"] for i in all_insts), default=0)
                import calendar
                today = _date.today()
                m = today.month + 1
                y = today.year + (m - 1) // 12
                m = ((m - 1) % 12) + 1
                day = min(today.day, calendar.monthrange(y, m)[1])
                next_date = _date(y, m, day).strftime("%Y-%m-%d")
                self.db.add_single_installment(sid, max_no + 1, next_date, remainder)

            self.lbl_status.configure(
                text=f"✅ ₹{pay_amt:,.2f} paid for Inst #{inst['inst_no']}!",
                text_color="#059669")
            self._render_rows()
            self.on_done()
        except Exception as e:
            self.lbl_status.configure(text=f"✖ {e}", text_color="#dc2626")

    def _later_row(self, inst):
        """Mark installment for later — sets split_due_date."""
        try:
            self.db.mark_installment_split(inst["id"], str(date.today()))
            self.lbl_status.configure(
                text=f"⏳ Installment #{inst['inst_no']} marked for later.",
                text_color="#f59e0b")
            self._render_rows()
            self.on_done()
        except Exception as e:
            self.lbl_status.configure(text=f"✖ {e}", text_color="#dc2626")


# ── Main View ───────────────────────────────────────────────────────────── #

class InstallmentStatusView(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db        = db
        self._all_data = []
        self._filtered_data = []
        self.current_page = 1
        self.page_size = 20
        self._build_ui()
        self.after(400, self.refresh)

    # ── UI ──────────────────────────────────────────────────────────── #

    def _build_ui(self):
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=30, pady=(22, 6))

        ctk.CTkLabel(hdr, text="Installment Manager",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(hdr,
            text="View & manage every installment — due dates, payments, status at a glance",
            font=ctk.CTkFont(size=12), text_color="#64748b",
        ).pack(anchor="w")

        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(6, 10))

        # Controls
        ctrl = ctk.CTkFrame(self, fg_color="transparent")
        ctrl.pack(fill="x", padx=30, pady=(0, 8))

        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", self._on_search_type)
        self.ent_search = ctk.CTkEntry(ctrl, textvariable=self.var_search,
            placeholder_text="🔍  Search student name or ID…",
            height=38, corner_radius=8, width=240,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        self.ent_search.pack(side="left", padx=(0, 8))
        
        self.suggest_frame = ctk.CTkScrollableFrame(
            self, fg_color=("#f1f5f9", "#0f172a"),
            border_width=1, border_color=("#e2e8f0", "#334155"),
            width=240, height=120, corner_radius=8
        )
        
        # Hide dropdown on focus out
        def _on_focus_out(e):
            self.after(150, lambda: self.suggest_frame.place_forget() if str(self.focus_get()) not in [str(w) for w in self.suggest_frame.winfo_children()] else None)
        self.ent_search.bind("<FocusOut>", _on_focus_out)

        self.var_filter = ctk.StringVar(value="All Status")
        ctk.CTkOptionMenu(ctrl,
            values=["All Status", "OVERDUE", "DUE SOON", "UPCOMING", "PAID"],
            variable=self.var_filter, width=120, height=38, corner_radius=8,
            fg_color=("#f8fafc", NAVY), button_color=ORANGE,
            button_hover_color=ORANGE_HOV,
            command=lambda _: self._apply_filter(),
        ).pack(side="left", padx=(0, 8))
        
        from views.add_student import AddStudentView
        self.var_course_filter = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(ctrl,
            values=["All"] + AddStudentView.COURSES,
            variable=self.var_course_filter, width=120, height=38, corner_radius=8,
            fg_color=("#f8fafc", NAVY), button_color=ORANGE,
            button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        ).pack(side="left", padx=(0, 8))

        self.var_inst_filter = ctk.StringVar(value="All Installments")
        self.opt_inst_filter = ctk.CTkOptionMenu(
            ctrl, variable=self.var_inst_filter,
            values=["All Installments", "Inst #1", "Inst #2", "Inst #3", "Inst #4", "Inst #5", "Inst #6"],
            width=140, height=38, corner_radius=8,
            fg_color=("#f8fafc", NAVY), button_color=ORANGE,
            button_hover_color=ORANGE_HOV,
            command=lambda _: self._apply_filter(),
        )
        self.opt_inst_filter.pack(side="left", padx=(0, 8))

        ctk.CTkButton(ctrl, text="🔄  Refresh", width=105, height=38, corner_radius=8,
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self.refresh,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(ctrl, text="💳  Pay Selected", width=120, height=38, corner_radius=8,
            fg_color="#059669", hover_color="#047857",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._pay_selected,
        ).pack(side="left")

        self.lbl_count = ctk.CTkLabel(ctrl, text="",
            font=ctk.CTkFont(size=11), text_color="#64748b")
        self.lbl_count.pack(side="right")

        # Metric cards
        self.metrics_row = ctk.CTkFrame(self, fg_color="transparent")
        self.metrics_row.pack(fill="x", padx=30, pady=(0, 10))

        # Treeview card
        card = ctk.CTkFrame(self, fg_color=("#ffffff", NAVY_LIGHT),
            corner_radius=12, border_width=1,
            border_color=("#e2e8f0", "#334155"))
        card.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        self._build_tree(card)

        # Hint
        ctk.CTkLabel(self,
            text="💡 Double-click a row to view all installments  |  Select row then click 💳 Pay Selected",
            font=ctk.CTkFont(size=10), text_color="#475569",
        ).pack(pady=(0, 4))

    def _build_tree(self, parent):
        tf = ctk.CTkFrame(parent, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=8, pady=8)
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("Inst.Treeview",
            background=NAVY_LIGHT, foreground="#f8fafc",
            rowheight=40, fieldbackground=NAVY_LIGHT, borderwidth=0,
            font=("Segoe UI", 11))
        style.configure("Inst.Treeview.Heading",
            background=NAVY, foreground="#cbd5e1",
            relief="flat", font=("Segoe UI", 12, "bold"), padding=(6, 8))
        style.map("Inst.Treeview",
            background=[("selected", ORANGE)],
            foreground=[("selected", "white")])

        cols = ("sid", "name", "course", "ctype",
                "inst_no", "due_date", "amount_due",
                "amount_paid", "remaining", "paid_on", "status")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings",
                                  style="Inst.Treeview", selectmode="browse")

        headers = [
            ("sid",        "Member ID",  120,  "center"),
            ("name",       "Student",    150, "w"),
            ("course",     "Course",     85,  "w"),
            ("ctype",      "Type",       120, "w"),
            ("inst_no",    "Inst #",     52,  "center"),
            ("due_date",   "Due Date",   95,  "center"),
            ("amount_due", "Due (₹)",    90,  "e"),
            ("amount_paid","Paid (₹)",   90,  "e"),
            ("remaining",  "Remaining",  90,  "e"),
            ("paid_on",    "Paid On",    95,  "center"),
            ("status",     "Status",     130, "center"),
        ]
        for col, text, width, anchor in headers:
            self.tree.heading(col, text=text, anchor=anchor,
                              command=lambda c=col: self._sort_by(c))
            self.tree.column(col, width=width, anchor=anchor, minwidth=60, stretch=True)

        vsb = ttk.Scrollbar(tf, orient="vertical",   command=self.tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        # Pagination Controls
        tf.rowconfigure(2, weight=0)
        pag_f = ctk.CTkFrame(tf, fg_color="transparent", height=36)
        pag_f.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        self.is_btn_prev = ctk.CTkButton(pag_f, text="< Previous", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._prev_page)
        self.is_btn_prev.pack(side="left", padx=15)

        self.is_lbl_page = ctk.CTkLabel(pag_f, text="Page 1 of 1",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#94a3b8")
        self.is_lbl_page.pack(side="left", expand=True)

        self.is_btn_next = ctk.CTkButton(pag_f, text="Next >", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._next_page)
        self.is_btn_next.pack(side="right", padx=15)

        self.tree.tag_configure("PAID",     background="#022c22", foreground="#6ee7b7")
        self.tree.tag_configure("OVERDUE",  background="#3b0a0a", foreground="#fca5a5")
        self.tree.tag_configure("DUE SOON", background="#422006", foreground="#fde047")
        self.tree.tag_configure("UPCOMING", background="#1e1b4b", foreground="#93c5fd")

        self.tree.bind("<Double-1>", self._on_double_click)
        self._sort_col = None
        self._sort_rev = False

    # ── Data ────────────────────────────────────────────────────────── #

    def refresh(self):
        self.lbl_count.configure(text="⏳ Loading…")

        def _fetch():
            try:
                today = date.today()
                conn_is2 = self.db.pool.get_connection()
                cursor = conn_is2.cursor(dictionary=True)

                try:
                    academic_year_filter = self.winfo_toplevel()._current_academic_year
                except Exception:
                    academic_year_filter = ""
                    
                where_ay = ""
                params_ay = []
                if academic_year_filter:
                    where_ay += " AND (s.academic_year = %s OR s.academic_year IS NULL OR s.academic_year = '')"
                    params_ay.append(academic_year_filter)
                    
                course_filter = getattr(self, "var_course_filter", ctk.StringVar(value="All")).get()
                if course_filter != "All":
                    where_ay += " AND s.course = %s"
                    params_ay.append(course_filter)
                
                params_ay = tuple(params_ay)

                cursor.execute(f"""
                    SELECT
                        i.id          AS inst_id,
                        i.student_id,
                        i.inst_no,
                        i.due_date,
                        i.amount_due,
                        i.amount_paid,
                        i.split_due_date,
                        s.name,
                        s.course,
                        s.course_type,
                        s.member_id
                    FROM installment_schedules i
                    JOIN students s ON i.student_id = s.id
                    WHERE s.is_advance_booking = FALSE
                      AND i.is_deleted = FALSE
                      AND (s.status IS NULL OR s.status != 'LEFT') {where_ay}
                    ORDER BY s.id, i.inst_no
                """, params_ay)
                rows = cursor.fetchall()
                cursor.close()
                conn_is2.close()

                from itertools import groupby
                rows.sort(key=lambda x: (x["student_id"], x["inst_no"]))

                result = []
                for sid, group in groupby(rows, key=lambda x: x["student_id"]):
                    has_past_due = False
                    insts_with_status = []
                    for r in group:
                        paid = float(r["amount_paid"])
                        due  = float(r["amount_due"])
                        dd   = r["due_date"]
                        if isinstance(dd, str):
                            dd = date.fromisoformat(dd[:10])

                        if paid >= due - 0.01:
                            status = "PAID"
                        else:
                            if has_past_due:
                                status = "OVERDUE"
                            elif dd < today:
                                status = "OVERDUE"
                                has_past_due = True
                            elif dd <= today + timedelta(days=3):
                                status = "DUE SOON"
                            else:
                                status = "UPCOMING"

                        paid_on = ""
                        if status == "PAID":
                            if r.get("split_due_date"):
                                paid_on = str(r["split_due_date"])
                            else:
                                paid_on = "—"

                        insts_with_status.append({
                            **r,
                            "_status":    status,
                            "_due":       dd,
                            "_due_str":   dd.strftime("%d %b %Y"),
                            "_remaining": max(0.0, due - paid),
                            "_paid_on":   paid_on,
                        })

                    if insts_with_status:
                        active_inst = next((i for i in insts_with_status if i["_status"] != "PAID"), None)
                        if active_inst:
                            result.append(active_inst)
                        else:
                            result.append(insts_with_status[-1])

                import re
                def get_sort_val(item):
                    m = re.search(r'\d+', item.get("member_id", ""))
                    return int(m.group()) if m else item.get("member_id", "")
                    
                result.sort(key=get_sort_val)
                self.after(0, lambda: self._render(result))
            except Exception as e:
                self.after(0, lambda: self.lbl_count.configure(
                    text=f"⚠ Error: {e}", text_color="#dc2626"))

        import threading
        threading.Thread(target=_fetch, daemon=True).start()

    def _render(self, data):
        self._all_data = data
        self._apply_filter()
        self._update_metrics(data)

    def _on_search_type(self, *args):
        if getattr(self, '_is_selecting', False):
            return
            
        if not hasattr(self, 'var_filter'):
            return
            
        self._apply_filter() # Trigger live table filter
        
        query = self.var_search.get().strip()
        if not query:
            self.suggest_frame.place_forget()
            return
            
        def _update_suggestions():
            try:
                academic_year_filter = self.winfo_toplevel()._current_academic_year
            except Exception:
                academic_year_filter = ""
                
            try:
                results = self.db.search_students(query, "All", academic_year_filter)
                self.after(0, lambda: self._render_suggestions(results))
            except Exception:
                pass
            
        import threading
        threading.Thread(target=_update_suggestions, daemon=True).start()

    def _render_suggestions(self, results):
        for child in self.suggest_frame.winfo_children():
            child.destroy()
            
        if not results:
            self.suggest_frame.place_forget()
            return
            
        self.suggest_frame.place(in_=self.ent_search, relx=0, rely=1.0, y=2)
        self.suggest_frame.lift()
        
        for s in results[:6]: # Show top 6 matches
            btn_text = f"{s['name']} (ID: {s.get('member_id') or s['id']})"
            btn = ctk.CTkButton(
                self.suggest_frame, text=btn_text, anchor="w", font=ctk.CTkFont(size=12),
                fg_color="transparent", text_color=("#0f172a", "#f8fafc"),
                hover_color=("#e2e8f0", "#1e293b"), height=28, corner_radius=6,
                command=lambda name=s['name']: self._select_suggestion(name)
            )
            btn.pack(fill="x", padx=2, pady=1)

    def _select_suggestion(self, name):
        self._is_selecting = True
        self.var_search.set(name)
        self._is_selecting = False
        
        self.suggest_frame.place_forget()
        self._apply_filter()

    def _apply_filter(self):
        q    = self.var_search.get().strip().lower()
        filt = self.var_filter.get()
        data = self._all_data

        if q:
            data = [r for r in data if
                    q in r["name"].lower() or q in str(r.get("member_id", "")).lower() or q in str(r["student_id"])]
        if filt != "All Status":
            data = [r for r in data if r["_status"] == filt]
            
        inst_filt = getattr(self, 'var_inst_filter', ctk.StringVar(value="All Installments")).get()
        if inst_filt != "All Installments":
            try:
                inst_num = int(inst_filt.replace("Inst #", ""))
                data = [r for r in data if r["inst_no"] == inst_num]
            except ValueError:
                pass

        self._filtered_data = data
        self.current_page = 1
        self._fill_tree()
        students = len({r["student_id"] for r in data})
        self.lbl_count.configure(
            text=f"Showing {students} student records  |  {len(data)} installments",
            text_color="#64748b")

    def _next_page(self):
        self.current_page += 1
        self._fill_tree()

    def _prev_page(self):
        self.current_page -= 1
        self._fill_tree()

    def _fill_tree(self, data=None):
        if data is not None:
            self._filtered_data = data
            self.current_page = 1

        all_data = self._filtered_data
        total = len(all_data)
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        self.current_page = max(1, min(self.current_page, total_pages))

        start = (self.current_page - 1) * self.page_size
        end   = start + self.page_size
        page_data = all_data[start:end]

        self.is_lbl_page.configure(text=f"Page {self.current_page} of {total_pages}  ({total} rows)")
        self.is_btn_prev.configure(state="normal" if self.current_page > 1 else "disabled")
        self.is_btn_next.configure(state="normal" if self.current_page < total_pages else "disabled")

        self.tree.delete(*self.tree.get_children())
        for r in page_data:
            st    = r["_status"]
            label = STATUS_CFG[st]["label"]
            self.tree.insert("", "end", iid=r["inst_id"], values=(
                r.get("member_id") or f"#{str(r['student_id'])[:8]}",
                r["name"],
                r["course"],
                r.get("course_type", "Annual"),
                f"#{r['inst_no']}",
                r["_due_str"],
                f"₹{float(r['amount_due']):,.0f}",
                f"₹{float(r['amount_paid']):,.0f}",
                f"₹{r['_remaining']:,.0f}",
                r["_paid_on"] or "—",
                label,
            ), tags=(st,))

    def _update_metrics(self, data):
        for w in self.metrics_row.winfo_children():
            w.destroy()

        counts  = {k: 0   for k in STATUS_CFG}
        amounts = {k: 0.0 for k in STATUS_CFG}
        for r in data:
            st = r["_status"]
            counts[st]  += 1
            amounts[st] += r["_remaining"]

        display = [
            ("🔴 Overdue",  "OVERDUE",  f"₹{amounts['OVERDUE']:,.0f}"),
            ("🟡 Due Soon", "DUE SOON", f"₹{amounts['DUE SOON']:,.0f}"),
            ("🔵 Upcoming", "UPCOMING", f"₹{amounts['UPCOMING']:,.0f}"),
            ("🟢 Paid",     "PAID",     f"{counts['PAID']} cleared"),
        ]
        for title, key, sub in display:
            color = STATUS_CFG[key]["color"]
            card  = ctk.CTkFrame(self.metrics_row,
                fg_color=("#ffffff", NAVY_LIGHT), corner_radius=10,
                border_width=2, border_color=color)
            card.pack(side="left", fill="both", expand=True, padx=(0, 10))
            ctk.CTkLabel(card, text=title,
                font=ctk.CTkFont(size=11), text_color="#64748b",
            ).pack(anchor="w", padx=14, pady=(10, 2))
            ctk.CTkLabel(card, text=str(counts[key]),
                font=ctk.CTkFont(size=22, weight="bold"), text_color=color,
            ).pack(anchor="w", padx=14)
            ctk.CTkLabel(card, text=sub,
                font=ctk.CTkFont(size=11), text_color="#64748b",
            ).pack(anchor="w", padx=14, pady=(0, 10))

    # ── Actions ─────────────────────────────────────────────────────── #

    def _pay_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select Row",
                "Please click a row first, then press Pay.", parent=self)
            return
        inst_id = sel[0]
        row = next((r for r in self._all_data if r["inst_id"] == inst_id), None)
        if not row:
            return
        if row["_status"] == "PAID":
            messagebox.showinfo("Already Paid",
                f"Installment #{row['inst_no']} is already fully paid.", parent=self)
            return
        # Open the student's full installment dialog with inline pay
        StudentInstallmentsDialog(
            self, self.db,
            student_id=row["student_id"],
            student_name=row["name"],
            on_done=self.refresh,
        )

    def _on_double_click(self, event):
        """Open full installment summary for the clicked student."""
        sel = self.tree.selection()
        if not sel:
            return
        inst_id = sel[0]
        row = next((r for r in self._all_data if r["inst_id"] == inst_id), None)
        if not row:
            return
        StudentInstallmentsDialog(
            self, self.db,
            student_id=row["student_id"],
            student_name=row["name"],
            on_done=self.refresh,
        )

    def _sort_by(self, col):
        """Click column header to sort."""
        data = list(self._all_data)
        col_map = {
            "sid":        lambda r: r["student_id"],
            "name":       lambda r: r["name"].lower(),
            "course":     lambda r: r["course"].lower(),
            "ctype":      lambda r: r.get("course_type", ""),
            "inst_no":    lambda r: r["inst_no"],
            "due_date":   lambda r: r["_due"],
            "amount_due": lambda r: float(r["amount_due"]),
            "amount_paid":lambda r: float(r["amount_paid"]),
            "remaining":  lambda r: r["_remaining"],
            "status":     lambda r: r["_status"],
        }
        if col not in col_map:
            return
        if self._sort_col == col:
            self._sort_rev = not self._sort_rev
        else:
            self._sort_col = col
            self._sort_rev = False
        data.sort(key=col_map[col], reverse=self._sort_rev)
        self._all_data = data
        self._apply_filter()
