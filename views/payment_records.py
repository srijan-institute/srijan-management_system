"""
views/payment_records.py
------------------------
Global Payment Records view showing all fee transactions across the institute.
Features clean UUID shortening, formatted dates, and full name lookups.
"""

import customtkinter as ctk
from tkinter import ttk
from datetime import datetime

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"

class PaymentRecordsView(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self._all_payments = []
        self.current_page = 1
        self.page_size = 20
        self._filtered_payments = []
        self._build_ui()
        self.after(200, self.refresh)

    def _build_ui(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=30, pady=(22, 6))

        ctk.CTkLabel(hdr, text="Payment Records",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(hdr,
            text="Global registry of all fee transactions and installments received",
            font=ctk.CTkFont(size=12), text_color="#64748b",
        ).pack(anchor="w")

        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(6, 10))

        # Controls
        ctrl = ctk.CTkFrame(self, fg_color="transparent")
        ctrl.pack(fill="x", padx=30, pady=(0, 8))

        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", lambda *_: self._filter_data())
        ctk.CTkEntry(ctrl, textvariable=self.var_search,
            placeholder_text="🔍 Search student name or reference...",
            height=38, corner_radius=8, width=280,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        ).pack(side="left")
        
        # Add filter variables
        from views.add_student import AddStudentView
        self.var_course = ctk.StringVar(value="All Courses")
        self.var_inst = ctk.StringVar(value="All Installments")
        self.var_mode = ctk.StringVar(value="All Modes")

        # Filters Frame
        filter_f = ctk.CTkFrame(ctrl, fg_color="transparent")
        filter_f.pack(side="left", padx=(15, 0))
        
        ctk.CTkOptionMenu(filter_f, values=["All Courses"] + AddStudentView.COURSES,
            variable=self.var_course, width=120, height=38, corner_radius=8,
            fg_color=("#f8fafc", NAVY), button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self._filter_data()
        ).pack(side="left", padx=(0, 8))

        ctk.CTkOptionMenu(filter_f, values=["All Installments", "Inst #1", "Inst #2", "Inst #3", "Inst #4", "Inst #5", "Inst #6", "Inst #7", "Inst #8", "Inst #9", "Inst #10", "Inst #11", "Inst #12"],
            variable=self.var_inst, width=130, height=38, corner_radius=8,
            fg_color=("#f8fafc", NAVY), button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self._filter_data()
        ).pack(side="left", padx=(0, 8))

        ctk.CTkOptionMenu(filter_f, values=["All Modes", "Online", "Cash", "Cheque"],
            variable=self.var_mode, width=110, height=38, corner_radius=8,
            fg_color=("#f8fafc", NAVY), button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self._filter_data()
        ).pack(side="left")
        
        ctk.CTkButton(
            ctrl, text="↻ Refresh", width=90, height=38, corner_radius=8,
            font=ctk.CTkFont(weight="bold"), fg_color=NAVY_LIGHT, hover_color="#334155",
            border_width=1, border_color="#475569", text_color="white",
            command=self.refresh,
        ).pack(side="right")

        # Table Frame (Glassmorphic look)
        tf = ctk.CTkFrame(self, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=12,
                          border_width=1, border_color=("#e2e8f0", "#334155"))
        tf.pack(fill="both", expand=True, padx=30, pady=(0, 30))
        tf.columnconfigure(0, weight=1)
        tf.rowconfigure(0, weight=1)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("PR.Treeview",
            background=NAVY_LIGHT, foreground="#f8fafc",
            rowheight=42, fieldbackground=NAVY_LIGHT, borderwidth=0,
            font=("Segoe UI", 11))
        style.configure("PR.Treeview.Heading",
            background=NAVY, foreground="#cbd5e1",
            relief="flat", font=("Segoe UI", 12, "bold"), padding=(6, 8))
        style.map("PR.Treeview",
            background=[("selected", ORANGE)],
            foreground=[("selected", "white")])

        cols = ("ref", "date", "student", "course", "inst", "amount", "mode")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings",
                                  style="PR.Treeview", selectmode="browse")

        headers = [
            ("ref",     "Reference",   110, "center"),
            ("date",    "Date",        110, "center"),
            ("student", "Student Name",180, "w"),
            ("course",  "Course",      120, "w"),
            ("inst",    "Installment", 120, "center"),
            ("amount",  "Amount (₹)",  100, "e"),
            ("mode",    "Mode",        100, "center"),
        ]
        
        for col, text, width, anchor in headers:
            self.tree.heading(col, text=text, anchor=anchor)
            self.tree.column(col, width=width, anchor=anchor, minwidth=60, stretch=True)

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew", padx=2, pady=2)
        vsb.grid(row=0, column=1, sticky="ns", padx=(0, 2), pady=2)
        tf.rowconfigure(1, weight=0)

        # Pagination Controls
        pag_f = ctk.CTkFrame(tf, fg_color="transparent", height=40)
        pag_f.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        self.pr_btn_prev = ctk.CTkButton(pag_f, text="< Previous", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._prev_page)
        self.pr_btn_prev.pack(side="left", padx=20)

        self.pr_lbl_page = ctk.CTkLabel(pag_f, text="Page 1 of 1",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#94a3b8")
        self.pr_lbl_page.pack(side="left", expand=True)

        self.pr_btn_next = ctk.CTkButton(pag_f, text="Next >", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._next_page)
        self.pr_btn_next.pack(side="right", padx=20)

        # Tags for row coloring
        self.tree.tag_configure("even", background="#1e293b")
        self.tree.tag_configure("odd",  background="#0f172a")

    def refresh(self):
        def _fetch():
            try:
                payments = self.db.get_all_payments_detailed()
                self.after(0, lambda: self._apply_payments(payments))
            except Exception as e:
                print(f"Error fetching payments: {e}")
                self.after(0, lambda: self._apply_payments([]))

        import threading
        threading.Thread(target=_fetch, daemon=True).start()

    def _apply_payments(self, payments):
        self._all_payments = payments
        self._filter_data()

    def _filter_data(self):
        query = self.var_search.get().lower().strip()
        course_filter = getattr(self, "var_course", ctk.StringVar(value="All Courses")).get()
        inst_filter = getattr(self, "var_inst", ctk.StringVar(value="All Installments")).get()
        mode_filter = getattr(self, "var_mode", ctk.StringVar(value="All Modes")).get()

        filtered = []
        for p in self._all_payments:
            s_name = str(p.get("student_name") or "").lower()
            ref    = str(p.get("p_id") or "").lower()
            course = str(p.get("student_course") or "")
            inst_info = str(p.get("payment_info") or "")
            mode = str(p.get("payment_mode") or "Online")

            if query and query not in s_name and query not in ref:
                continue
            if course_filter != "All Courses" and course != course_filter:
                continue
            if inst_filter != "All Installments":
                search_term = inst_filter.replace("Inst", "Installment")
                if search_term not in inst_info:
                    continue
            if mode_filter != "All Modes" and mode != mode_filter:
                continue

            filtered.append(p)

        self._filtered_payments = filtered
        self.current_page = 1
        self._render_table()

    def _next_page(self):
        self.current_page += 1
        self._render_table()

    def _prev_page(self):
        self.current_page -= 1
        self._render_table()

    def _render_table(self, data=None):
        # Support legacy calls passing data directly (e.g. from older code)
        if data is not None:
            self._filtered_payments = data
            self.current_page = 1

        total = len(self._filtered_payments)
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        self.current_page = max(1, min(self.current_page, total_pages))

        start = (self.current_page - 1) * self.page_size
        end   = start + self.page_size
        page_data = self._filtered_payments[start:end]

        # Update pagination controls
        self.pr_lbl_page.configure(text=f"Page {self.current_page} of {total_pages}  ({total} records)")
        self.pr_btn_prev.configure(state="normal" if self.current_page > 1 else "disabled")
        self.pr_btn_next.configure(state="normal" if self.current_page < total_pages else "disabled")

        for item in self.tree.get_children():
            self.tree.delete(item)

        for i, p in enumerate(page_data):
            # 1. ID Shortening
            raw_id = str(p.get("p_id", ""))
            short_ref = f"#PAY-{raw_id[:6].upper()}" if raw_id else "—"
            
            # 2. Date Formatting (DD-MM-YYYY)
            raw_date = p.get("payment_date")
            fmt_date = "—"
            if raw_date:
                try:
                    if isinstance(raw_date, str):
                        dt = datetime.fromisoformat(raw_date[:10])
                    else:
                        dt = raw_date
                    fmt_date = dt.strftime("%d-%m-%Y")
                except Exception:
                    fmt_date = str(raw_date)
            
            # 3. Replace IDs with Names
            student_name = p.get("student_name") or "Unknown Student"
            course = p.get("student_course") or "—"
            
            # 4. Installment Mapping (Fall back to payment info)
            inst_disp = p.get("payment_info") or "Advance / Direct"
            
            # 5. Currency Formatting
            amount = float(p.get("amount_paid") or 0)
            fmt_amount = f"₹{amount:,.2f}"
            
            mode = p.get("payment_mode") or "Online"

            tag = "even" if i % 2 == 0 else "odd"
            self.tree.insert("", "end", values=(
                short_ref, fmt_date, student_name, course, inst_disp, fmt_amount, mode
            ), tags=(tag,))
