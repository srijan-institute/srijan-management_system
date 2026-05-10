"""
views/student_directory.py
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


class StudentDirectoryView(ctk.CTkFrame):
    def __init__(self, parent, db_manager):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager
        self.all_students = []
        self.current_page = 1
        self.page_size = 20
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
            title_f, text="Student Directory",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_f, text="All enrolled students — search, view details, or remove records",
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
        self.var_search.trace_add("write", self._on_search_type)

        self.ent_search = ctk.CTkEntry(
            sf, textvariable=self.var_search,
            placeholder_text="\uE721  Search by name or ID…",
            height=42, corner_radius=10,
            border_width=1, border_color=("#e2e8f0", "#3f3f46"),
            font=ctk.CTkFont(size=13),
        )
        self.ent_search.grid(row=0, column=0, sticky="ew", padx=(0, 10))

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
            width=110, height=42, corner_radius=10,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        )
        self.opt_course.grid(row=0, column=3)

        # Medium filter
        ctk.CTkLabel(
            sf, text="Medium:", font=ctk.CTkFont(size=13), text_color="#64748b"
        ).grid(row=0, column=4, padx=(20, 10))

        self.var_medium_filter = ctk.StringVar(value="All")
        self.opt_medium = ctk.CTkOptionMenu(
            sf, variable=self.var_medium_filter,
            values=["All"] + AddStudentView.MEDIUMS,
            width=100, height=42, corner_radius=10,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        )
        self.opt_medium.grid(row=0, column=5)

        # Sort options
        ctk.CTkLabel(
            sf, text="Sort:", font=ctk.CTkFont(size=13), text_color="#64748b"
        ).grid(row=0, column=6, padx=(20, 5))

        self.var_sort = ctk.StringVar(value="Member ID")
        ctk.CTkOptionMenu(
            sf, variable=self.var_sort,
            values=["Member ID", "Name", "Course", "Admission Date", "Total Paid", "Balance", "Total Amount"],
            width=100, height=42, corner_radius=10,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        ).grid(row=0, column=7)
        
        self.var_order = ctk.StringVar(value="Ascending")
        ctk.CTkOptionMenu(
            sf, variable=self.var_order,
            values=["Ascending", "Descending"],
            width=100, height=42, corner_radius=10,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        ).grid(row=0, column=8, padx=(5, 0))

        # Table card
        table_frame = ctk.CTkFrame(
            self, fg_color=("#ffffff", NAVY_LIGHT),
            corner_radius=14, border_width=1,
            border_color=("#e2e8f0", "#334155"),
        )
        # Packing moved to the end to prioritize bottom action frame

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

        cols = ("id", "name", "gender", "category", "course", "course_type", "phone", "admission_date", "insts", "total_fee", "total_paid", "balance", "status")
        self.tree = ttk.Treeview(
            table_frame, columns=cols, show="headings", style="Dir.Treeview"
        )

        headers = {
            "id":             ("Member ID",  120, "center"),
            "name":           ("Student Name",150, "w"),
            "gender":         ("Gender",      60,  "center"),
            "category":       ("Cat",         50,  "center"),
            "course":         ("Course",      100, "w"),
            "course_type":    ("Type",         90, "w"),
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
        scroll_x.grid(row=1, column=0, sticky="ew", padx=(10, 0), pady=(0, 5))
        
        # Pagination Controls
        self.pagination_frame = ctk.CTkFrame(table_frame, fg_color="transparent", height=36)
        self.pagination_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 10))
        
        self.btn_prev = ctk.CTkButton(self.pagination_frame, text="< Previous", width=80, height=28, fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"), hover_color=("#cbd5e1", "#475569"), command=self._prev_page)
        self.btn_prev.pack(side="left", padx=20)
        
        self.lbl_page = ctk.CTkLabel(self.pagination_frame, text="Page 1 of 1", font=ctk.CTkFont(size=12, weight="bold"), text_color="#94a3b8")
        self.lbl_page.pack(side="left", expand=True)
        
        self.btn_next = ctk.CTkButton(self.pagination_frame, text="Next >", width=80, height=28, fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"), hover_color=("#cbd5e1", "#475569"), command=self._next_page)
        self.btn_next.pack(side="right", padx=20)
        
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self._show_details)
        self.tree.bind("<Return>", self._show_details)
        self.tree.tag_configure("cleared", foreground="#10b981")
        self.tree.tag_configure("defaulter", foreground="#f87171")
        self.tree.tag_configure("left_student", foreground="#64748b")
        self.tree.tag_configure("even", background="#1e293b")
        self.tree.tag_configure("odd", background="#0f172a")

        # Action bar
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.pack(side="bottom", fill="x", padx=30, pady=(10, 20))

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
            action_frame, text="🚫 Student Left",
            width=110, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color="#f97316", hover_color="#ea580c",
            command=self._mark_student_left,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            action_frame, text="\uE8A5 View",
            width=100, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self._show_details,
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

        # Pack table frame last so it expands to fill remaining space
        table_frame.pack(side="top", fill="both", expand=True, padx=30, pady=(0, 0))

    def _next_page(self):
        self.current_page += 1
        self._update_ui()
        
    def _prev_page(self):
        self.current_page -= 1
        self._update_ui()

    # ── Data ───────────────────────────────────────────────────────────── #

    def _on_search_type(self, *args):
        if getattr(self, '_is_selecting', False):
            return
            
        if not hasattr(self, 'var_order'):
            return
            
        if hasattr(self, '_search_timer'):
            self.after_cancel(self._search_timer)
            
        self._search_timer = self.after(300, self._do_search)
        
    def _do_search(self):
        self.refresh() # Trigger live table filter
        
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
        self.refresh()

    def refresh(self):
        # Fetch filter inputs in the main thread
        query = self.var_search.get().strip()
        course_filter = self.var_course_filter.get()
        sort_key = self.var_sort.get()
        reverse = (self.var_order.get() == "Descending")
        medium_filter = getattr(self, "var_medium_filter", ctk.StringVar(value="All")).get()
        
        try:
            academic_year_filter = self.winfo_toplevel()._current_academic_year
        except Exception:
            academic_year_filter = ""
            
        def _fetch_data():
            try:
                data = self.db.search_students(query, course_filter, academic_year_filter, medium_filter)
                
                # Pre-fetch installment counts in a single query
                conn_inst = self.db.pool.get_connection()
                cursor = conn_inst.cursor(dictionary=True)
                cursor.execute("""
                    SELECT student_id, 
                           COUNT(*) AS total_inst, 
                           SUM(CASE WHEN amount_paid >= amount_due - 0.01 THEN 1 ELSE 0 END) AS paid_inst,
                           SUM(CASE WHEN amount_due > amount_paid + 0.01 AND due_date < CURRENT_DATE THEN 1 ELSE 0 END) AS overdue_inst
                    FROM installment_schedules 
                    GROUP BY student_id
                """)
                inst_stats = {r["student_id"]: r for r in cursor.fetchall()}
                cursor.close()
                conn_inst.close()
                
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
                    overdue_count = 0
                    if stats:
                        insts_str = f"{int(stats['paid_inst'])}/{int(stats['total_inst'])}"
                        overdue_count = int(stats['overdue_inst'] or 0)
                    else:
                        insts_str = "-"

                    if bal <= 0:
                        status_str = "Cleared"
                    elif overdue_count > 0:
                        status_str = "Defaulter"
                    else:
                        status_str = "Pending"

                    processed_data.append({
                        "id":             row["id"],
                        "name":           row["name"],
                        "gender":         g_map.get(row.get("gender"), "-"),
                        "category":       cat_short,
                        "course":         row["course"],
                        "course_type":    row.get("course_type", "Annual"),
                        "admission_date": str(row.get("admission_date", "N/A")),
                        "total_paid":     total_paid,
                        "balance":        bal,
                        "total_amount":   total_fee,
                        "phone":          row.get("phone", ""),
                        "insts":          insts_str,
                        "subjects":       row.get("subjects", ""),
                        "_status":        status_str,
                        "member_id":      row.get("member_id", ""),
                        "father_name":    row.get("father_name", ""),
                        "dob":            row.get("dob", ""),
                        "medium":         row.get("medium", "Hindi"),
                    })
                    
                # Apply sorting
                def get_sort_val(item):
                    if sort_key == "Member ID": 
                        # Try to extract the numeric part for proper alphanumeric sort, fallback to string
                        import re
                        m = re.search(r'\d+', item.get("member_id", ""))
                        return int(m.group()) if m else item.get("member_id", "")
                    if sort_key == "Name": return item["name"].lower()
                    if sort_key == "Course": return item["course"].lower()
                    if sort_key == "Admission Date": return item["admission_date"]
                    if sort_key == "Total Paid": return item["total_paid"]
                    if sort_key == "Balance": return item["balance"]
                    if sort_key == "Total Amount": return item["total_amount"]
                    return item["id"]
                    
                processed_data.sort(key=get_sort_val, reverse=reverse)
                
                # Update UI safely
                self.after(0, lambda: self._update_ui(processed_data))
                
            except Exception as e:
                print(f"[StudentDirectory] Fetch Error: {e}")

        import threading
        threading.Thread(target=_fetch_data, daemon=True).start()

    def _update_ui(self, processed_data=None):
        if processed_data is not None:
            self._last_processed_data = processed_data
            self.current_page = 1
            
        data = getattr(self, "_last_processed_data", [])
        total_pages = max(1, (len(data) + self.page_size - 1) // self.page_size)
        self.current_page = max(1, min(self.current_page, total_pages))
        
        start_idx = (self.current_page - 1) * self.page_size
        end_idx = start_idx + self.page_size
        page_data = data[start_idx:end_idx]

        try:
            self.tree.delete(*self.tree.get_children())
            
            # Update pagination label
            self.lbl_page.configure(text=f"Page {self.current_page} of {total_pages}")
            self.btn_prev.configure(state="normal" if self.current_page > 1 else "disabled")
            self.btn_next.configure(state="normal" if self.current_page < total_pages else "disabled")

            # Insert sorted data into treeview
            for i, item in enumerate(page_data):
                bal = item["balance"]
                status_val = item.get("_status", "Pending")
                
                
                tag = "cleared" if status_val == "Cleared" else ("defaulter" if status_val == "Defaulter" else "")
                if item.get("status") == "LEFT":
                    tag = "left_student"
                    
                stripe = "even" if i % 2 == 0 else "odd"
                
                if item.get("status") == "LEFT":
                    status_text = "🚫 LEFT"
                elif status_val == "Cleared":
                    status_text = "✅ Cleared"
                elif status_val == "Defaulter":
                    status_text = "⚠ Defaulter"
                else:
                    status_text = "Pending"

                phone_raw = item.get("phone", "")
                student_phone = phone_raw.split(" / P:")[0].strip() if " / P:" in phone_raw else phone_raw

                self.tree.insert("", "end", iid=item["id"], values=(
                    item.get("member_id") or f"#{str(item['id'])[:8]}",
                    item["name"],
                    item["gender"],
                    item["category"],
                    item["course"],
                    item.get("course_type", "Annual"),
                    student_phone,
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

    def _mark_student_left(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a student first.")
            return
            
        student_id = sel[0]
        # Confirmation
        msg = "Are you sure? This will cancel all upcoming installments for this student permanently."
        if messagebox.askyesno("Confirm", msg, parent=self):
            try:
                self.db.mark_student_left(student_id)
                messagebox.showinfo("Success", "Student marked as LEFT and installments purged.")
                self.refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e))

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
            text=f'This will permanently delete "{student["name"]}" (ID #{str(student_id)[:8]})\nand ALL their payment records from Cloud & Local.\n⚠ Requires active internet connection.',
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
                    "✅ Deleted",
                    f'Student "{student["name"]}" has been permanently removed '
                    f'from both Cloud and Local database.',
                )
            except Exception as ex:
                modal.destroy()
                err_msg = str(ex)
                if "Sync Error" in err_msg or "Cloud" in err_msg:
                    messagebox.showwarning(
                        "⚠ Sync Error",
                        f"Could not delete from Cloud. Deletion aborted to prevent desync.\n\n"
                        f"Please check your internet connection and try again.",
                    )
                else:
                    messagebox.showerror("Delete Failed", err_msg)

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

        left_header = ctk.CTkFrame(left, fg_color="transparent")
        left_header.pack(fill="x", padx=20, pady=(18, 10))

        ctk.CTkLabel(
            left_header, text="Personal Information",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=15, weight="bold"),
            text_color=(ORANGE, "#fb923c"),
        ).pack(side="left")

        ctk.CTkButton(
            left_header, text="Edit", width=60, height=28, corner_radius=6,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="transparent", border_width=1, border_color=ORANGE, text_color=(ORANGE, "#fb923c"),
            hover_color=("#fff7ed", "#431407"),
            command=lambda: self._edit_personal_info(student, modal)
        ).pack(side="right")

        ctk.CTkFrame(left, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", padx=20, pady=(0, 8))

        self._detail_row(left, "Guardian Name", student["father_name"])
        self._detail_row(left, "Medium", student.get("medium", "Hindi"))
        phone_raw = student.get("phone", "N/A")
        if " / P:" in phone_raw:
            s_phone, p_phone = phone_raw.split(" / P:")
            self._detail_row(left, "Student Phone", s_phone.strip() or "N/A")
            self._detail_row(left, "Parent Phone", p_phone.strip() or "N/A")
        else:
            self._detail_row(left, "Phone No.", phone_raw)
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
        discount     = float(student.get("discount", 0))
        advance      = float(student.get("advance_payment", 0))
        balance      = total_fee - discount - total_paid
        overdue_insts = [i for i in installments if i["status"] == "OVERDUE"]
        overdue_amt   = sum(i["amount_due"] - i["amount_paid"] for i in overdue_insts)

        self._detail_row(right, "Total Course Fee", f"₹{total_fee:,.0f}")
        self._detail_row(right, "Discount",         f"₹{discount:,.0f}")
        self._detail_row(right, "Advance Payment",  f"₹{advance:,.0f}")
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

    def _edit_personal_info(self, student, master_modal):
        edit_modal = ctk.CTkToplevel(self)
        edit_modal.title(f"Edit Personal Info — {student['name']}")
        edit_modal.geometry("450x650")
        edit_modal.transient(master_modal)
        edit_modal.grab_set()

        scroll = ctk.CTkScrollableFrame(edit_modal, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=20)

        entries = {}

        def _add_field(label, key, default):
            ctk.CTkLabel(scroll, text=label, font=ctk.CTkFont(size=13, weight="bold"), text_color=("#334155", "#cbd5e1")).pack(anchor="w", pady=(10, 2))
            ent = ctk.CTkEntry(scroll, font=ctk.CTkFont(size=14), height=38, corner_radius=8, border_color=("#cbd5e1", "#475569"))
            ent.pack(fill="x")
            ent.insert(0, str(student.get(key) or default))
            entries[key] = ent

        phone_raw = student.get("phone", "")
        s_phone, p_phone = phone_raw, ""
        if " / P:" in phone_raw:
            s_phone, p_phone = phone_raw.split(" / P:")

        _add_field("Student Name", "name", "")
        _add_field("Guardian Name", "father_name", "")
        _add_field("Medium", "medium", student.get("medium", "Hindi"))
        _add_field("Student Phone", "student_phone", s_phone.strip())
        _add_field("Parent Phone", "parent_phone", p_phone.strip())
        _add_field("Date of Birth (YYYY-MM-DD)", "dob", "")
        _add_field("Gender", "gender", "")
        _add_field("Category", "category", "General")
        _add_field("Admission Date (YYYY-MM-DD)", "admission_date", "")
        _add_field("Course Type", "course_type", "Annual")
        _add_field("Address", "address", "")

        def _save():
            try:
                data = {k: v.get().strip() for k, v in entries.items()}
                s_ph = data.pop("student_phone", "")
                p_ph = data.pop("parent_phone", "")
                final_phone = s_ph
                if p_ph:
                    final_phone += f" / P:{p_ph}"
                data["phone"] = final_phone
                
                self.db.update_student_personal_info(student["id"], data)
                messagebox.showinfo("Success", "Personal information updated successfully.")
                edit_modal.destroy()
                master_modal.destroy()
                self.refresh()
            except Exception as e:
                messagebox.showerror("Error", f"Failed to update info: {e}")

        ctk.CTkButton(
            scroll, text="Save Changes", height=42, corner_radius=8,
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=14, weight="bold"),
            command=_save
        ).pack(fill="x", pady=(30, 10))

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
