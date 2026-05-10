"""
views/installment_manager.py
-----------------------------
Installment Manager — view & edit every student's installment schedule.
Clean all-pack() layout that works standalone AND embedded inside tabs.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox
from datetime import date

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"

DISCOUNT_DEFAULTS = {1: 3.0, 2: 2.0}


class InstallmentManagerView(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self._selected_student = None
        self._inst_rows = []
        self._all_students_data = []
        self._all_counts_data   = {}
        self._data_cache        = {}  # Cache: {student_id: {'student': s, 'insts': insts}}
        self.current_page = 1
        self.page_size = 20
        self._rendered_sid      = None   # Tracks which student is currently rendered — skip re-render if same
        self._select_debounce_id = None  # Debounce timer for tree selection
        self._build_ui()

    # ── Build ─────────────────────────────────────────────────────── #

    def _build_ui(self):
        # ── Page Header ──
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(22, 8))
        ctk.CTkLabel(header, text="Installment Management",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=26, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(header, text="View & manage student installment schedules",
            font=ctk.CTkFont(size=12), text_color="#64748b").pack(anchor="w")

        ctk.CTkFrame(self, height=1, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(4, 0))

        # Two-column body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=10, pady=6)

        # Left 30%
        left = ctk.CTkFrame(body, fg_color=(("#ffffff", NAVY_LIGHT)),
            corner_radius=12, border_width=1, border_color=("#e2e8f0", "#334155"),
            width=260)
        left.pack(side="left", fill="y", padx=(0, 8), pady=4)
        left.pack_propagate(False)
        self._build_left(left)

        # Right 70%
        right_wrap = ctk.CTkFrame(body, fg_color="transparent")
        right_wrap.pack(side="left", fill="both", expand=True, pady=4)
        self.right = ctk.CTkScrollableFrame(right_wrap,
            fg_color=("#ffffff", NAVY_LIGHT),
            corner_radius=12, border_width=1, border_color=("#e2e8f0", "#334155"))
        self.right.pack(fill="both", expand=True)
        self._build_right()

    def _build_left(self, parent):
        # Search
        sf = ctk.CTkFrame(parent, fg_color="transparent")
        sf.pack(fill="x", padx=10, pady=(10, 6))
        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", lambda *_: self._load_students())
        ctk.CTkEntry(sf, textvariable=self.var_search,
            placeholder_text="Search student…", height=36, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#3f3f46"),
        ).pack(fill="x")

        # Treeview
        tf = ctk.CTkFrame(parent, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("IM.Treeview",
            background=NAVY_LIGHT, foreground="#e2e8f0",
            rowheight=36, fieldbackground=NAVY_LIGHT,
            borderwidth=0, font=("Segoe UI", 10))
        style.configure("IM.Treeview.Heading",
            background=NAVY, foreground="#94a3b8",
            relief="flat", font=("Segoe UI", 10, "bold"), padding=(4, 6))
        style.map("IM.Treeview",
            background=[("selected", ORANGE)], foreground=[("selected", "white")])

        cols = ("id", "name", "insts")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", style="IM.Treeview")
        self.tree.heading("id",    text="ID",   anchor="center")
        self.tree.heading("name",  text="Name", anchor="w")
        self.tree.heading("insts", text="#",    anchor="center")
        self.tree.column("id",    width=48,  anchor="center", stretch=False)
        self.tree.column("name",  width=140, anchor="w",      stretch=True)
        self.tree.column("insts", width=38,  anchor="center", stretch=False)

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # Pagination Controls below treeview
        pag_f = ctk.CTkFrame(parent, fg_color="transparent")
        pag_f.pack(fill="x", padx=10, pady=(0, 8))

        self.im_btn_prev = ctk.CTkButton(pag_f, text="<", width=30, height=24,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), font=ctk.CTkFont(size=11, weight="bold"),
            command=self._prev_page)
        self.im_btn_prev.pack(side="left")

        self.im_lbl_page = ctk.CTkLabel(pag_f, text="1/1",
            font=ctk.CTkFont(size=10, weight="bold"), text_color="#64748b")
        self.im_lbl_page.pack(side="left", expand=True)

        self.im_btn_next = ctk.CTkButton(pag_f, text=">", width=30, height=24,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), font=ctk.CTkFont(size=11, weight="bold"),
            command=self._next_page)
        self.im_btn_next.pack(side="right")

    def _build_right(self):
        # Student name / placeholder
        self.lbl_title = ctk.CTkLabel(self.right,
            text="← Select a student",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=(ORANGE, "#fb923c"), anchor="w")
        self.lbl_title.pack(fill="x", padx=14, pady=(12, 2))

        self.lbl_sub = ctk.CTkLabel(self.right, text="",
            font=ctk.CTkFont(size=11), text_color="#64748b", anchor="w")
        self.lbl_sub.pack(fill="x", padx=14, pady=(0, 8))

        # Discount row
        disc_f = ctk.CTkFrame(self.right,
            fg_color=("#f0fdf4", "#052e16"), corner_radius=8,
            border_width=1, border_color=("#86efac", "#166534"))
        disc_f.pack(fill="x", padx=14, pady=(0, 8))
        di = ctk.CTkFrame(disc_f, fg_color="transparent")
        di.pack(fill="x", padx=12, pady=8)

        self.var_disc_type = ctk.StringVar(value="Percentage (%)")
        self.opt_disc_type = ctk.CTkOptionMenu(
            di, values=["Percentage (%)", "Flat Amount (₹)"],
            variable=self.var_disc_type, width=140, height=32, corner_radius=6,
            fg_color=("#e6f4ea", "#064e3b"), button_color=("#86efac", "#059669"),
            button_hover_color=("#4ade80", "#10b981"), text_color=("#065f46", "#34d399"),
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._on_disc_type_change
        )
        self.opt_disc_type.pack(side="left", padx=(0, 8))

        self.ent_discount = ctk.CTkEntry(di, width=80, height=32, corner_radius=6,
            border_width=1, border_color=("#86efac", "#166534"))
        self.ent_discount.insert(0, "0")
        self.ent_discount.pack(side="left", padx=8)
        self.ent_discount.bind("<KeyRelease>", lambda _: self._update_totals())
        self.lbl_disc_info = ctk.CTkLabel(di, text="",
            font=ctk.CTkFont(size=11), text_color=("#059669", "#34d399"))
        self.lbl_disc_info.pack(side="left")

        # Section label
        ctk.CTkLabel(self.right, text="📅  Installment Schedule",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=(ORANGE, "#fb923c"), anchor="w").pack(fill="x", padx=14, pady=(0, 2))
        ctk.CTkFrame(self.right, height=1,
            fg_color=("#e2e8f0", "#27272a")).pack(fill="x", padx=14, pady=(0, 6))

        # Column header row (using same pack widths as data rows)
        hdr = ctk.CTkFrame(self.right, fg_color=("#f1f5f9", NAVY), corner_radius=6)
        hdr.pack(fill="x", padx=14, pady=(0, 3))
        for txt, w in [("#", 42), ("Due Date (YYYY-MM-DD)", 148), ("Amount (₹)", 100),
                        ("Status / Action", 0)]:
            ctk.CTkLabel(hdr, text=txt, width=w,
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=("#64748b", "#94a3b8"), anchor="w",
            ).pack(side="left", padx=6, pady=5)

        # Installment rows container
        self.rows_frame = ctk.CTkFrame(self.right, fg_color="transparent")
        self.rows_frame.pack(fill="x", padx=14)

        # ── + Add Installment Button ──
        self.btn_add_inst = ctk.CTkButton(self.right,
            text="＋  Add Installment", height=38, corner_radius=8,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#3b82f6", hover_color="#2563eb",
            command=self._add_installment_row,
        )
        self.btn_add_inst.pack(fill="x", padx=14, pady=(6, 0))

        # ── Live Math Footer ──
        footer = ctk.CTkFrame(self.right,
            fg_color=("#f0fdf4", "#052e16"), corner_radius=10,
            border_width=1, border_color=("#86efac", "#166534"))
        footer.pack(fill="x", padx=14, pady=(8, 0))

        # Row 1: Total Fee & Scheduled
        row1 = ctk.CTkFrame(footer, fg_color="transparent")
        row1.pack(fill="x", padx=14, pady=(10, 2))

        ctk.CTkLabel(row1, text="Total Fee:",
            font=ctk.CTkFont(size=12), text_color="#64748b").pack(side="left")
        self.lbl_total_fee = ctk.CTkLabel(row1, text="₹0",
            font=ctk.CTkFont(size=13, weight="bold"), text_color="#059669")
        self.lbl_total_fee.pack(side="left", padx=(6, 20))

        ctk.CTkLabel(row1, text="Scheduled:",
            font=ctk.CTkFont(size=12), text_color="#64748b").pack(side="left")
        self.lbl_sum = ctk.CTkLabel(row1, text="₹0",
            font=ctk.CTkFont(size=13, weight="bold"), text_color="#059669")
        self.lbl_sum.pack(side="left", padx=(6, 0))

        # Row 2: Unallocated Balance
        row2 = ctk.CTkFrame(footer, fg_color="transparent")
        row2.pack(fill="x", padx=14, pady=(2, 10))

        ctk.CTkLabel(row2, text="Unallocated Balance:",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#64748b").pack(side="left")
        self.lbl_unallocated = ctk.CTkLabel(row2, text="₹0",
            font=ctk.CTkFont(size=14, weight="bold"), text_color="#059669")
        self.lbl_unallocated.pack(side="left", padx=(6, 12))
        self.lbl_match = ctk.CTkLabel(row2, text="",
            font=ctk.CTkFont(size=11))
        self.lbl_match.pack(side="left")

        # Save button
        ctk.CTkButton(self.right, text="💾  Save Changes", height=42, corner_radius=10,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self._save_changes,
        ).pack(fill="x", padx=14, pady=(10, 4))

        self.lbl_save_status = ctk.CTkLabel(self.right, text="",
            font=ctk.CTkFont(size=12), anchor="w")
        self.lbl_save_status.pack(fill="x", padx=14, pady=(0, 12))

    # ── Data ──────────────────────────────────────────────────────── #

    def refresh(self):
        """Called every time the tab is navigated to.
        Only refreshes the student LIST (left panel). The right panel is only
        re-rendered if the selected student actually changed — this prevents
        the unbearable jitter when returning to a tab with a student already open.
        """
        self._load_students_quiet()  # Refresh list without invalidating cache
        if self._selected_student:
            sid = str(self._selected_student["id"])
            # Re-select in tree (visual only, no re-render if same student)
            try:
                self.tree.selection_set(sid)
            except Exception:
                pass
            # Only re-render if the right panel doesn't already show this student
            if self._rendered_sid != sid:
                self._on_select()

    def select_student_by_id(self, student_id):
        """Programmatically select a student in the tree by their UUID."""
        self._pending_select_id = student_id
        self._load_students()

    def _load_students(self, *_):
        """Full reload: clears cache and re-fetches everything.
        Called after a payment/save/delete to ensure data is fresh."""
        q = self.var_search.get()
        self.current_page = 1
        try:
            ay = self.winfo_toplevel()._current_academic_year
        except Exception:
            ay = ""
            
        def _fetch_data():
            try:
                students = self.db.search_students(q, academic_year_filter=ay)
                conn_im = self.db.pool.get_connection()
                cursor = conn_im.cursor(dictionary=True)
                cursor.execute(
                    "SELECT student_id, COUNT(*) AS n "
                    "FROM installment_schedules GROUP BY student_id"
                )
                counts = {r["student_id"]: r["n"] for r in cursor.fetchall()}
                cursor.close()
                conn_im.close()
                self.after(0, lambda: self._update_tree(students, counts))
            except Exception as e:
                print(f"[IM] load error: {e}")
                
        import threading
        threading.Thread(target=_fetch_data, daemon=True).start()
        self._invalidate_cache()  # Clear cache — data may have changed after a write

    def _load_students_quiet(self, *_):
        """Quiet reload: refreshes the student list WITHOUT invalidating the data cache.
        Safe to call on tab-return when no writes have happened."""
        q = self.var_search.get()
        self.current_page = 1
        try:
            ay = self.winfo_toplevel()._current_academic_year
        except Exception:
            ay = ""
            
        def _fetch_data():
            try:
                students = self.db.search_students(q, academic_year_filter=ay)
                conn_im = self.db.pool.get_connection()
                cursor = conn_im.cursor(dictionary=True)
                cursor.execute(
                    "SELECT student_id, COUNT(*) AS n "
                    "FROM installment_schedules GROUP BY student_id"
                )
                counts = {r["student_id"]: r["n"] for r in cursor.fetchall()}
                cursor.close()
                conn_im.close()
                self.after(0, lambda: self._update_tree(students, counts))
            except Exception as e:
                print(f"[IM] load error: {e}")
                
        import threading
        threading.Thread(target=_fetch_data, daemon=True).start()
        # NOTE: Cache is intentionally NOT invalidated here

    def _next_page(self):
        self.current_page += 1
        self._render_page()

    def _prev_page(self):
        self.current_page -= 1
        self._render_page()

    def _render_page(self):
        students = self._all_students_data
        counts   = self._all_counts_data
        total = len(students)
        total_pages = max(1, (total + self.page_size - 1) // self.page_size)
        self.current_page = max(1, min(self.current_page, total_pages))

        start = (self.current_page - 1) * self.page_size
        end   = start + self.page_size
        page_data = students[start:end]

        self.im_lbl_page.configure(text=f"{self.current_page}/{total_pages}")
        self.im_btn_prev.configure(state="normal" if self.current_page > 1 else "disabled")
        self.im_btn_next.configure(state="normal" if self.current_page < total_pages else "disabled")

        for row in self.tree.get_children():
            self.tree.delete(row)
        for s in page_data:
            n = counts.get(s["id"], 0)
            self.tree.insert("", "end", iid=s["id"], values=(
                s.get("member_id") or f"#{str(s['id'])[:8]}", s["name"], n or "-"
            ))

    def _update_tree(self, students, counts):
        self._all_students_data = students
        self._all_counts_data   = counts
        self.current_page = 1
        self._render_page()

        # Re-select if needed
        if getattr(self, "_pending_select_id", None):
            try:
                self.tree.selection_set(str(self._pending_select_id))
                self.tree.see(str(self._pending_select_id))
                self._on_select()
                self._pending_select_id = None
            except Exception:
                pass


    def _invalidate_cache(self, sid=None):
        if sid:
            self._data_cache.pop(str(sid), None)
        else:
            self._data_cache = {}

    def _on_select(self, _=None):
        """Debounced tree-select handler.
        Absorbs rapid clicks so only the last selected student triggers a DB fetch.
        """
        # Cancel any pending debounce timer
        if self._select_debounce_id is not None:
            self.after_cancel(self._select_debounce_id)
            self._select_debounce_id = None

        def _do_select():
            self._select_debounce_id = None
            sel = self.tree.selection()
            if not sel:
                return
            sid = str(sel[0])

            # If this student is already rendered on screen, do nothing
            if sid == self._rendered_sid and sid in self._data_cache:
                return

            # Check Cache first
            if sid in self._data_cache:
                cache = self._data_cache[sid]
                s = cache['student']
                insts = cache['insts']
                self._render_selection(s, insts)
            else:
                def _fetch_sel():
                    try:
                        s     = self.db.get_student_by_id(sid)
                        insts = self.db.get_installments(sid)
                        self._data_cache[sid] = {'student': s, 'insts': insts}
                        self.after(0, lambda: self._render_selection(s, insts))
                    except Exception as e:
                        self.after(0, lambda: messagebox.showerror("Error", str(e)))

                import threading
                threading.Thread(target=_fetch_sel, daemon=True).start()

        self._select_debounce_id = self.after(120, _do_select)

    def _render_selection(self, s, insts):
        self._selected_student = s
        self._rendered_sid = str(s["id"])  # Mark this student as currently rendered
        
        # Calculate previously applied discount
        freq = s.get("fee_frequency", "2")
        n    = int(freq) if str(freq).isdigit() else 1
        
        total_course_fee = float(s['total_course_fee'])
        sum_of_insts = sum(float(i['amount_due']) for i in insts)
        discount_amt = max(0.0, total_course_fee - sum_of_insts)
        
        pct = (discount_amt / total_course_fee) * 100 if total_course_fee > 0 else 0

        self.lbl_title.configure(text=f"📋  {s['name']}")
        self.lbl_sub.configure(
            text=f"{s.get('member_id') or f'#{str(s['id'])[:8]}'}  ·  {s['course']}  ·  "
                 f"Fee ₹{total_course_fee:,.2f}  ·  {n} installment{'s' if n>1 else ''}")
                 
        self.ent_discount.delete(0, "end")
        if discount_amt == 0:
            self.var_disc_type.set("Percentage (%)")
            self.ent_discount.insert(0, "0")
        elif abs(pct - round(pct, 1)) < 0.01 and round(pct, 1) in [1.0, 2.0, 3.0, 4.0, 5.0, 10.0, 15.0, 20.0, 25.0]:
            self.var_disc_type.set("Percentage (%)")
            self.ent_discount.insert(0, f"{pct:.1f}".rstrip('0').rstrip('.'))
        else:
            self.var_disc_type.set("Flat Amount (₹)")
            self.ent_discount.insert(0, f"{discount_amt:.0f}")
            
        self.lbl_save_status.configure(text="")
        self._render_inst_rows(insts)

    def _render_inst_rows(self, insts):
        # ── DOUBLE-BUFFER: build new content in a hidden frame, then swap instantly ──
        # This eliminates visual jitter when switching between students.
        old_frame = self.rows_frame
        new_frame = ctk.CTkFrame(self.right, fg_color="transparent")
        self.rows_frame = new_frame  # Point to new frame so helper methods (_render_create_schedule_ui) use it
        self._inst_rows = []

        if not insts:
            self._render_create_schedule_ui()
            # Swap: old out, new in (instant)
            old_frame.pack_forget()
            new_frame.pack(fill="x", padx=14, before=self.btn_add_inst)
            old_frame.destroy()
            return

        ST = {
            "PAID":    "#10b981",
            "UPCOMING": "#3b82f6",
            "PENDING": "#3b82f6",
            "OVERDUE": "#ef4444",
            "DUE SOON": "#f97316",
        }
        BG = {
            "PAID":    ("#f0fdf4", "#052e16"),
            "UPCOMING": ("#eff6ff", "#1e1b4b"),
            "PENDING": ("#ffffff", "#0f172a"),
            "OVERDUE": ("#fef2f2", "#450a0a"),
            "DUE SOON": ("#fffbeb", "#7c2d12"),
        }

        # ── Header Row ──
        header = ctk.CTkFrame(new_frame, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(0, 5))
        
        ctk.CTkLabel(header, text="Inst #", width=50, anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(8, 6))
        ctk.CTkLabel(header, text="Due Date (YYYY-MM-DD)", width=170, anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(header, text="Amount (₹)", width=100, anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(header, text="Status / Action", width=110, anchor="w", font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(0, 8))

        # Import once, outside the loop (avoids repeated import overhead per row)
        from tkcalendar import DateEntry

        for inst in insts:
            dd      = inst["due_date"]
            due_str = dd.strftime("%Y-%m-%d") if hasattr(dd, "strftime") else str(dd)
            status  = inst["status"]
            color   = ST.get(status, "#3b82f6")
            is_paid = (status == "PAID")
            
            # Map DB status to UI choice
            if status in ["UPCOMING", "DUE SOON", "OVERDUE", "PENDING"]:
                ui_choice = "Pay Later"
            elif status == "PARTIAL":
                ui_choice = "Partial"
            elif status == "PAID":
                ui_choice = "Pay Now"
            else:
                ui_choice = "Pay Later"

            row = ctk.CTkFrame(new_frame,
                fg_color=BG.get(status, BG["PENDING"]),
                corner_radius=8, border_width=1, border_color=color)
            row.pack(fill="x", pady=3)

            # ── #N badge ──
            badge_f = ctk.CTkFrame(row,
                fg_color="#059669" if is_paid else color,
                corner_radius=6, width=42, height=28)
            badge_f.pack_propagate(False)
            badge_f.pack(side="left", padx=(8, 6), pady=8)
            ctk.CTkLabel(badge_f, text=f"#{inst['inst_no']}",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="white").pack(expand=True)

            # ── Due date entry (CTkEntry — lightweight plain text, YYYY-MM-DD) ──
            ent_date = ctk.CTkEntry(row, width=130, height=32, corner_radius=6,
                border_width=1, border_color=("#e2e8f0", "#334155"),
                font=ctk.CTkFont(size=12),
                placeholder_text="YYYY-MM-DD")
            ent_date.insert(0, due_str)
            if is_paid:
                ent_date.configure(state="disabled")
            ent_date.pack(side="left", padx=(0, 6))

            # ── Price entry ──
            ent_due = ctk.CTkEntry(row, width=85, height=32, corner_radius=6,
                border_width=1, border_color=("#e2e8f0", "#334155"))
            ent_due.insert(0, f"{float(inst['amount_due']):.2f}")
            ent_due.pack(side="left", padx=(0, 6))
            # Lock amount for PAID — only upcoming installments are editable
            if is_paid:
                ent_due.configure(state="disabled")
            else:
                ent_due.bind("<KeyRelease>", lambda _: self._update_totals())

            # ── Status Badge ──
            status_f = ctk.CTkFrame(row, fg_color=color, corner_radius=6, width=80, height=32)
            status_f.pack_propagate(False)
            status_f.pack(side="left", padx=(8, 10))
            ctk.CTkLabel(status_f, text=status,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color="white").pack(expand=True)

            # ── Action Buttons (Direct Inline) ──
            if not is_paid:
                opt_mode = ctk.CTkOptionMenu(row, values=["Online", "Cash", "Cheque"],
                    width=85, height=32, corner_radius=6,
                    fg_color=("#f8fafc", NAVY), button_color=ORANGE, button_hover_color=ORANGE_HOV)
                opt_mode.pack(side="left", padx=(0, 4))
                
                btn_pay = ctk.CTkButton(row, text="✅ Pay", width=65, height=32, corner_radius=6,
                    font=ctk.CTkFont(weight="bold", size=11),
                    fg_color="#059669", hover_color="#047857",
                    command=lambda i=inst, e=ent_due, m=opt_mode: self._pay_inline(i, e, m.get()))
                btn_pay.pack(side="left", padx=(0, 4))

                btn_later = ctk.CTkButton(row, text="⏳ Later", width=65, height=32, corner_radius=6,
                    font=ctk.CTkFont(weight="bold", size=11),
                    fg_color="#f59e0b", hover_color="#d97706",
                    command=lambda i=inst: self._pay_later(i))
                btn_later.pack(side="left")

                # ── 🗑 Remove Button ──
                btn_del = ctk.CTkButton(row, text="🗑", width=36, height=32, corner_radius=6,
                    font=ctk.CTkFont(size=14),
                    fg_color="#dc2626", hover_color="#b91c1c",
                    command=lambda i=inst: self._delete_installment_row(i))
                btn_del.pack(side="right", padx=(0, 8))
            else:
                ctk.CTkLabel(row, text="✔ Completed", font=ctk.CTkFont(size=12, weight="bold"),
                    text_color="#059669").pack(side="left", padx=10)

            self._inst_rows.append({
                "id":       inst["id"],
                "ent_date": ent_date,
                "ent_due":  ent_due,
                "inst_no":  inst["inst_no"],
                "student_id": inst["student_id"],
                "status": status,
                "paid": float(inst["amount_paid"]),
                "original_due": float(inst["amount_due"])
            })

        # ── SWAP: remove old frame, show new frame in the same position — instant ──
        old_frame.pack_forget()
        new_frame.pack(fill="x", padx=14, before=self.btn_add_inst)
        old_frame.destroy()

        self._update_totals()

    def _pay_inline(self, inst, ent_due, mode="Online"):
        """Direct inline pay with confirmation dialog."""
        try:
            pay_amt = float(ent_due.get().strip() or 0)
        except ValueError:
            self.lbl_save_status.configure(text="⚠ Invalid amount.", text_color="#dc2626")
            return

        if pay_amt <= 0:
            self.lbl_save_status.configure(text="⚠ Amount must be greater than ₹0.", text_color="#dc2626")
            return

        original_due = float(inst["amount_due"])

        if pay_amt > original_due + 0.01:
            self.lbl_save_status.configure(text="⚠ Cannot pay more than due amount.", text_color="#dc2626")
            return

        remainder = round(original_due - pay_amt, 2) if pay_amt < original_due - 0.01 else 0

        # ── Confirmation Dialog ──
        msg = (f"Confirm Payment for Installment #{inst['inst_no']}?\n\n"
               f"  Paying Now:     ₹{pay_amt:,.2f}\n"
               f"  Original Due:   ₹{original_due:,.2f}\n")
        if remainder > 0:
            msg += f"  Remaining:      ₹{remainder:,.2f}  (new installment)\n"
        else:
            msg += f"  Remaining:      ₹0  (fully paid)\n"
        msg += "\nThis action is permanent."

        ok = messagebox.askyesno("Confirm Payment", msg, icon="question", parent=self)
        if not ok:
            return

        sid = inst["student_id"]
        from datetime import date as _date

        try:
            # Step A: Resize current row to the pay amount
            if abs(pay_amt - original_due) > 0.01:
                self.db.update_installment(inst["id"], str(inst["due_date"]), pay_amt)

            # Record payment → marks as PAID
            self.db.record_installment_payment(
                inst_id=inst["id"],
                amount=pay_amt,
                payment_date=_date.today().strftime("%Y-%m-%d"),
                payment_info=f"Installment #{inst['inst_no']}",
                payment_mode=mode
            )

            # Step B: If remainder, spawn a new UPCOMING row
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

            # Refresh view
            self._invalidate_cache(sid)
            self.lbl_save_status.configure(
                text=f"✅  ₹{pay_amt:,.2f} paid for Installment #{inst['inst_no']}!",
                text_color="#059669")
            self._load_students()
            self._selected_student = self.db.get_student_by_id(sid)
            insts = self.db.get_installments(sid)
            self._render_inst_rows(insts)
            try:
                self.tree.selection_set(str(sid))
            except Exception:
                pass
        except Exception as e:
            self.lbl_save_status.configure(text=f"✖ {e}", text_color="#dc2626")

    def _pay_later(self, inst):
        """Mark this installment as OVERDUE — no payment, just defer."""
        sid = inst["student_id"]
        try:
            # Set split_due_date to mark it for later follow-up
            self.db.mark_installment_split(inst["id"], str(date.today()))
            self._invalidate_cache(sid)
            self.lbl_save_status.configure(
                text=f"⏳ Installment #{inst['inst_no']} marked for later.",
                text_color="#f59e0b")
            insts = self.db.get_installments(sid)
            self._render_inst_rows(insts)
        except Exception as e:
            self.lbl_save_status.configure(text=f"✖ {e}", text_color="#dc2626")

    # ── Totals ────────────────────────────────────────────────────── #

    def _on_disc_type_change(self, new_type):
        if not self._selected_student: return
        total_fee = float(self._selected_student["total_course_fee"])
        try:
            val = float(self.ent_discount.get().strip() or 0)
        except ValueError:
            val = 0.0
            
        if "Percentage" in new_type:
            pct = (val / total_fee) * 100 if total_fee > 0 else 0
            self.ent_discount.delete(0, "end")
            self.ent_discount.insert(0, f"{pct:.1f}".rstrip('0').rstrip('.'))
        else:
            amt = total_fee * (val / 100)
            self.ent_discount.delete(0, "end")
            self.ent_discount.insert(0, f"{amt:.0f}")
            
        self._update_totals()

    def _update_totals(self):
        if not self._selected_student:
            return
        total_fee = float(self._selected_student["total_course_fee"])
        try:
            val = float(self.ent_discount.get().strip() or 0)
        except ValueError:
            val = 0.0
            
        if "Percentage" in self.var_disc_type.get():
            disc_amt = total_fee * (val / 100)
        else:
            disc_amt = val
            
        effective = max(0.0, total_fee - disc_amt)
        saved = total_fee - effective
        self.lbl_disc_info.configure(
            text=f"  Save ₹{saved:,.2f}  →  Payable ₹{effective:,.2f}" if saved > 0 else "  No discount")

        total_inst = 0.0
        for r in self._inst_rows:
            if r["status"] == "PAID":
                total_inst += r["paid"]
                continue
            try:
                total_inst += float(r["ent_due"].get().strip() or 0)
            except (ValueError, Exception):
                pass

        # Live Math Footer
        self.lbl_total_fee.configure(text=f"₹{effective:,.2f}")
        self.lbl_sum.configure(text=f"₹{total_inst:,.2f}")

        unallocated = effective - total_inst
        if abs(unallocated) < 1:
            self.lbl_unallocated.configure(text="₹0", text_color="#059669")
            self.lbl_match.configure(text="✅ Perfectly Allocated", text_color="#059669")
        elif unallocated > 0:
            self.lbl_unallocated.configure(text=f"₹{unallocated:,.2f}", text_color="#f59e0b")
            self.lbl_match.configure(text="⚠ Needs more installments", text_color="#f59e0b")
        else:
            self.lbl_unallocated.configure(text=f"-₹{abs(unallocated):,.2f}", text_color="#dc2626")
            self.lbl_match.configure(text="🚫 Over-allocated!", text_color="#dc2626")

    def _render_create_schedule_ui(self):
        """Show a form to manually create installments for a student who has none."""
        if not self._selected_student:
            return

        s = self._selected_student
        total_fee = float(s.get("total_course_fee", 0))
        discount  = float(s.get("discount", 0))
        effective = max(0.0, total_fee - discount)

        # Info banner
        info_f = ctk.CTkFrame(self.rows_frame,
            fg_color=("#fff7ed", "#431407"), corner_radius=8,
            border_width=1, border_color=("#fed7aa", "#7c2d12"))
        info_f.pack(fill="x", pady=(4, 8))
        ctk.CTkLabel(info_f,
            text=f"⚠  No installment schedule found for {s['name']}.",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=(ORANGE, "#fb923c"), anchor="w").pack(fill="x", padx=12, pady=(8, 2))
        ctk.CTkLabel(info_f,
            text=f"   Total Payable: ₹{effective:,.2f}  |  Create installments manually below.",
            font=ctk.CTkFont(size=11), text_color=("#92400e", "#fcd34d"), anchor="w").pack(fill="x", padx=12, pady=(0, 8))

        # Controls row
        ctrl = ctk.CTkFrame(self.rows_frame, fg_color="transparent")
        ctrl.pack(fill="x", pady=(0, 6))
        ctk.CTkLabel(ctrl, text="Number of Installments:",
            font=ctk.CTkFont(size=12, weight="bold")).pack(side="left", padx=(0, 8))
        self._new_n_var = ctk.StringVar(value="2")
        ctk.CTkOptionMenu(ctrl,
            values=[str(i) for i in range(1, 13)],
            variable=self._new_n_var, width=70, height=32, corner_radius=6,
            fg_color=("#f8fafc", NAVY), button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self._refresh_new_inst_rows(effective)
        ).pack(side="left")
        ctk.CTkLabel(ctrl, text=f"  (Payable ₹{effective:,.2f})",
            font=ctk.CTkFont(size=11), text_color="#64748b").pack(side="left", padx=(8, 0))

        # Dynamic rows container
        self._new_inst_rows_frame = ctk.CTkFrame(self.rows_frame, fg_color="transparent")
        self._new_inst_rows_frame.pack(fill="x")
        self._new_inst_entries = []  # (ent_date, ent_amount) per row

        self._refresh_new_inst_rows(effective)

        # Create button
        ctk.CTkButton(self.rows_frame, text="✅  Create Installment Schedule",
            height=40, corner_radius=10,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=lambda: self._create_schedule_from_ui(effective)
        ).pack(fill="x", pady=(10, 0))

    def _refresh_new_inst_rows(self, effective: float):
        """Rebuild the per-installment entry rows for manual schedule creation."""
        for w in self._new_inst_rows_frame.winfo_children():
            w.destroy()
        self._new_inst_entries = []

        try:
            n = int(self._new_n_var.get())
        except (ValueError, AttributeError):
            n = 2

        per = round(effective / n, 2) if n else 0

        from datetime import date as _date

        # Column header
        hdr = ctk.CTkFrame(self._new_inst_rows_frame, fg_color=("#f1f5f9", NAVY), corner_radius=6)
        hdr.pack(fill="x", pady=(0, 4))
        for txt, w in [("#", 42), ("Due Date (YYYY-MM-DD)", 170), ("Amount (₹)", 120)]:
            ctk.CTkLabel(hdr, text=txt, width=w,
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=("#64748b", "#94a3b8"), anchor="w").pack(side="left", padx=6, pady=5)

        today = _date.today()
        for i in range(n):
            row = ctk.CTkFrame(self._new_inst_rows_frame,
                fg_color=("#f8fafc", NAVY_LIGHT), corner_radius=8,
                border_width=1, border_color=("#e2e8f0", "#334155"))
            row.pack(fill="x", pady=2)

            # Badge
            badge = ctk.CTkFrame(row, fg_color=ORANGE, corner_radius=6, width=36, height=28)
            badge.pack_propagate(False)
            badge.pack(side="left", padx=(8, 6), pady=8)
            ctk.CTkLabel(badge, text=f"#{i+1}",
                font=ctk.CTkFont(size=11, weight="bold"), text_color="white").pack(expand=True)

            # Date entry — lightweight CTkEntry, no calendar overhead
            try:
                import calendar
                m = today.month + i
                y = today.year + (m - 1) // 12
                m = ((m - 1) % 12) + 1
                day = min(today.day, calendar.monthrange(y, m)[1])
                default_date = _date(y, m, day).strftime("%Y-%m-%d")
            except Exception:
                default_date = today.strftime("%Y-%m-%d")

            ent_date = ctk.CTkEntry(row, width=130, height=32, corner_radius=6,
                border_width=1, border_color=("#e2e8f0", "#334155"),
                font=ctk.CTkFont(size=12), placeholder_text="YYYY-MM-DD")
            ent_date.insert(0, default_date)
            ent_date.pack(side="left", padx=(0, 8))

            # Amount entry
            ent_amt = ctk.CTkEntry(row, width=100, height=32, corner_radius=6,
                border_width=1, border_color=("#e2e8f0", "#334155"))
            ent_amt.insert(0, f"{per:.2f}")
            ent_amt.pack(side="left", padx=(0, 8))

            self._new_inst_entries.append((ent_date, ent_amt))

    def _create_schedule_from_ui(self, effective: float):
        """Read entries and call db.create_installment_schedule_custom."""
        if not self._selected_student or not self._new_inst_entries:
            return
        try:
            dates, amounts = [], []
            for ent_date, ent_amt in self._new_inst_entries:
                dates.append(ent_date.get())
                amounts.append(float(ent_amt.get().strip() or 0))

            if any(a <= 0 for a in amounts):
                self.lbl_save_status.configure(
                    text="⚠  All amounts must be > 0.", text_color="#dc2626")
                return

            sid = self._selected_student["id"]
            self.db.create_installment_schedule_custom(sid, dates, amounts)
            self._invalidate_cache(sid)
            self.lbl_save_status.configure(
                text=f"✅  Schedule created with {len(dates)} installments!",
                text_color="#059669")
            # Refresh the view
            insts = self.db.get_installments(sid)
            self._render_inst_rows(insts)
            self._load_students()
            try:
                self.tree.selection_set(str(sid))
            except Exception:
                pass
        except Exception as e:
            self.lbl_save_status.configure(text=f"✖  {e}", text_color="#dc2626")

    # ── Add / Delete Installment ───────────────────────────────────── #

    def _add_installment_row(self):
        """Add a new installment row to the database and refresh the view."""
        if not self._selected_student:
            self.lbl_save_status.configure(
                text="⚠ Select a student first.", text_color="#dc2626")
            return

        s = self._selected_student
        sid = s["id"]
        total_fee = float(s["total_course_fee"])

        # Calculate effective fee (after discount)
        try:
            val = float(self.ent_discount.get().strip() or 0)
        except ValueError:
            val = 0.0
        if "Percentage" in self.var_disc_type.get():
            disc_amt = total_fee * (val / 100)
        else:
            disc_amt = val
        effective = max(0.0, total_fee - disc_amt)

        # Calculate current scheduled total
        scheduled = 0.0
        for r in self._inst_rows:
            if r["status"] == "PAID":
                scheduled += r["paid"]
            else:
                try:
                    scheduled += float(r["ent_due"].get().strip() or 0)
                except (ValueError, Exception):
                    pass

        remaining = max(0.0, effective - scheduled)

        # Determine next inst_no and next due date
        if self._inst_rows:
            last_no = max(r["inst_no"] for r in self._inst_rows)
            try:
                last_date_str = self._inst_rows[-1]["ent_date"].get().strip()
                from datetime import datetime, timedelta
                import calendar
                ld = datetime.strptime(last_date_str, "%Y-%m-%d").date()
                m = ld.month + 1
                y = ld.year + (m - 1) // 12
                m = ((m - 1) % 12) + 1
                day = min(ld.day, calendar.monthrange(y, m)[1])
                next_date = date(y, m, day).strftime("%Y-%m-%d")
            except Exception:
                next_date = date.today().strftime("%Y-%m-%d")
        else:
            last_no = 0
            next_date = date.today().strftime("%Y-%m-%d")

        new_no = last_no + 1
        new_amount = round(remaining, 2) if remaining > 0 else 0.0

        try:
            self.db.add_single_installment(sid, new_no, next_date, new_amount)
            self._invalidate_cache(sid)
            self.lbl_save_status.configure(
                text=f"✅ Installment #{new_no} added (₹{new_amount:,.2f})",
                text_color="#059669")
            # Refresh
            insts = self.db.get_installments(sid)
            self._render_inst_rows(insts)
            self._load_students()
            try:
                self.tree.selection_set(str(sid))
            except Exception:
                pass
        except Exception as e:
            self.lbl_save_status.configure(text=f"✖ {e}", text_color="#dc2626")

    def _delete_installment_row(self, inst):
        """Hard delete an installment from Cloud and Local with confirmation."""
        ok = messagebox.askyesno(
            "Delete Installment",
            f"Permanently delete Installment #{inst['inst_no']}?\n\n"
            f"Amount: ₹{float(inst['amount_due']):,.2f}\n"
            f"⚠ Requires internet connection.",
            icon="warning",
            parent=self)
        if not ok:
            return

        sid = self._selected_student["id"]
        try:
            self.db.delete_installment(inst["id"])
            self._invalidate_cache(sid)
            self.lbl_save_status.configure(
                text=f"✅ Installment #{inst['inst_no']} deleted from Cloud & Local.",
                text_color="#059669")
            # Refresh
            insts = self.db.get_installments(sid)
            self._render_inst_rows(insts)
            self._load_students()
            try:
                self.tree.selection_set(str(sid))
            except Exception:
                pass
        except Exception as e:
            err_msg = str(e)
            if "Sync Error" in err_msg or "Connection" in err_msg:
                messagebox.showwarning("⚠ Connection Required",
                    "Could not delete from Cloud. Deletion aborted.\n\n"
                    "Please check your internet connection.", parent=self)
            else:
                messagebox.showerror("Delete Failed", err_msg, parent=self)

    # ── Save ──────────────────────────────────────────────────────── #

    def _save_changes(self):
        if not self._selected_student:
            self.lbl_save_status.configure(
                text="⚠ Select a student first.", text_color="#dc2626")
            return
        if not self._inst_rows:
            self.lbl_save_status.configure(
                text="⚠ No installments to save.", text_color="#dc2626")
            return

        # ── Phase 4: Validation Guards ──
        total_fee = float(self._selected_student["total_course_fee"])
        try:
            val = float(self.ent_discount.get().strip() or 0)
        except ValueError:
            val = 0.0
        if "Percentage" in self.var_disc_type.get():
            disc_amt = total_fee * (val / 100)
        else:
            disc_amt = val
        effective = max(0.0, total_fee - disc_amt)

        # Collect all dates and amounts for validation
        dates_list = []
        total_scheduled = 0.0
        for r in self._inst_rows:
            try:
                new_date = r["ent_date"].get().strip()
                new_due = float(r["ent_due"].get().strip() or 0)
            except (ValueError, Exception):
                self.lbl_save_status.configure(
                    text=f"⚠ Invalid amount in Installment #{r['inst_no']}.", text_color="#dc2626")
                return

            if not new_date:
                self.lbl_save_status.configure(
                    text=f"⚠ Date is empty for Installment #{r['inst_no']}.", text_color="#dc2626")
                return

            dates_list.append(new_date)
            if r["status"] == "PAID":
                total_scheduled += r["paid"]
            else:
                total_scheduled += new_due

        # Over-Limit Guard
        if total_scheduled > effective + 0.01:
            self.lbl_save_status.configure(
                text=f"🚫 Total installments (₹{total_scheduled:,.2f}) exceed course fee (₹{effective:,.2f})!",
                text_color="#dc2626")
            return

        # Date Guard — chronological order
        for i in range(1, len(dates_list)):
            if dates_list[i] < dates_list[i - 1]:
                self.lbl_save_status.configure(
                    text=f"🚫 Installment #{i + 1} date must be after #{i}!",
                    text_color="#dc2626")
                return

        # All validations passed — save
        try:
            saved = 0
            for r in self._inst_rows:
                if r["status"] == "PAID":
                    continue  # Don't modify paid installments
                new_date = r["ent_date"].get().strip()
                new_due = float(r["ent_due"].get().strip() or 0)
                self.db.update_installment(r["id"], new_date, new_due)
                saved += 1

            self._invalidate_cache(self._selected_student["id"]) # Invalidate
            self.lbl_save_status.configure(
                text=f"✔  {saved} installment{'s' if saved != 1 else ''} saved!",
                text_color="#059669")
            self._load_students()
            try:
                self.tree.selection_set(str(self._selected_student["id"]))
                self._on_select()
            except Exception:
                pass
        except Exception as e:
            self.lbl_save_status.configure(text=f"✖  {e}", text_color="#dc2626")


class PaymentDialog(ctk.CTkToplevel):
    """A popup dialog to record full, partial, or delayed payments."""
    def __init__(self, parent, db, inst, student, success_callback, payment_mode="Online"):
        super().__init__(parent)
        self.db = db
        self.inst = inst
        self.student = student
        self.success_callback = success_callback
        self.payment_mode = payment_mode
        
        self.title("Record Payment")
        self.geometry("420x520")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        # Calculate remaining
        self.amt_due = float(inst['amount_due'])
        self.amt_paid = float(inst['amount_paid'])
        self.remaining = self.amt_due - self.amt_paid

        self._build_ui()

    def _build_ui(self):
        # Header
        hdr = ctk.CTkFrame(self, fg_color=("#f8fafc", "#0f172a"), corner_radius=0)
        hdr.pack(fill="x")
        ctk.CTkLabel(hdr, text=f"Installment #{self.inst['inst_no']} Payment",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=20, weight="bold"),
            text_color="#c2410c").pack(pady=(16, 4))
        ctk.CTkLabel(hdr, text=f"{self.student['name']}  ·  Remaining: ₹{self.remaining:,.2f}",
            font=ctk.CTkFont(size=12), text_color="#64748b").pack(pady=(0, 16))

        # Body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24, pady=16)

        # Method
        ctk.CTkLabel(body, text="Payment Method:", font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w")
        self.var_method = ctk.StringVar(value="Pay Full Amount Now")
        om = ctk.CTkOptionMenu(body, variable=self.var_method,
            values=["Pay Full Amount Now", "Pay Partial Amount", "Delay to Later Date"],
            command=self._on_method_change, width=370, height=36)
        om.pack(anchor="w", pady=(4, 16))

        # (payment_info is set automatically as "Installment #N")

        # Amount Frame
        self.f_amount = ctk.CTkFrame(body, fg_color="transparent")
        self.f_amount.pack(fill="x", pady=4)
        ctk.CTkLabel(self.f_amount, text="Amount Paying Today (₹):", font=ctk.CTkFont(size=12)).pack(anchor="w")
        self.ent_amount = ctk.CTkEntry(self.f_amount, width=370, height=36)
        self.ent_amount.insert(0, f"{self.remaining:.2f}")
        self.ent_amount.pack(anchor="w", pady=(4, 0))

        # Date Frame
        self.f_date = ctk.CTkFrame(body, fg_color="transparent")
        self.f_date.pack(fill="x", pady=12)
        ctk.CTkLabel(self.f_date, text="Follow-up Date (YYYY-MM-DD):", font=ctk.CTkFont(size=12)).pack(anchor="w")
        from tkcalendar import DateEntry
        self.date_picker = DateEntry(self.f_date, width=15, background='#0f172a',
                                     foreground='white', borderwidth=2, date_pattern='yyyy-mm-dd')
        self.date_picker.pack(anchor="w", pady=(4, 0))
        
        # Initial UI state
        self._on_method_change(self.var_method.get())

        # Error label
        self.lbl_err = ctk.CTkLabel(body, text="", text_color="#dc2626", font=ctk.CTkFont(size=11))
        self.lbl_err.pack(pady=4)

        # Buttons
        btn_f = ctk.CTkFrame(body, fg_color="transparent")
        btn_f.pack(fill="x", side="bottom", pady=8)
        
        ctk.CTkButton(btn_f, text="Cancel", width=100, fg_color="#64748b", hover_color="#475569",
            command=self.destroy).pack(side="left")
        ctk.CTkButton(btn_f, text="Confirm Payment", width=140, fg_color="#059669", hover_color="#047857",
            font=ctk.CTkFont(weight="bold"), command=self._confirm).pack(side="right")

    def _on_method_change(self, method):
        if method == "Pay Full Amount Now":
            self.ent_amount.configure(state="normal")
            self.ent_amount.delete(0, "end")
            self.ent_amount.insert(0, f"{self.remaining:.2f}")
            self.ent_amount.configure(state="disabled")
            self.date_picker.configure(state="disabled")
        elif method == "Pay Partial Amount":
            self.ent_amount.configure(state="normal")
            self.ent_amount.delete(0, "end")
            self.ent_amount.insert(0, "")
            self.date_picker.configure(state="normal")
        else: # Delay to Later Date
            self.ent_amount.configure(state="normal")
            self.ent_amount.delete(0, "end")
            self.ent_amount.insert(0, "0.00")
            self.ent_amount.configure(state="disabled")
            self.date_picker.configure(state="normal")

    def _confirm(self):
        method = self.var_method.get()
        from datetime import date
        today_str = date.today().strftime("%Y-%m-%d")

        try:
            amt = float(self.ent_amount.get().strip() or 0)
        except ValueError:
            self.lbl_err.configure(text="Invalid amount entered.")
            return

        if amt > self.remaining + 0.01:
            self.lbl_err.configure(text="Cannot pay more than remaining balance.")
            return

        split_date = None
        if method in ("Pay Partial Amount", "Delay to Later Date"):
            split_date = self.date_picker.get()
            if not split_date:
                self.lbl_err.configure(text="Follow-up date is required.")
                return

        try:
            if method == "Delay to Later Date":
                self.db.mark_installment_split(self.inst["id"], split_date)
            else:
                is_split = (method == "Pay Partial Amount" and amt < self.remaining - 0.01)

                if is_split:
                    remainder = round(self.remaining - amt, 2)
                    # Step A: Resize current row's amount_due = amt paid
                    self.db.update_installment(
                        self.inst["id"],
                        str(self.inst["due_date"]),
                        amt
                    )

                # Record payment — now amount == amount_due → marks as PAID
                self.db.record_installment_payment(
                    inst_id=self.inst["id"],
                    amount=amt,
                    payment_date=today_str,
                    split_due_date=None,
                    payment_info=f"Installment #{self.inst['inst_no']}",
                    payment_mode=self.payment_mode
                )

                if is_split:
                    # Step B: Spawn new UPCOMING row with remainder
                    all_insts = self.db.get_installments(self.inst["student_id"])
                    max_no = max((i["inst_no"] for i in all_insts), default=0)
                    self.db.add_single_installment(
                        self.inst["student_id"], max_no + 1, split_date, remainder
                    )

            self.success_callback(self.inst["inst_no"])
            self.destroy()
        except Exception as e:
            self.lbl_err.configure(text=f"Database error: {e}")
