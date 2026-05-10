"""
views/fee_records.py
--------------------
Premium Fee Records — Srijan Institute theme (Navy + Reddish-Orange).
"""

import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import date

from utils import receipt_generator, exporter
from utils.fee_calculator import calculate_installments, get_overall_status, STATUS_STYLE

MONTHS = [
    "January","February","March","April","May","June",
    "July","August","September","October","November","December",
]

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"


class FeeRecordsView(ctk.CTkFrame):
    def __init__(self, parent, db, toast=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db    = db
        self.toast = toast
        self._selected_student = None
        self._last_payment_id  = None
        self._current_students = []
        self.current_page = 1
        self.page_size = 20
        self._all_results = []
        self._build_ui()
        self._load_students()

    # ── Build ──────────────────────────────────────────────────────────── #

    def _build_ui(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 10))

        title_f = ctk.CTkFrame(header, fg_color="transparent")
        title_f.pack(side="left")
        ctk.CTkLabel(
            title_f, text="Fee Records",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_f, text="Manage student payments and installment schedules",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12),
            text_color="#64748b",
        ).pack(anchor="w")

        ctk.CTkButton(
            header, text="\uF1C3  Export CSV", height=38, corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color=("#1e293b", "#1e293b"), hover_color=("#334155", "#334155"),
            border_width=1, border_color=("#334155", "#475569"),
            text_color="white",
            command=self._export_csv,
        ).pack(side="right", pady=10)

        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(0, 20)
        )

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=30)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)

        self._build_left(body)

    def _build_left(self, parent):
        left = ctk.CTkFrame(
            parent, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=14,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        left.grid(row=0, column=0, sticky="nsew", pady=5)
        left.rowconfigure(2, weight=1)
        left.columnconfigure(0, weight=1)

        # Search
        sf = ctk.CTkFrame(left, fg_color="transparent")
        sf.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 5))
        sf.columnconfigure(0, weight=1)
        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", self._on_search_type)
        self.ent_search = ctk.CTkEntry(
            sf, textvariable=self.var_search,
            placeholder_text="Search by Name or ID…",
            height=40, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#3f3f46"),
        )
        self.ent_search.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        
        self.suggest_frame = ctk.CTkScrollableFrame(
            self, fg_color=("#f1f5f9", "#0f172a"),
            border_width=1, border_color=("#e2e8f0", "#334155"),
            height=120, width=240, corner_radius=8
        )
        
        # Hide dropdown on focus out
        def _on_focus_out(e):
            self.after(150, lambda: self.suggest_frame.place_forget() if str(self.focus_get()) not in [str(w) for w in self.suggest_frame.winfo_children()] else None)
        self.ent_search.bind("<FocusOut>", _on_focus_out)
        
        ctk.CTkButton(
            sf, text="Search", width=90, height=40, corner_radius=8,
            font=ctk.CTkFont(weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self._load_students,
        ).grid(row=0, column=1)

        # Course filter
        ff = ctk.CTkFrame(left, fg_color="transparent")
        ff.grid(row=1, column=0, sticky="ew", padx=15, pady=(0, 10))
        ctk.CTkLabel(
            ff, text="Filter:", font=ctk.CTkFont(size=12),
            text_color=("#64748b", "#94a3b8"),
        ).pack(side="left", padx=(0, 8))
        from views.add_student import AddStudentView
        self.var_course_filter = ctk.StringVar(value="All")
        self.opt_course = ctk.CTkOptionMenu(
            ff, values=["All"] + AddStudentView.COURSES, 
            variable=self.var_course_filter,
            width=130, height=36, corner_radius=8,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self._load_students(),
        )
        self.opt_course.pack(side="left", padx=(0, 10))

        self.var_status_filter = ctk.StringVar(value="All Status")
        self.opt_status = ctk.CTkOptionMenu(
            ff, values=["All Status", "PAID", "UPCOMING", "DUE SOON", "OVERDUE"], 
            variable=self.var_status_filter,
            width=130, height=36, corner_radius=8,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self._load_students(),
        )
        self.opt_status.pack(side="left")

        # Treeview
        tf = ctk.CTkFrame(left, fg_color="transparent")
        tf.grid(row=2, column=0, sticky="nsew", padx=15, pady=(0, 15))
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Fee.Treeview",
            background=NAVY_LIGHT, foreground="#f8fafc",
            rowheight=48, fieldbackground=NAVY_LIGHT, borderwidth=0,
            font=("Segoe UI", 12),
        )
        style.configure(
            "Fee.Treeview.Heading",
            background=NAVY, foreground="#cbd5e1",
            relief="flat", font=("Segoe UI", 13, "bold"), padding=(6, 12),
        )
        style.map(
            "Fee.Treeview",
            background=[("selected", ORANGE)],
            foreground=[("selected", "white")],
        )

        cols = ("ID", "Name", "Course", "Status", "Total Fee ₹", "Discount ₹", "Advance ₹", "Paid ₹", "Balance ₹")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", style="Fee.Treeview")
        self.tree.heading("ID",          text="Member ID",   anchor="center")
        self.tree.column ("ID",          width=120,          anchor="center")
        self.tree.heading("Name",        text="Student Name", anchor="w")
        self.tree.column ("Name",        width=175,           anchor="w")
        self.tree.heading("Course",      text="Course",       anchor="w")
        self.tree.column ("Course",      width=110,           anchor="w")
        self.tree.heading("Status",      text="Status",       anchor="center")
        self.tree.column ("Status",      width=110,           anchor="center")
        self.tree.heading("Total Fee ₹", text="Total Fee",    anchor="e")
        self.tree.column ("Total Fee ₹", width=110,           anchor="e")
        self.tree.heading("Discount ₹",  text="Discount",     anchor="e")
        self.tree.column ("Discount ₹",  width=95,            anchor="e")
        self.tree.heading("Advance ₹",   text="Advance",      anchor="e")
        self.tree.column ("Advance ₹",   width=95,            anchor="e")
        self.tree.heading("Paid ₹",      text="Total Paid",   anchor="e")
        self.tree.column ("Paid ₹",      width=110,           anchor="e")
        self.tree.heading("Balance ₹",   text="Balance",      anchor="e")
        self.tree.column ("Balance ₹",   width=110,           anchor="e")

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

        self.fee_btn_prev = ctk.CTkButton(pag_f, text="< Previous", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._prev_page)
        self.fee_btn_prev.pack(side="left", padx=10)

        self.fee_lbl_page = ctk.CTkLabel(pag_f, text="Page 1 of 1",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#94a3b8")
        self.fee_lbl_page.pack(side="left", expand=True)

        self.fee_btn_next = ctk.CTkButton(pag_f, text="Next >", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._next_page)
        self.fee_btn_next.pack(side="right", padx=10)
        # No select handler needed — no right panel

    # right panel removed — fee table is now full-width

    def _build_right(self, parent):
        right = ctk.CTkScrollableFrame(
            parent, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=14,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0), pady=5)

        # Student name
        self.lbl_sname = ctk.CTkLabel(
            right, text="← Select a student",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=17, weight="bold"),
            text_color=(ORANGE, "#fb923c"),
        )
        self.lbl_sname.pack(anchor="w", padx=15, pady=(15, 4))

        self.lbl_sdetail = ctk.CTkLabel(
            right, text="", font=ctk.CTkFont(size=12),
            text_color=("#64748b", "#94a3b8"), anchor="w", justify="left",
        )
        self.lbl_sdetail.pack(anchor="w", padx=15, pady=(0, 4))

        # Balance card
        bf = ctk.CTkFrame(right, fg_color=("#f8fafc", NAVY), corner_radius=10)
        bf.pack(fill="x", padx=15, pady=(8, 14))
        ctk.CTkLabel(
            bf, text="Current Balance:",
            font=ctk.CTkFont(size=12), text_color=("#64748b", "#94a3b8"),
        ).pack(side="left", padx=14, pady=12)
        self.lbl_balance = ctk.CTkLabel(
            bf, text="—",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=20, weight="bold"),
            text_color="#dc2626",
        )
        self.lbl_balance.pack(side="right", padx=14, pady=12)

        # Installments section
        self._section_header(right, "\uE787  Installments")
        self.installments_frame = ctk.CTkFrame(right, fg_color="transparent")
        self.installments_frame.pack(fill="x", padx=15, pady=(0, 14))
        ctk.CTkLabel(
            self.installments_frame, text="Select a student to view installments.",
            text_color="#64748b",
        ).pack()

        # Manage Installments Label
        ctk.CTkLabel(
            right, text="\uE787  Installments & Payments",
            font=ctk.CTkFont(size=14, weight="bold"), text_color="white", anchor="w"
        ).pack(fill="x", padx=15, pady=(15, 5))

        # History section
        self._section_header(right, "\uE81C  Payment History")
        self.history_frame = ctk.CTkFrame(right, fg_color="transparent")
        self.history_frame.pack(fill="x", padx=15, pady=(0, 15))
        ctk.CTkLabel(
            self.history_frame, text="No payment history to display.",
            font=ctk.CTkFont(size=12), text_color=("#94a3b8", "#64748b"),
        ).pack()

    def _section_header(self, parent, text):
        ctk.CTkLabel(
            parent, text=text,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=14, weight="bold"),
            text_color=(ORANGE, "#fb923c"), anchor="w",
        ).pack(fill="x", padx=15, pady=(12, 4))
        ctk.CTkFrame(parent, height=1, fg_color=("#e2e8f0", "#27272a")).pack(
            fill="x", padx=15, pady=(0, 8)
        )

    # ── Data ───────────────────────────────────────────────────────────── #

    def _on_search_type(self, *args):
        if getattr(self, '_is_selecting', False):
            return
            
        if not hasattr(self, 'var_course_filter'):
            return
            
        if hasattr(self, '_search_timer'):
            self.after_cancel(self._search_timer)
            
        self._search_timer = self.after(300, self._do_search)
        
    def _do_search(self):
        self._load_students() # Trigger live table filter
        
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
            btn_text = f"{s['name']} (ID: {s.get('member_id') or s['id']}) - {s['course']}"
            btn = ctk.CTkButton(
                self.suggest_frame, text=btn_text, anchor="w", font=ctk.CTkFont(size=13),
                fg_color="transparent", text_color=("#0f172a", "#f8fafc"),
                hover_color=("#e2e8f0", "#1e293b"), height=32, corner_radius=6,
                command=lambda name=s['name']: self._select_suggestion(name)
            )
            btn.pack(fill="x", padx=2, pady=1)

    def _select_suggestion(self, name):
        self._is_selecting = True
        self.var_search.set(name)
        self._is_selecting = False
        
        self.suggest_frame.place_forget()
        self._load_students()

    def _load_students(self, *_):
        for row in self.tree.get_children():
            self.tree.delete(row)
            
        search_q = self.var_search.get()
        filter_val = self.var_course_filter.get()
        status_filter = getattr(self, 'var_status_filter', ctk.StringVar(value="All Status")).get()

        try:
            academic_year_filter = self.winfo_toplevel()._current_academic_year
        except Exception:
            academic_year_filter = ""

        def _fetch_data():
            try:
                students = self.db.search_students(search_q, filter_val, academic_year_filter=academic_year_filter)
                courses  = ["All"] + self.db.get_all_courses()
                
                results = []
                for s in students:
                    bal      = float(s["balance"])
                    insts    = self.db.get_installments(s["id"])
                    status_str = get_overall_status(insts)
                    s["_status"] = status_str
                    
                    # Apply Status filter locally
                    if status_filter != "All Status" and status_str != status_filter:
                        continue
                        
                    results.append(s)

                self.after(0, lambda: self._apply_students_data(results, courses))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("DB Error", str(e)))

        import threading
        threading.Thread(target=_fetch_data, daemon=True).start()

    def _apply_students_data(self, results, courses):
        self._all_results = results
        self.current_page = 1
        self._render_students(courses=courses)

    def _next_page(self):
        self.current_page += 1
        self._render_students()

    def _prev_page(self):
        self.current_page -= 1
        self._render_students()

    def _render_students(self, students=None, courses=None):
        if students is not None:
            # Legacy call path — overwrite stored results
            self._all_results = students
            self.current_page = 1
        if courses is not None:
            self.opt_course.configure(values=courses)

        data = self._all_results
        total = len(data)
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        self.current_page = max(1, min(self.current_page, total_pages))

        start = (self.current_page - 1) * self.page_size
        end   = start + self.page_size
        page_data = data[start:end]

        # Update pagination bar
        self.fee_lbl_page.configure(text=f"Page {self.current_page} of {total_pages}  ({total} students)")
        self.fee_btn_prev.configure(state="normal" if self.current_page > 1 else "disabled")
        self.fee_btn_next.configure(state="normal" if self.current_page < total_pages else "disabled")

        for row in self.tree.get_children():
            self.tree.delete(row)
        self._current_students = []
        for i, s in enumerate(page_data):
            bal        = float(s["balance"])
            discount   = float(s.get("discount") or 0)
            advance    = float(s.get("advance_payment") or 0)
            status_str = s["_status"]
            sty = STATUS_STYLE.get(status_str, STATUS_STYLE["UPCOMING"])
            self._current_students.append(s)

            stripe = "even" if i % 2 == 0 else "odd"
            self.tree.insert(
                "", "end", iid=s["id"],
                values=(
                    s.get("member_id") or f"#{str(s['id'])[:8]}", s["name"], s["course"],
                    f" {sty['icon']} {sty['label']} ",
                    f"₹{float(s['total_course_fee']):,.2f}",
                    f"₹{discount:,.2f}" if discount > 0 else "—",
                    f"₹{advance:,.2f}" if advance > 0 else "—",
                    f"₹{float(s['total_paid']):,.2f}",
                    f"₹{bal:,.2f}",
                ),
                tags=(status_str, stripe),
            )

        for status, sty in STATUS_STYLE.items():
            self.tree.tag_configure(status, foreground=sty["color"])
        
        self.tree.tag_configure("even", background="#1e293b")
        self.tree.tag_configure("odd", background="#0f172a")

    def refresh(self):
        self._load_students()

    def _on_select(self, _=None):
        sel = self.tree.selection()
        if not sel:
            return
        sid = sel[0]
        try:
            s = self.db.get_student_by_id(sid)
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            return
        if not s:
            return
        self._selected_student = s
        bal = float(s["balance"])
        self.lbl_sname.configure(text=s["name"])
        self.lbl_sdetail.configure(
            text=f"ID: {s.get('member_id') or f'#{str(s['id'])[:8]}'}   ·   {s['course']}   ·   {s.get('fee_frequency','Monthly')} ({s.get('course_duration_months',12)} months)\n"
                 f"Total Fee: ₹{float(s['total_course_fee']):,.2f}   ·   Paid: ₹{float(s['total_paid']):,.2f}"
        )
        self.lbl_balance.configure(
            text=f"₹{bal:,.2f}" if bal > 0 else "CLEARED ✓",
            text_color="#dc2626" if bal > 0 else "#059669",
        )
        self.lbl_pay_status.configure(text="")
        payments = self.db.get_payments_for_student(sid)
        self._render_installments(s, payments)
        self._load_history(payments)

    def _render_installments(self, student, payments):
        for w in self.installments_frame.winfo_children():
            w.destroy()
        insts = self.db.get_installments(student["id"])
        if not insts:
            ctk.CTkLabel(
                self.installments_frame, text="No installments found.",
                text_color="#64748b",
            ).pack()
            return
            
        from datetime import date
        for inst in insts:
            sty = STATUS_STYLE.get(inst["status"], STATUS_STYLE["UPCOMING"])
            row = ctk.CTkFrame(
                self.installments_frame, fg_color=sty["bg"], corner_radius=6,
            )
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(
                row, text=f"{inst['inst_no']}", width=28,
                font=ctk.CTkFont(weight="bold"), text_color="white",
            ).pack(side="left", padx=6)
            
            dd = inst["due_date"]
            if isinstance(dd, str):
                dd = date.fromisoformat(dd[:10])
                
            ctk.CTkLabel(
                row, text=f"Due: {dd.strftime('%b %d, %Y')}", width=108,
                font=ctk.CTkFont(size=11), text_color="#cbd5e1", anchor="w",
            ).pack(side="left", padx=6)
            ctk.CTkLabel(
                row, text=f"₹{inst['amount_due']:,.0f}", width=76,
                font=ctk.CTkFont(size=11, weight="bold"), text_color="white", anchor="e",
            ).pack(side="left", padx=4)
            
            # Action buttons
            actions_f = ctk.CTkFrame(row, fg_color="transparent")
            actions_f.pack(side="right", padx=4)
            
            if inst["status"] != "PAID":
                ctk.CTkButton(
                    actions_f, text="✏", width=28, height=20, corner_radius=4,
                    fg_color="#3b82f6", hover_color="#2563eb",
                    font=ctk.CTkFont(size=11, weight="bold"),
                    command=lambda i=inst: self._open_edit_dialog(i)
                ).pack(side="left", padx=(0, 4))
                
                ctk.CTkButton(
                    actions_f, text="💳 Pay", width=50, height=20, corner_radius=4,
                    fg_color=ORANGE, hover_color=ORANGE_HOV,
                    font=ctk.CTkFont(size=10, weight="bold"),
                    command=lambda i=inst: self._open_payment_dialog(i)
                ).pack(side="left")
                
            badge = ctk.CTkFrame(row, fg_color=sty["color"], corner_radius=4, height=20, width=78)
            badge.pack_propagate(False)
            badge.pack(side="right", padx=8, pady=5)
            ctk.CTkLabel(
                badge, text=sty["label"],
                font=ctk.CTkFont(size=10, weight="bold"), text_color="white",
            ).pack(expand=True, fill="both")

    def _load_history(self, payments):
        for w in self.history_frame.winfo_children():
            w.destroy()
        if not payments:
            ctk.CTkLabel(
                self.history_frame, text="No payments recorded yet.",
                font=ctk.CTkFont(size=12), text_color=("#94a3b8", "#64748b"),
            ).pack()
            return
        for p in payments:
            row = ctk.CTkFrame(self.history_frame, fg_color=("#f8fafc", NAVY), corner_radius=8)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(
                row, text=p.get("month_name") or p.get("payment_info") or "—",
                font=ctk.CTkFont(size=12, weight="bold"),
                width=90, anchor="w",
            ).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(
                row, text=str(p["payment_date"]), font=ctk.CTkFont(size=11),
                text_color=("#64748b", "#94a3b8"), anchor="w",
            ).pack(side="left", padx=4)
            ctk.CTkLabel(
                row, text=f"₹{float(p['amount_paid']):,.2f}",
                font=ctk.CTkFont(size=13, weight="bold"), text_color="#059669", anchor="e",
            ).pack(side="right", padx=10)
            pid = p["p_id"]
            ctk.CTkButton(
                row, text="🧾", width=32, height=28, corner_radius=6,
                fg_color=NAVY_LIGHT, hover_color=ORANGE,
                font=ctk.CTkFont(size=13),
                command=lambda p_id=pid: self._generate_receipt_for(p_id),
            ).pack(side="right", padx=4)

    # ── Actions ─────────────────────────────────────────────────────────── #

    def _open_payment_dialog(self, inst):
        from views.installment_status import PaymentDialog
        from datetime import date
        
        inst_row = dict(inst)
        inst_row["name"] = self._selected_student["name"]
        inst_row["course"] = self._selected_student["course"]
        
        dd = inst["due_date"]
        if isinstance(dd, str):
            dd = date.fromisoformat(dd[:10])
        inst_row["_due_str"] = dd.strftime("%b %d, %Y")
        inst_row["inst_id"] = inst["id"]
        
        def _after_payment():
            sid = self._selected_student["id"] if self._selected_student else None
            self._load_students()
            if sid:
                try:
                    self.tree.selection_set(str(sid))
                    self._on_select()
                except Exception:
                    pass
        
        # Launch popup directly over fee_records view
        PaymentDialog(self.winfo_toplevel(), self.db, inst_row, on_done=_after_payment)

    def _open_edit_dialog(self, inst):
        def _after_edit():
            sid = self._selected_student["id"] if self._selected_student else None
            self._load_students()
            if sid:
                try:
                    self.tree.selection_set(str(sid))
                    self._on_select()
                except Exception:
                    pass
                    
        EditInstallmentDialog(self.winfo_toplevel(), self.db, inst, on_done=_after_edit)

    def _generate_receipt_for(self, p_id: int):
        try:
            payment = self.db.get_payment_by_id(p_id)
            if not payment:
                messagebox.showerror("Error", "Payment record not found.")
                return
            student = self.db.get_student_by_id(payment["student_id"])
            if not student:
                messagebox.showerror("Error", "Student record not found.")
                return
            fpath = receipt_generator.generate(student, payment)
            receipt_generator.open_receipt(fpath)
            if self.toast:
                self.toast.show(f"Receipt saved: {fpath.split('/')[-1]}", "info")
            self.lbl_pay_status.configure(
                text=f"🧾 Receipt: {fpath.split('/')[-1]}", text_color=ORANGE
            )
        except Exception as e:
            messagebox.showerror("Receipt Error", str(e))

    def _export_csv(self):
        if not self._current_students:
            messagebox.showinfo("Export", "No students to export.")
            return
        exporter.export_students_csv(self._current_students, parent=self)

