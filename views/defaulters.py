"""
views/defaulters.py
-------------------
Defaulters list — students with overdue installments from installment_schedules.
Month filter removed. Shows students who have unpaid/overdue installments.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import date
import threading

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"


class DefaultersView(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self.all_defaulters = []
        self._filtered_defaulters = []
        self.current_page = 1
        self.page_size = 20
        self._build_ui()
        self._load_defaulters()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 10))

        title_f = ctk.CTkFrame(header, fg_color="transparent")
        title_f.pack(side="left")
        ctk.CTkLabel(
            title_f, text="Defaulters List",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_f, text="Students with overdue installments",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12),
            text_color="#64748b",
        ).pack(anchor="w")

        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(0, 16)
        )

        # Controls bar
        ctrl = ctk.CTkFrame(
            self, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=14,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        ctrl.pack(fill="x", padx=30, pady=(0, 16))
        
        filter_f = ctk.CTkFrame(ctrl, fg_color="transparent")
        filter_f.pack(fill="x", padx=20, pady=(14, 0))

        self.ent_search = ctk.CTkEntry(
            filter_f, placeholder_text="Search student name...",
            width=200, height=36, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#3f3f46")
        )
        self.ent_search.pack(side="left", padx=(0, 10))
        self.ent_search.bind("<KeyRelease>", self._apply_filters)

        self.var_course_filter = ctk.StringVar(value="All Courses")
        self.opt_course = ctk.CTkOptionMenu(
            filter_f, variable=self.var_course_filter,
            values=["All Courses", "NEET", "JEE", "6th", "7th", "8th", "9th", "10th", "11th", "12th"],
            width=130, height=36, corner_radius=8,
            fg_color=NAVY_LIGHT, button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=self._apply_filters
        )
        self.opt_course.pack(side="left", padx=(0, 10))

        self.var_inst_filter = ctk.StringVar(value="All Installments")
        self.opt_inst = ctk.CTkOptionMenu(
            filter_f, variable=self.var_inst_filter,
            values=["All Installments", "Inst #1", "Inst #2", "Inst #3", "Inst #4", "Inst #5", "Inst #6"],
            width=140, height=36, corner_radius=8,
            fg_color=NAVY_LIGHT, button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=self._apply_filters
        )
        self.opt_inst.pack(side="left", padx=(0, 10))
        
        self.var_medium_filter = ctk.StringVar(value="All Mediums")
        self.opt_medium_filter = ctk.CTkOptionMenu(
            filter_f, variable=self.var_medium_filter,
            values=["All Mediums", "English", "Hindi"],
            width=120, height=36, corner_radius=8,
            fg_color=NAVY_LIGHT, button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=self._apply_filters
        )
        self.opt_medium_filter.pack(side="left")

        inner = ctk.CTkFrame(ctrl, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=14)

        ctk.CTkLabel(
            inner, text="📋  Showing students with OVERDUE installments",
            font=ctk.CTkFont(size=13, weight="bold"), text_color=("#c2410c", "#fb923c"),
        ).pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            inner, text="⟳  Refresh", width=110, height=40, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self._load_defaulters,
        ).pack(side="left", padx=(12, 0))

        self.lbl_count = ctk.CTkLabel(
            inner, text="",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
            text_color="#dc2626",
        )
        self.lbl_count.pack(side="right")

        # Table card
        card = ctk.CTkFrame(
            self, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=14,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        card.pack(fill="both", expand=True, padx=30, pady=(0, 30))

        tf = ctk.CTkFrame(card, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=15, pady=15)
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Def.Treeview",
            background=NAVY_LIGHT, foreground="#f8fafc",
            rowheight=48, fieldbackground=NAVY_LIGHT, borderwidth=0,
            font=("Segoe UI", 12),
        )
        style.configure(
            "Def.Treeview.Heading",
            background=NAVY, foreground="#cbd5e1",
            relief="flat", font=("Segoe UI", 13, "bold"), padding=(6, 12),
        )
        style.map(
            "Def.Treeview",
            background=[("selected", "#dc2626")],
            foreground=[("selected", "white")],
        )

        cols = ("Member ID", "Name", "Phone", "Course", "Inst #", "Due Date", "Amount Due", "Paid", "Remaining")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", style="Def.Treeview")
        for col in cols:
            self.tree.heading(col, text=col, anchor="center")
        self.tree.column("Member ID",   width=120, anchor="center")
        self.tree.column("Name",        width=160, anchor="center")
        self.tree.column("Phone",       width=120, anchor="center")
        self.tree.column("Course",      width=100, anchor="center")
        self.tree.column("Inst #",      width=65,  anchor="center")
        self.tree.column("Due Date",    width=110, anchor="center")
        self.tree.column("Amount Due",  width=110, anchor="center")
        self.tree.column("Paid",        width=110, anchor="center")
        self.tree.column("Remaining",   width=110, anchor="center")

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        # Pagination Controls
        tf.rowconfigure(2, weight=0)
        pag_f = ctk.CTkFrame(tf, fg_color="transparent", height=36)
        pag_f.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(4, 0))

        self.def_btn_prev = ctk.CTkButton(pag_f, text="< Previous", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._prev_page)
        self.def_btn_prev.pack(side="left", padx=15)

        self.def_lbl_page = ctk.CTkLabel(pag_f, text="Page 1 of 1",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#94a3b8")
        self.def_lbl_page.pack(side="left", expand=True)

        self.def_btn_next = ctk.CTkButton(pag_f, text="Next >", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._next_page)
        self.def_btn_next.pack(side="right", padx=15)

        ctk.CTkLabel(
            self, text="ℹ  Students above have OVERDUE installments that are unpaid.",
            font=ctk.CTkFont(size=11), text_color=("#94a3b8", "#64748b"),
        ).pack(pady=(0, 6))

    def _load_defaulters(self, *_):
        def _fetch():
            try:
                today = date.today()
                conn_df = self.db.pool.get_connection()
                cursor = conn_df.cursor(dictionary=True)
                
                try:
                    academic_year_filter = self.winfo_toplevel()._current_academic_year
                except Exception:
                    academic_year_filter = ""
                    
                where_ay = ""
                params_ay = (today,)
                if academic_year_filter:
                    where_ay = " AND (s.academic_year = %s OR s.academic_year IS NULL OR s.academic_year = '')"
                    params_ay = (today, academic_year_filter)
                    
                cursor.execute(f"""
                    SELECT i.id AS inst_id, i.inst_no, i.due_date,
                           i.amount_due, i.amount_paid,
                           s.id AS student_id, s.name, s.course, s.phone, s.member_id, s.medium
                    FROM installment_schedules i
                    JOIN students s ON i.student_id = s.id
                    WHERE i.amount_paid < i.amount_due
                      AND i.due_date < %s
                      AND s.is_advance_booking = FALSE
                      AND i.is_deleted = FALSE
                      AND (s.status IS NULL OR s.status != 'LEFT')
                      {where_ay}
                    ORDER BY i.due_date ASC
                """, params_ay)
                rows = cursor.fetchall()
                cursor.close()
                conn_df.close()
                self.after(0, lambda: self._apply_defaulters(rows))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("DB Error", str(e)))

        import threading
        threading.Thread(target=_fetch, daemon=True).start()

    def _apply_defaulters(self, rows):
        self.all_defaulters = rows
        self._apply_filters()

    def _apply_filters(self, *_):
        filtered = self.all_defaulters.copy()
        
        # Course Filter
        c_val = getattr(self, 'var_course_filter', ctk.StringVar(value="All Courses")).get()
        if c_val != "All Courses":
            filtered = [r for r in filtered if r["course"] == c_val]
            
        # Installment Filter
        i_val = getattr(self, 'var_inst_filter', ctk.StringVar(value="All Installments")).get()
        if i_val != "All Installments":
            try:
                inst_num = int(i_val.replace("Inst #", ""))
                filtered = [r for r in filtered if r["inst_no"] == inst_num]
            except ValueError:
                pass
                
        # Medium Filter
        m_val = getattr(self, 'var_medium_filter', ctk.StringVar(value="All Mediums")).get()
        if m_val != "All Mediums":
            filtered = [r for r in filtered if r.get("medium") == m_val]
                
        # Search Filter
        try:
            s_val = getattr(self, 'ent_search').get().strip().lower()
            if s_val:
                filtered = [r for r in filtered if s_val in r["name"].lower() or s_val in str(r.get("member_id", "")).lower()]
        except AttributeError:
            pass
            
        self._filtered_defaulters = filtered
        self.current_page = 1
        self._render_defaulters()

    def _next_page(self):
        self.current_page += 1
        self._render_defaulters()

    def _prev_page(self):
        self.current_page -= 1
        self._render_defaulters()

    def _render_defaulters(self, results=None):
        if results is not None:
            self._filtered_defaulters = results
            self.current_page = 1

        data = self._filtered_defaulters
        total = len(data)
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        self.current_page = max(1, min(self.current_page, total_pages))

        start = (self.current_page - 1) * self.page_size
        end   = start + self.page_size
        page_data = data[start:end]

        # Update count label and pagination controls
        self.lbl_count.configure(
            text=f"⚠  {total} overdue installment{'s' if total != 1 else ''} found"
            if total else "✔  No overdue installments!",
            text_color="#dc2626" if total else "#059669",
        )
        self.def_lbl_page.configure(text=f"Page {self.current_page} of {total_pages}")
        self.def_btn_prev.configure(state="normal" if self.current_page > 1 else "disabled")
        self.def_btn_next.configure(state="normal" if self.current_page < total_pages else "disabled")

        for row in self.tree.get_children():
            self.tree.delete(row)

        self.tree.tag_configure("even", background="#1e293b")
        self.tree.tag_configure("odd",  background="#0f172a")

        for i, d in enumerate(page_data):
            stripe = "even" if i % 2 == 0 else "odd"
            amt_due  = float(d["amount_due"])
            amt_paid = float(d["amount_paid"])
            remaining = amt_due - amt_paid
            due_date = d["due_date"]
            due_str  = due_date.strftime("%Y-%m-%d") if hasattr(due_date, "strftime") else str(due_date)

            phone_clean = d.get("phone", "N/A").split(" / P")[0].strip()

            self.tree.insert("", "end", values=(
                d.get("member_id") or f"#{str(d['student_id'])[:8]}",
                d["name"],
                phone_clean,
                d["course"],
                f"#{d['inst_no']}",
                due_str,
                f"₹{amt_due:,.0f}",
                f"₹{amt_paid:,.0f}",
                f"₹{remaining:,.0f}",
            ), tags=(stripe,))

    def refresh(self):
        self._load_defaulters()
