"""
views/advance_bookings.py
--------------------------
Student Directory — Srijan Institute theme (Navy + Reddish-Orange).
Features: search, full-details popup, DELETE student with confirmation.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox
from utils.fee_calculator import calculate_installments, summary
from views.add_student import AddStudentView

# ── Institute Palette ──────────────────────────────────────────────────────
ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"


class AdvanceBookingsView(ctk.CTkFrame):
    def __init__(self, parent, db_manager):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager
        self._current_data = []
        self._build_ui()
        self.refresh()  # Load data immediately on init

    # ── Build ──────────────────────────────────────────────────────────── #

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 10))

        title_f = ctk.CTkFrame(header, fg_color="transparent")
        title_f.pack(side="left")
        ctk.CTkLabel(
            title_f, text="Advance Bookings",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_f, text="Manage future advance admissions.",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12),
            text_color="#64748b",
        ).pack(anchor="w")

        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(0, 16)
        )

        # Search bar
        sf = ctk.CTkFrame(self, fg_color="transparent")
        sf.pack(fill="x", padx=30, pady=(0, 12))
        sf.columnconfigure(0, weight=1)

        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", lambda *_: self.refresh())

        ctk.CTkEntry(
            sf, textvariable=self.var_search,
            placeholder_text="\uE721  Search by name or ID…",
            height=42, corner_radius=10,
            border_width=1, border_color=("#e2e8f0", "#3f3f46"),
            font=ctk.CTkFont(size=13),
        ).grid(row=0, column=0, sticky="ew", padx=(0, 10))

        ctk.CTkButton(
            sf, text="\uE721  Search", width=100, height=42, corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self.refresh,
        ).grid(row=0, column=1)

        # Course filter
        ctk.CTkLabel(
            sf, text="Course:", font=ctk.CTkFont(size=13), text_color="#64748b"
        ).grid(row=0, column=2, padx=(20, 10))

        self.var_course_filter = ctk.StringVar(value="All")
        self.opt_course = ctk.CTkOptionMenu(
            sf, variable=self.var_course_filter,
            values=["All"] + AddStudentView.COURSES,
            width=130, height=42, corner_radius=10,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        )
        self.opt_course.grid(row=0, column=3)

        # Sort options
        ctk.CTkLabel(
            sf, text="Sort by:", font=ctk.CTkFont(size=13), text_color="#64748b"
        ).grid(row=0, column=4, padx=(20, 10))

        self.var_sort = ctk.StringVar(value="ID")
        ctk.CTkOptionMenu(
            sf, variable=self.var_sort,
            values=["ID", "Name", "Course", "Admission Date", "Total Paid", "Balance", "Total Amount"],
            width=130, height=42, corner_radius=10,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        ).grid(row=0, column=5)
        
        self.var_order = ctk.StringVar(value="Ascending")
        ctk.CTkOptionMenu(
            sf, variable=self.var_order,
            values=["Ascending", "Descending"],
            width=110, height=42, corner_radius=10,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        ).grid(row=0, column=6, padx=(10, 0))

        # Table card
        table_frame = ctk.CTkFrame(
            self, fg_color=("#ffffff", NAVY_LIGHT),
            corner_radius=14, border_width=1,
            border_color=("#e2e8f0", "#334155"),
        )
        # We will pack this at the end to ensure bottom bar is always visible

        # Treeview styling
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Dir.Treeview",
            background=NAVY_LIGHT, foreground="#f8fafc",
            rowheight=48, fieldbackground=NAVY_LIGHT, borderwidth=0,
            font=("Segoe UI", 12),
        )
        style.configure(
            "Dir.Treeview.Heading",
            background=NAVY, foreground="#cbd5e1",
            relief="flat", font=("Segoe UI", 13, "bold"), padding=(6, 12),
        )
        style.map(
            "Dir.Treeview",
            background=[("selected", ORANGE)],
            foreground=[("selected", "white")],
        )

        cols = ("id", "name", "gender", "category", "course", "target_year", "phone", "admission_date", "insts", "total_fee", "total_paid", "balance", "status")
        self.tree = ttk.Treeview(
            table_frame, columns=cols, show="headings", style="Dir.Treeview"
        )

        headers = {
            "id":             ("Member ID",  120, "center"),
            "name":           ("Student Name",150, "w"),
            "gender":         ("Gender",      60,  "center"),
            "category":       ("Cat",         50,  "center"),
            "course":         ("Course",      100, "w"),
            "target_year":    ("Target Year",  90, "center"),
            "phone":          ("Phone",       100, "w"),
            "admission_date": ("Admission",    90, "center"),
            "insts":          ("Insts",        52,  "center"),
            "total_fee":      ("Total Fee",    85, "e"),
            "total_paid":     ("Paid",         85, "e"),
            "balance":        ("Balance",      85, "e"),
            "status":         ("Status",       85, "center"),
        }
        for col, (text, width, anchor) in headers.items():
            self.tree.heading(col, text=text, anchor=anchor)
            self.tree.column(col, width=width, anchor=anchor)

        scroll_y = ctk.CTkScrollbar(table_frame, orientation="vertical", command=self.tree.yview)
        scroll_x = ctk.CTkScrollbar(table_frame, orientation="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)
        
        # Grid layout for table and scrollbars to ensure perfect alignment
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=(10, 0))
        scroll_y.grid(row=0, column=1, sticky="ns", padx=(0, 10), pady=(10, 0))
        scroll_x.grid(row=1, column=0, sticky="ew", padx=(10, 0), pady=(0, 10))
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self._show_details)
        self.tree.bind("<Return>", self._show_details)
        self.tree.tag_configure("cleared", foreground="#10b981")
        self.tree.tag_configure("defaulter", foreground="#f87171")
        self.tree.tag_configure("even", background="#1e293b")
        self.tree.tag_configure("odd", background="#0f172a")

        # Action bar (packed at bottom first to ensure it's always visible)
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.pack(side="bottom", fill="x", padx=30, pady=(10, 20))
        
        # Now pack the table frame so it takes remaining space
        table_frame.pack(side="top", fill="both", expand=True, padx=30, pady=(0, 0))

        ctk.CTkLabel(
            action_frame,
            text="💡 Double-click to view details",
            font=ctk.CTkFont(size=12), text_color="#64748b",
        ).pack(side="left")
        
        # Action Buttons (right-aligned, packed in reverse order)
        ctk.CTkButton(
            action_frame, text="\uE7BA Delete",
            width=100, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color="#dc2626", hover_color="#b91c1c",
            command=self._confirm_delete,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            action_frame, text="\uE8A5 View",
            width=100, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color="#3b82f6", hover_color="#2563eb",
            command=self._show_details,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            action_frame, text="\uE8A5 Admit Now",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self._admit_student,
        ).pack(side="right", padx=(8, 0))
        
        ctk.CTkButton(
            action_frame, text="\uE72A Export",
            width=100, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color="#3b82f6", hover_color="#2563eb",
            command=self._export_csv,
        ).pack(side="right", padx=(8, 0))
        
        ctk.CTkButton(
            action_frame, text="\uE7B3 Import",
            width=100, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color="#10b981", hover_color="#059669",
            command=self._import_csv,
        ).pack(side="right", padx=(8, 0))

    # ── Data ───────────────────────────────────────────────────────────── #

    def refresh(self):
        # Fetch filter inputs in the main thread
        query = self.var_search.get().strip()
        course_filter = self.var_course_filter.get()
        sort_key = self.var_sort.get()
        reverse = (self.var_order.get() == "Descending")
        
        try:
            academic_year_filter = self.winfo_toplevel()._current_academic_year
        except Exception:
            academic_year_filter = ""
            
        def _fetch_data():
            try:
                data = self.db.get_advance_bookings(query, course_filter)
                
                # Pre-fetch installment counts in a single query
                conn_ab = self.db.pool.get_connection()
                cursor = conn_ab.cursor(dictionary=True)
                cursor.execute("""
                    SELECT student_id, 
                           COUNT(*) AS total_inst, 
                           SUM(CASE WHEN amount_paid >= amount_due - 0.01 THEN 1 ELSE 0 END) AS paid_inst
                    FROM installment_schedules 
                    GROUP BY student_id
                """)
                inst_stats = {r["student_id"]: r for r in cursor.fetchall()}
                cursor.close()
                conn_ab.close()
                
                # Process data
                processed_data = []
                g_map = {"Male": "M", "Female": "F", "Other": "T"}
                
                for row in data:
                    bal        = float(row["balance"])
                    total_paid = float(row['total_paid'])
                    total_fee  = float(row.get('total_course_fee', 0))
                    cat        = row.get("category", "GEN")
                    cat_short  = cat[:3].upper() if cat else "GEN"
                    
                    stats = inst_stats.get(row["id"])
                    if stats:
                        insts_str = f"{int(stats['paid_inst'])}/{int(stats['total_inst'])}"
                    else:
                        insts_str = "-"

                    processed_data.append({
                        "id":             row["id"],
                        "name":           row["name"],
                        "gender":         g_map.get(row.get("gender"), "-"),
                        "category":       cat_short,
                        "course":         row["course"],
                        "target_year":    row.get("academic_year", "-"),
                        "admission_date": str(row.get("admission_date", "N/A")),
                        "total_paid":     total_paid,
                        "balance":        bal,
                        "total_amount":   total_fee,
                        "phone":          row.get("phone", ""),
                        "insts":          insts_str,
                        "subjects":       row.get("subjects", ""),
                        "_status":        "Cleared" if bal <= 0 else ("Defaulter" if bal == total_fee else "Pending"),
                        "member_id":      row.get("member_id", ""),
                        "father_name":    row.get("father_name", ""),
                        "dob":            row.get("dob", ""),
                        "medium":         row.get("medium", "Hindi"),
                    })
                    
                # Apply sorting
                def get_sort_val(item):
                    if sort_key == "ID": return item["id"]
                    if sort_key == "Name": return item["name"].lower()
                    if sort_key == "Course": return item["course"].lower()
                    if sort_key == "Admission Date": return item["admission_date"]
                    if sort_key == "Total Paid": return item["total_paid"]
                    if sort_key == "Balance": return item["balance"]
                    if sort_key == "Total Amount": return item["total_amount"]
                    return item["id"]
                    
                processed_data.sort(key=get_sort_val, reverse=reverse)
                
                # Update UI synchronously
                self._update_ui(processed_data)
                
            except Exception as e:
                print(f"[StudentDirectory] Fetch Error: {e}")

        _fetch_data()

    def _update_ui(self, processed_data):
        try:
            self.tree.delete(*self.tree.get_children())
            
            # We don't sort here, it's already sorted

            # Insert sorted data into treeview
            for i, item in enumerate(processed_data):
                bal = item["balance"]
                tag = "cleared" if bal <= 0 else ("defaulter" if bal == item["total_amount"] else "")
                stripe = "even" if i % 2 == 0 else "odd"
                status_text = "✅ Cleared" if bal <= 0 else ("⚠ Defaulter" if bal == item["total_amount"] else "Pending")

                self.tree.insert("", "end", iid=item["id"], values=(
                    item.get("member_id") or f"#{str(item['id'])[:8]}",
                    item["name"],
                    item["gender"],
                    item["category"],
                    item["course"],
                    item.get("target_year", "-"),
                    item.get("phone", ""),
                    item["admission_date"],
                    item.get("insts", "-"),
                    f"₹{item['total_amount']:,.0f}",
                    f"₹{item['total_paid']:,.0f}",
                    f"₹{bal:,.0f}",
                    status_text,
                ), tags=(tag, stripe) if tag else (stripe,))

            self._current_data = processed_data
        except Exception as e:
            print(f"[Directory] Load error: {e}")

    # ── Actions ────────────────────────────────────────────────────────── #

    def _export_csv(self):
        from utils.exporter import export_students_csv
        if not getattr(self, "_current_data", None):
            messagebox.showwarning("Empty", "No data to export.")
            return
        
        full_data = []
        try:
            for s in self._current_data:
                full_s = self.db.get_student_by_id(s["id"])
                if full_s:
                    full_data.append(full_s)
        except Exception as e:
            messagebox.showerror("Error", f"Could not fetch full data for export: {e}")
            return
            
        export_students_csv(full_data, self)

    def _import_csv(self):
        from utils.importer import import_students_csv
        if import_students_csv(self.db, self):
            self.refresh()

    # ── Delete ─────────────────────────────────────────────────────────── #

    def _confirm_delete(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a student to delete.")
            return

        student_id = selected[0]
        try:
            student = self.db.get_student_by_id(student_id)
        except Exception as e:
            messagebox.showerror("Error", str(e))
            return

        if not student:
            return

        # Confirmation modal
        modal = ctk.CTkToplevel(self)
        modal.title("Confirm Deletion")
        modal.geometry("480x280")
        modal.resizable(False, False)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()
        modal.configure(fg_color=NAVY)

        # Warning icon + title
        ctk.CTkLabel(
            modal, text="⚠",
            font=ctk.CTkFont(size=42), text_color="#ef4444",
        ).pack(pady=(24, 4))

        ctk.CTkLabel(
            modal, text="Delete Student Record",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=18, weight="bold"),
            text_color="white",
        ).pack()

        ctk.CTkLabel(
            modal,
            text=f'This will permanently delete "{student["name"]}" (ID #{str(student_id)[:8]})\nand ALL their payment records. This cannot be undone.',
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12),
            text_color="#94a3b8", justify="center",
        ).pack(pady=(10, 24))

        btn_row = ctk.CTkFrame(modal, fg_color="transparent")
        btn_row.pack()

        def do_delete():
            try:
                self.db.delete_student(student_id)
                modal.destroy()
                self.refresh()
                messagebox.showinfo(
                    "Deleted",
                    f'Student "{student["name"]}" has been removed successfully.',
                )
            except Exception as ex:
                modal.destroy()
                messagebox.showerror("Delete Failed", str(ex))

        ctk.CTkButton(
            btn_row, text="Yes, Delete Permanently",
            width=200, height=42, corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
            fg_color="#dc2626", hover_color="#b91c1c",
            command=do_delete,
        ).pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            btn_row, text="Cancel",
            width=110, height=42, corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13),
            fg_color="transparent", border_width=1, border_color="#334155",
            text_color="#94a3b8", hover_color="#1e293b",
            command=modal.destroy,
        ).pack(side="left")

    # ── Details Popup ──────────────────────────────────────────────────── #

    def _show_details(self, event=None):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select a student.")
            return
        student_id = selected[0]
        try:
            student  = self.db.get_student_by_id(student_id)
            payments = self.db.get_payments_for_student(student_id)
            if not student:
                return
            self._open_master_popup(student, payments)
        except Exception as e:
            messagebox.showerror("Error", f"Could not load details: {e}")

    def _open_master_popup(self, student, payments):
        modal = ctk.CTkToplevel(self)
        modal.title(f"Student Details — {student['name']}")
        modal.geometry("780x680")
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        scroll = ctk.CTkScrollableFrame(modal, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        # Header banner
        banner = ctk.CTkFrame(scroll, fg_color=(ORANGE, ORANGE_HOV), corner_radius=14)
        banner.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            banner, text="\uE77B",
            font=ctk.CTkFont(family="Segoe Fluent Icons", size=44),
            text_color="white",
        ).pack(side="left", padx=(20, 10), pady=20)

        info = ctk.CTkFrame(banner, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True, pady=20)
        ctk.CTkLabel(
            info, text=student["name"],
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=22, weight="bold"),
            text_color="white", anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            info, text=f"Member ID: {student.get('member_id', 'N/A')}  ·  {student['course']}",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13),
            text_color="#fde8d8", anchor="w",
        ).pack(fill="x")

        # Two-column layout
        cols = ctk.CTkFrame(scroll, fg_color="transparent")
        cols.pack(fill="both", expand=True)
        cols.columnconfigure(0, weight=1)
        cols.columnconfigure(1, weight=1)

        # Personal info card
        left = ctk.CTkFrame(
            cols, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=14,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        ctk.CTkLabel(
            left, text="Personal Information",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=15, weight="bold"),
            text_color=(ORANGE, "#fb923c"),
        ).pack(anchor="w", padx=20, pady=(18, 10))
        ctk.CTkFrame(left, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", padx=20, pady=(0, 8))

        self._detail_row(left, "Guardian Name", student["father_name"])
        self._detail_row(left, "Medium", student.get("medium", "Hindi"))
        self._detail_row(left, "Phone No.", student.get("phone", "N/A"))
        self._detail_row(left, "Date of Birth",  str(student["dob"]))
        self._detail_row(left, "Gender", student.get("gender", "Not Specified"))
        self._detail_row(left, "Category", student.get("category", "General"))
        self._detail_row(left, "Admission Date", str(student.get("admission_date", "N/A")))
        self._detail_row(left, "Course Type", student.get("course_type", "Annual"))
        self._detail_row(left, "Address", student["address"])

        # Financial card
        right = ctk.CTkFrame(
            cols, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=14,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        ctk.CTkLabel(
            right, text="Financial Status",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=15, weight="bold"),
            text_color=(ORANGE, "#fb923c"),
        ).pack(anchor="w", padx=20, pady=(18, 10))
        ctk.CTkFrame(right, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", padx=20, pady=(0, 8))

        installments = calculate_installments(student, payments)
        stats        = summary(installments)
        total_fee    = float(student["total_course_fee"])
        total_paid   = float(student["total_paid"])
        balance      = total_fee - total_paid
        overdue_insts = [i for i in installments if i["status"] == "OVERDUE"]
        overdue_amt   = sum(i["amount_due"] - i["amount_paid"] for i in overdue_insts)

        self._detail_row(right, "Total Course Fee", f"₹{total_fee:,.0f}")
        self._detail_row(right, "Total Paid",       f"₹{total_paid:,.0f}", color="#10b981")
        self._detail_row(right, "Balance",          f"₹{balance:,.0f}")
        ctk.CTkFrame(right, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", padx=20, pady=8)
        self._detail_row(right, "Months Paid", f"{stats['paid_n']} / {stats['n_inst']}")

        if overdue_amt > 0:
            self._detail_row(right, "Overdue Amount", f"₹{overdue_amt:,.0f}", color="#ef4444")
            self._detail_row(right, "Status", "⚠  Defaulter", color="#ef4444")
        elif balance <= 0:
            self._detail_row(right, "Status", "✅  Fully Cleared", color="#10b981")
        else:
            self._detail_row(right, "Status", "✔  On Track", color="#3b82f6")

        # Recent payments
        if payments:
            rec = ctk.CTkFrame(
                scroll, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=14,
                border_width=1, border_color=("#e2e8f0", "#334155"),
            )
            rec.pack(fill="x", pady=(16, 0))
            ctk.CTkLabel(
                rec, text="Recent Payments",
                font=ctk.CTkFont(family="Segoe UI Variable Display", size=15, weight="bold"),
                text_color=(ORANGE, "#fb923c"),
            ).pack(anchor="w", padx=20, pady=(18, 8))
            ctk.CTkFrame(rec, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", padx=20, pady=(0, 8))
            for p in payments[:6]:
                p_row = ctk.CTkFrame(
                    rec, fg_color=("#f8fafc", NAVY), corner_radius=8,
                )
                p_row.pack(fill="x", padx=20, pady=4)
                ctk.CTkLabel(
                    p_row, text=f"  {p['payment_date']}",
                    font=ctk.CTkFont(size=12), text_color=("#475569", "#94a3b8"),
                ).pack(side="left", padx=4, pady=8)
                ctk.CTkLabel(
                    p_row, text=f"({p.get('month_name') or p.get('payment_info') or '—'})",
                    font=ctk.CTkFont(size=12), text_color=("#64748b", "#64748b"),
                ).pack(side="left", padx=4)
                ctk.CTkLabel(
                    p_row, text=f"₹{float(p['amount_paid']):,.0f}  ",
                    font=ctk.CTkFont(size=13, weight="bold"), text_color="#10b981",
                ).pack(side="right", padx=4)
            ctk.CTkFrame(rec, height=12, fg_color="transparent").pack()

    def _detail_row(self, parent, label, value, color=None):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(
            row, text=label,
            font=ctk.CTkFont(size=12), text_color=("#64748b", "#94a3b8"),
        ).pack(side="left")
        ctk.CTkLabel(
            row, text=value,
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=color if color else (("#0f172a"), "white"),
        ).pack(side="right")

    def _admit_student(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Selection", "Please select a booking to admit.")
            return

        iid = sel[0]
        student = self.db.get_student_by_id(iid)
        if not student:
            return

        modal = ctk.CTkToplevel(self)
        modal.title("Confirm Admission")
        modal.geometry("560x700")
        modal.grab_set()
        modal.focus_force()

        ctk.CTkLabel(
            modal, text=f"Admit: {student['name']} ({student['course']})",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=(20, 5))

        total_paid = float(student['total_paid'])
        ctk.CTkLabel(
            modal, text=f"Booking Amount Paid: ₹{total_paid:,.0f}",
            font=ctk.CTkFont(size=14), text_color="#10b981"
        ).pack(pady=(0, 20))

        frame = ctk.CTkFrame(modal, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=30)

        # Form fields
        ctk.CTkLabel(frame, text="Total Course Fee (₹)").pack(anchor="w")
        ent_fee = ctk.CTkEntry(frame, height=38)
        ent_fee.pack(fill="x", pady=(0, 10))

        # Discount row
        disc_row = ctk.CTkFrame(frame, fg_color="transparent")
        disc_row.pack(fill="x", pady=(0, 15))
        disc_row.columnconfigure(1, weight=1)
        ctk.CTkLabel(disc_row, text="Discount", width=80).grid(row=0, column=0, sticky="w")
        ent_disc = ctk.CTkEntry(disc_row, height=34, placeholder_text="0")
        ent_disc.grid(row=0, column=1, sticky="ew", padx=(8, 8))
        var_disc_type = ctk.StringVar(value="Percentage (%)")
        ctk.CTkOptionMenu(disc_row, variable=var_disc_type,
            values=["Percentage (%)", "Flat Amount (₹)"],
            width=140, height=34, corner_radius=8,
            fg_color=("#f1f5f9", NAVY), button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda *_: _rebuild_rows()
        ).grid(row=0, column=2, sticky="e")

        ctk.CTkLabel(frame, text="Number of Installments").pack(anchor="w")
        var_insts = ctk.StringVar(value="2")
        ctk.CTkOptionMenu(
            frame, variable=var_insts, values=["1", "2", "3", "4", "5", "6", "7", "8"], height=38
        ).pack(fill="x", pady=(0, 15))

        ctk.CTkLabel(frame, text="Admission Date").pack(anchor="w")
        from tkcalendar import DateEntry
        from datetime import date
        de_adm = DateEntry(frame, width=12, background=ORANGE, foreground="white", borderwidth=0, date_pattern="yyyy-mm-dd")
        de_adm.pack(fill="x", pady=(0, 15))

        # ── Summary label ──
        lbl_balance = ctk.CTkLabel(frame, text="",
            font=ctk.CTkFont(size=13, weight="bold"), text_color="#10b981")
        lbl_balance.pack(anchor="w", pady=(0, 6))

        # ── Editable installment rows ──
        ctk.CTkLabel(frame, text="# Due Date (YYYY-MM-DD)       Amount (₹)          Status / Action",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=("#475569", "#94a3b8"), anchor="w"
        ).pack(fill="x")
        ctk.CTkFrame(frame, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", pady=(2, 6))

        inst_scroll = ctk.CTkScrollableFrame(frame, fg_color=("#f1f5f9", NAVY_LIGHT), height=160)
        inst_scroll.pack(fill="both", expand=True)

        # storage for entry refs
        _date_entries   = []   # list of ctk.CTkEntry (YYYY-MM-DD)
        _amt_entries    = []   # list of ctk.CTkEntry
        _pay_mode_vars  = []   # list of ctk.StringVar

        def _recalc_last(balance, n):
            """Auto-update last amount = balance − sum of others."""
            if len(_amt_entries) < n: return
            try:
                paid = sum(float(_amt_entries[i].get().strip() or 0) for i in range(n-1))
                remaining = round(balance - paid, 2)
                _amt_entries[n-1].delete(0, "end")
                _amt_entries[n-1].insert(0, f"{max(0, remaining):.2f}")
            except Exception:
                pass

        def _rebuild_rows(*_):
            # Clear old rows & lists
            for w in inst_scroll.winfo_children():
                w.destroy()
            _date_entries.clear()
            _amt_entries.clear()
            _pay_mode_vars.clear()

            try:
                fee_str = ent_fee.get().strip()
                if not fee_str:
                    lbl_balance.configure(text="")
                    return
                fee = float(fee_str)

                # Calculate discount
                try:
                    dv = float(ent_disc.get().strip() or 0)
                except Exception:
                    dv = 0.0
                is_pct = "Percentage" in var_disc_type.get()
                disc_amt = round(fee * dv / 100, 2) if is_pct else dv
                disc_amt = min(disc_amt, fee)  # can't exceed fee
                effective_fee = round(fee - disc_amt, 2)

                balance = round(effective_fee - total_paid, 2)

                if balance < 0:
                    lbl_balance.configure(
                        text="⚠ Booking amount exceeds effective fee!",
                        text_color="#ef4444")
                    return

                n       = int(var_insts.get())
                adm_str = str(de_adm.get_date())
                dur     = int(student.get("course_duration_months", 12))

                disc_info = f"  ·  Discount: ₹{disc_amt:,.2f}" if disc_amt > 0 else ""
                lbl_balance.configure(
                    text=f"Payable: ₹{effective_fee:,.2f}{disc_info}  →  Balance: ₹{balance:,.2f}  ·  {n} Installment{'s' if n>1 else ''}",
                    text_color="#10b981")

                from utils.fee_calculator import compute_due_dates
                due_dates = compute_due_dates(n, adm_str, dur)
                amt_each  = round(balance / n, 2)

                for i in range(n):
                    is_last = (i == n - 1)
                    row_f = ctk.CTkFrame(inst_scroll,
                        fg_color=("#f8fafc", "#1e3a5f") if not is_last else ("#f0fdf4", "#064e3b"),
                        corner_radius=8,
                        border_width=1,
                        border_color=("#86efac", "#166534") if is_last else ("#e2e8f0", "#334155"))
                    row_f.pack(fill="x", pady=3)
                    row_f.columnconfigure(1, weight=1)
                    row_f.columnconfigure(2, weight=1)

                    # Badge #N
                    badge_f = ctk.CTkFrame(row_f,
                        fg_color="#059669" if is_last else ORANGE,
                        corner_radius=6, width=44, height=30)
                    badge_f.pack_propagate(False)
                    badge_f.grid(row=0, column=0, padx=(10, 6), pady=8)
                    ctk.CTkLabel(badge_f, text=f"#{i+1}",
                        font=ctk.CTkFont(size=11, weight="bold"), text_color="white"
                    ).pack(expand=True)

                    # Date entry — calendar picker
                    from tkcalendar import DateEntry as _DE
                    import datetime as _dt
                    date_str = due_dates[i] if isinstance(due_dates[i], str) else str(due_dates[i])
                    try:
                        init_date = _dt.date.fromisoformat(date_str)
                    except Exception:
                        init_date = _dt.date.today()
                    de = _DE(row_f, width=10,
                        background=ORANGE, foreground="white", borderwidth=0,
                        date_pattern="yyyy-mm-dd", year=init_date.year,
                        month=init_date.month, day=init_date.day)
                    de.set_date(init_date)
                    de.grid(row=0, column=1, sticky="ew", padx=(0, 6), pady=8)
                    _date_entries.append(de)

                    # Amount entry
                    ae = ctk.CTkEntry(row_f, height=32, corner_radius=8,
                        border_width=1, border_color=("#e2e8f0", "#334155"),
                        state="normal")
                    ae.insert(0, f"{amt_each:.2f}")
                    ae.grid(row=0, column=2, sticky="ew", padx=(0, 6), pady=8)
                    _amt_entries.append(ae)

                    # Auto-recalc last when non-last changes
                    if not is_last:
                        ae.bind("<KeyRelease>", lambda *_, b=balance, nn=n: _recalc_last(b, nn))

                    # Pay mode dropdown
                    PAY_MODES = ["Pending", "Pay Now", "In 1 Week"]
                    mv = ctk.StringVar(value="Pay Now" if i == 0 else "Pending")
                    _pay_mode_vars.append(mv)
                    ctk.CTkOptionMenu(row_f, values=PAY_MODES, variable=mv,
                        width=110, height=32, corner_radius=8,
                        fg_color=("#f1f5f9", NAVY),
                        button_color="#059669" if is_last else ORANGE,
                        button_hover_color="#047857" if is_last else ORANGE_HOV,
                    ).grid(row=0, column=3, padx=(0, 10), pady=8)

            except Exception as e:
                import traceback; traceback.print_exc()
                ctk.CTkLabel(inst_scroll, text=f"Error: {e}", text_color="#ef4444").pack()

        ent_fee.bind("<KeyRelease>", _rebuild_rows)
        ent_disc.bind("<KeyRelease>", _rebuild_rows)
        var_insts.trace_add("write", _rebuild_rows)
        de_adm.bind("<<DateEntrySelected>>", _rebuild_rows)
        modal.after(100, _rebuild_rows)

        def _confirm():
            try:
                fee      = float(ent_fee.get().strip())
                n        = int(var_insts.get())
                adm_date = str(de_adm.get_date())

                try:
                    dv = float(ent_disc.get().strip() or 0)
                except Exception:
                    dv = 0.0
                is_pct        = "Percentage" in var_disc_type.get()
                disc_amt      = round(fee * dv / 100, 2) if is_pct else dv
                disc_amt      = min(disc_amt, fee)
                effective_fee = round(fee - disc_amt, 2)

                if effective_fee < total_paid:
                    messagebox.showerror("Error",
                        "Effective fee (after discount) cannot be less than booking amount.",
                        parent=modal)
                    return

                if len(_date_entries) != n or len(_amt_entries) != n:
                    messagebox.showerror("Error",
                        "Please enter fee & select installments first.", parent=modal)
                    return

                due_dates = [str(de.get_date()) for de in _date_entries]
                amts = []
                for ae in _amt_entries:
                    try:
                        amts.append(float(ae.get().strip()))
                    except Exception:
                        messagebox.showerror("Error", "Invalid amount.", parent=modal)
                        return

                balance = round(effective_fee - total_paid, 2)
                if abs(sum(amts) - balance) > 1:
                    messagebox.showerror("Error",
                        f"Amounts don't match balance (₹{balance:,.2f}).", parent=modal)
                    return

                self.db.admit_advance_student(iid, fee, n, adm_date, due_dates, amts,
                                              discount=disc_amt)
                messagebox.showinfo("Success",
                    f"{student['name']} has been fully admitted!", parent=modal)
                modal.destroy()
                self.refresh()
            except Exception as e:
                messagebox.showerror("Error", f"Failed: {str(e)}", parent=modal)

        ctk.CTkButton(
            frame, text="Confirm Admission", height=42, fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=_confirm
        ).pack(fill="x", pady=(14, 20))