class EditInstallmentDialog(ctk.CTkToplevel):
    def __init__(self, parent, db, inst, on_done):
        super().__init__(parent)
        self.db = db
        self.inst = inst
        self.on_done = on_done
        
        self.title(f"Edit Installment #{inst['inst_no']}")
        self.geometry("340x260")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color="#0f172a")
        
        ctk.CTkLabel(self, text=f"Edit Installment #{inst['inst_no']}", font=ctk.CTkFont(size=16, weight="bold"), text_color="white").pack(pady=(20, 10))
        
        # Date
        f1 = ctk.CTkFrame(self, fg_color="transparent")
        f1.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(f1, text="Due Date:", text_color="#94a3b8").pack(side="left")
        try:
            from tkcalendar import DateEntry
            from datetime import date
            self.ent_date = DateEntry(f1, date_pattern="yyyy-mm-dd", background="#c2410c", foreground="white")
            dd = inst["due_date"]
            if isinstance(dd, str):
                dd = date.fromisoformat(dd[:10])
            self.ent_date.set_date(dd)
        except ImportError:
            self.ent_date = ctk.CTkEntry(f1, width=120)
            self.ent_date.insert(0, str(inst["due_date"])[:10])
        self.ent_date.pack(side="right")
        
        # Amount
        f2 = ctk.CTkFrame(self, fg_color="transparent")
        f2.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(f2, text="Amount Due (₹):", text_color="#94a3b8").pack(side="left")
        self.ent_amt = ctk.CTkEntry(f2, width=120)
        self.ent_amt.insert(0, str(int(inst["amount_due"])))
        self.ent_amt.pack(side="right")
        
        self.lbl_err = ctk.CTkLabel(self, text="", text_color="#ef4444", font=ctk.CTkFont(size=11))
        self.lbl_err.pack(pady=5)
        
        ctk.CTkButton(self, text="Save Changes", fg_color="#c2410c", hover_color="#9a3412", command=self._save).pack(pady=10)
        
    def _save(self):
        try:
            amt = float(self.ent_amt.get())
            dt = self.ent_date.get()
            self.db.update_installment(self.inst["id"], str(dt), amt)
            self.on_done()
            self.destroy()
        except Exception as e:
            self.lbl_err.configure(text=str(e))
