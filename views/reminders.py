"""
views/reminders.py
------------------
Payment Reminder Center — shows students with overdue/due-soon installments.
Month filter removed. Based on installment_schedules table.
"""

import customtkinter as ctk
from tkinter import messagebox
from datetime import date, timedelta

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"

# Keep MONTHS exported so app.py badge_count logic doesn't break
MONTHS = [
    "January","February","March","April","May","June",
    "July","August","September","October","November","December",
]


class RemindersView(ctk.CTkFrame):
    badge_count: int = 0

    def __init__(self, parent, db, toast=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db    = db
        self.toast = toast
        self._notified: set = set()
        self.all_due_rows = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 10))

        title_f = ctk.CTkFrame(header, fg_color="transparent")
        title_f.pack(side="left")
        ctk.CTkLabel(
            title_f, text="Payment Reminders",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_f, text="Students with overdue or upcoming installments",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12),
            text_color="#64748b",
        ).pack(anchor="w")

        ctk.CTkButton(
            header, text="⟳  Refresh", width=120, height=38, corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self.refresh,
        ).pack(side="right", padx=(10, 0))

        # Filter bar (new row)
        filter_f = ctk.CTkFrame(self, fg_color="transparent")
        filter_f.pack(fill="x", padx=30, pady=(0, 10))

        self.ent_search = ctk.CTkEntry(
            filter_f, placeholder_text="Search student name...",
            width=200, height=38, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#3f3f46")
        )
        self.ent_search.pack(side="left", padx=(0, 10))
        self.ent_search.bind("<KeyRelease>", self.apply_filters)
        
        self.var_course_filter = ctk.StringVar(value="All Courses")
        self.opt_course_filter = ctk.CTkOptionMenu(
            filter_f, variable=self.var_course_filter,
            values=["All Courses", "NEET", "JEE", "6th", "7th", "8th", "9th", "10th", "11th", "12th"],
            width=130, height=38, corner_radius=8,
            fg_color=NAVY_LIGHT, button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=self.apply_filters
        )
        self.opt_course_filter.pack(side="left", padx=(0, 10))

        self.var_status_filter = ctk.StringVar(value="All Status")
        self.opt_status_filter = ctk.CTkOptionMenu(
            filter_f, variable=self.var_status_filter,
            values=["All Status", "Overdue", "Due Soon"],
            width=130, height=38, corner_radius=8,
            fg_color=NAVY_LIGHT, button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=self.apply_filters
        )
        self.opt_status_filter.pack(side="left", padx=(0, 10))

        self.var_inst_filter = ctk.StringVar(value="All Installments")
        self.opt_inst_filter = ctk.CTkOptionMenu(
            filter_f, variable=self.var_inst_filter,
            values=["All Installments", "Inst #1", "Inst #2", "Inst #3", "Inst #4", "Inst #5", "Inst #6"],
            width=130, height=38, corner_radius=8,
            fg_color=NAVY_LIGHT, button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=self.apply_filters
        )
        self.opt_inst_filter.pack(side="left", padx=(0, 10))
        
        self.var_medium_filter = ctk.StringVar(value="All Mediums")
        self.opt_medium_filter = ctk.CTkOptionMenu(
            filter_f, variable=self.var_medium_filter,
            values=["All Mediums", "English", "Hindi"],
            width=120, height=38, corner_radius=8,
            fg_color=NAVY_LIGHT, button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=self.apply_filters
        )
        self.opt_medium_filter.pack(side="left")

        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(0, 14)
        )

        # Info banner
        self.banner = ctk.CTkFrame(
            self, fg_color=("#fff7ed", "#431407"),
            corner_radius=12, border_width=1, border_color=ORANGE,
        )
        self.banner.pack(fill="x", padx=30, pady=(0, 14))
        bi = ctk.CTkFrame(self.banner, fg_color="transparent")
        bi.pack(fill="x", padx=18, pady=12)

        ctk.CTkLabel(
            bi, text="⚠", font=ctk.CTkFont(size=22), text_color=ORANGE,
        ).pack(side="left", padx=(0, 12))
        self.lbl_banner = ctk.CTkLabel(
            bi, text="Checking due installments…",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
            text_color=(ORANGE, "#fed7aa"), anchor="w",
        )
        self.lbl_banner.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            bi, text=f"Today: {date.today().strftime('%d %b %Y')}",
            font=ctk.CTkFont(size=11), text_color=("#b45309", "#fdba74"),
        ).pack(side="right")

        # Scrollable list
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=30, pady=(0, 20))

    def refresh(self, *_):
        today = date.today()
        in_7  = today + timedelta(days=7)

        try:
            # Fetch students with overdue/due-soon installments
            conn_rm = self.db.pool.get_connection()
            cursor = conn_rm.cursor(dictionary=True)
            
            try:
                academic_year_filter = self.winfo_toplevel()._current_academic_year
            except Exception:
                academic_year_filter = ""
                
            where_ay = ""
            params_ay = (in_7,)
            if academic_year_filter:
                where_ay = " AND (s.academic_year = %s OR s.academic_year IS NULL OR s.academic_year = '')"
                params_ay = (in_7, academic_year_filter)
                
            cursor.execute(f"""
                SELECT i.id AS inst_id, i.inst_no, i.due_date, i.amount_due, i.amount_paid, i.remark, i.last_reminded_at,
                       s.id AS student_id, s.name, s.course, s.phone, s.member_id, s.medium
                FROM installment_schedules i
                JOIN students s ON i.student_id = s.id
                WHERE i.amount_paid < i.amount_due
                  AND i.due_date <= %s
                  AND s.is_advance_booking = FALSE
                  AND i.is_deleted = FALSE
                  AND (s.status IS NULL OR s.status != 'LEFT')
                  {where_ay}
                ORDER BY i.due_date ASC
            """, params_ay)
            self.all_due_rows = cursor.fetchall()
            cursor.close()
            conn_rm.close()
        except Exception as e:
            messagebox.showerror("DB Error", f"Could not load reminders: {e}")
            return
            
        self.apply_filters()
        
    def apply_filters(self, *_):
        for w in self.scroll.winfo_children():
            w.destroy()
            
        filtered_rows = self.all_due_rows.copy()
        today = date.today()
            
        # Filter by installment if selected
        filter_val = getattr(self, 'var_inst_filter', ctk.StringVar(value="All Installments")).get()
        if filter_val != "All Installments":
            try:
                inst_num = int(filter_val.replace("Inst #", ""))
                filtered_rows = [r for r in filtered_rows if r["inst_no"] == inst_num]
            except ValueError:
                pass
                
        # Filter by course
        course_val = getattr(self, 'var_course_filter', ctk.StringVar(value="All Courses")).get()
        if course_val != "All Courses":
            filtered_rows = [r for r in filtered_rows if r["course"] == course_val]
            
        # Filter by medium
        medium_val = getattr(self, 'var_medium_filter', ctk.StringVar(value="All Mediums")).get()
        if medium_val != "All Mediums":
            filtered_rows = [r for r in filtered_rows if r.get("medium") == medium_val]
            
        # Filter by status
        status_val = getattr(self, 'var_status_filter', ctk.StringVar(value="All Status")).get()
        if status_val == "Overdue":
            filtered_rows = [r for r in filtered_rows if r["due_date"] < today]
        elif status_val == "Due Soon":
            filtered_rows = [r for r in filtered_rows if r["due_date"] >= today]
                
        # Filter by search string
        try:
            search_val = getattr(self, 'ent_search').get().strip().lower()
            if search_val:
                filtered_rows = [r for r in filtered_rows if search_val in r["name"].lower() or search_val in str(r.get("member_id", "")).lower()]
        except AttributeError:
            pass

        due_rows = filtered_rows
        RemindersView.badge_count = len(due_rows)

        if not due_rows:
            self.lbl_banner.configure(
                text="✅  No overdue or upcoming installments! All clear.",
                text_color=("#065f46", "#d1fae5"),
            )
            self.banner.configure(fg_color=("#ecfdf5", "#064e3b"), border_color="#059669")
            ctk.CTkLabel(
                self.scroll,
                text="🎉  No pending installments found.",
                font=ctk.CTkFont(family="Segoe UI Variable Display", size=15),
                text_color=("#64748b", "#94a3b8"),
            ).pack(expand=True, pady=60)
            return

        self.lbl_banner.configure(
            text=f"⚠  {len(due_rows)} installment{'s' if len(due_rows) > 1 else ''} "
                 f"are due or overdue.",
            text_color=(ORANGE, "#fed7aa"),
        )
        self.banner.configure(fg_color=("#fff7ed", "#431407"), border_color=ORANGE)

        for row in due_rows:
            self._add_row(row, today)

    def _add_row(self, d: dict, today: date):
        due_date = d["due_date"]
        if isinstance(due_date, str):
            due_date = date.fromisoformat(due_date[:10])

        remaining = float(d["amount_due"]) - float(d["amount_paid"])
        is_overdue = due_date < today
        notified = d["inst_id"] in self._notified

        status_color = "#ef4444" if is_overdue else "#f97316"
        status_text  = "OVERDUE" if is_overdue else "DUE SOON"

        row = ctk.CTkFrame(
            self.scroll,
            fg_color=("#ffffff", NAVY_LIGHT),
            corner_radius=12, border_width=1,
            border_color=(status_color if not notified else "#059669"),
        )
        row.pack(fill="x", pady=6, padx=4)
        row.columnconfigure(1, weight=1)

        # Status badge
        badge_f = ctk.CTkFrame(row, fg_color=status_color if not notified else "#059669",
            corner_radius=8, width=80, height=28)
        badge_f.pack_propagate(False)
        badge_f.grid(row=0, column=0, padx=(12, 8), pady=16)
        ctk.CTkLabel(badge_f, text="✔ Notified" if notified else status_text,
            font=ctk.CTkFont(size=10, weight="bold"), text_color="white").pack(expand=True)

        # Name & info
        info = ctk.CTkFrame(row, fg_color="transparent")
        info.grid(row=0, column=1, sticky="w", padx=8, pady=12)
        ctk.CTkLabel(
            info, text=d["name"],
            font=ctk.CTkFont(size=14, weight="bold"), text_color=("#0f172a", "white")
        ).pack(anchor="w")
        
        detail_f = ctk.CTkFrame(info, fg_color="transparent")
        detail_f.pack(anchor="w")
        
        ctk.CTkLabel(
            detail_f,
            text=f"{d.get('member_id') or f'#{str(d['student_id'])[:8]}'}  ·  {d['course']}  ·  Inst #{d['inst_no']}  ·  Due: {due_date.strftime('%d %b %Y')}  ·  📞 {d.get('phone', 'N/A')}",
            font=ctk.CTkFont(size=11), text_color=("#64748b", "#94a3b8")
        ).pack(side="left")

        def open_wa(student_name=d["name"], sphone=d.get("phone", ""), sino=d["inst_no"], s_amt=remaining, s_due=due_date.strftime('%d %b %Y')):
            import urllib.parse
            import webbrowser
            if not sphone or str(sphone).strip() == '0':
                if self.toast: self.toast.show("No valid phone number.", "warning")
                return
            # Split by comma or slash to get the first number
            first_num = str(sphone).split(',')[0].split('/')[0].strip()
            clean_phone = ''.join(filter(str.isdigit, first_num))
            if len(clean_phone) == 10:
                clean_phone = "91" + clean_phone
            if len(clean_phone) >= 10:
                msg = f"Hello {student_name}, your Installment #{sino} amount of Rs. {s_amt:,.0f} is due on {s_due}."
                url = f"https://wa.me/{clean_phone}?text={urllib.parse.quote(msg)}"
                webbrowser.open(url)
            else:
                if self.toast: self.toast.show("Invalid phone format.", "warning")

        ctk.CTkButton(
            detail_f, text="💬 WA", width=40, height=20, corner_radius=4,
            font=ctk.CTkFont(size=10, weight="bold"), fg_color="#25D366", hover_color="#128C7E",
            command=open_wa
        ).pack(side="left", padx=(10, 0))

        # Remaining amount
        ctk.CTkLabel(
            row, text=f"₹{remaining:,.0f}", width=100,
            font=ctk.CTkFont(size=16, weight="bold"), text_color=status_color, anchor="e",
        ).grid(row=0, column=2, padx=12, pady=16)

        # Remind button
        inst_id   = d["inst_id"]
        sname     = d["name"]
        last_rem  = d.get("last_reminded_at")

        def send_reminder(iid=inst_id, student_name=sname):
            try:
                self.db.set_installment_reminded(iid)
                if self.toast:
                    self.toast.show(f"Reminder noted for {student_name}.", "success")
                self.refresh()
            except Exception as e:
                print(f"Error setting reminder time: {e}")
            
        btn_text = "🔔 Remind"
        btn_color = ORANGE
        btn_hover = ORANGE_HOV
        
        if last_rem:
            import pandas as pd
            if isinstance(last_rem, str):
                try: last_rem = pd.to_datetime(last_rem)
                except: pass
            
            rem_str = last_rem.strftime('%d %b') if hasattr(last_rem, 'strftime') else "Sent"
            btn_text = f"↺ Remind Again\n(Last: {rem_str})"
            btn_color = "#059669" # Green for already reminded
            btn_hover = "#047857"

        btn = ctk.CTkButton(
            row,
            text=btn_text,
            width=100, height=36, corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=btn_color,
            hover_color=btn_hover,
            command=send_reminder,
        )
        btn.grid(row=0, column=3, padx=(8, 16), pady=16)

        # Remark row
        rem_f = ctk.CTkFrame(row, fg_color="transparent")
        rem_f.grid(row=1, column=0, columnspan=4, sticky="ew", padx=12, pady=(0, 12))
        
        ent_rem = ctk.CTkEntry(
            rem_f, placeholder_text="Add remark (e.g. will pay on 10th May)...",
            height=32, corner_radius=6, border_width=1, border_color=("#e2e8f0", "#3f3f46"),
            font=ctk.CTkFont(size=12)
        )
        ent_rem.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ent_rem.insert(0, d.get("remark") or "")

        def save_rem():
            try:
                txt = ent_rem.get().strip()
                self.db.save_installment_remark(d["inst_id"], txt)
                if self.toast:
                    self.toast.show("Remark updated.", "success")
            except Exception as e:
                messagebox.showerror("Error", f"Could not save remark: {e}")

        ctk.CTkButton(
            rem_f, text="Update", width=80, height=32, corner_radius=6,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#3b82f6", hover_color="#2563eb",
            command=save_rem
        ).pack(side="right")
