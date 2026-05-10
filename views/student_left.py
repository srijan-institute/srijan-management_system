"""
views/student_left.py
---------------------
Students Left Directory — Lists all students who have been marked as 'LEFT'.
Shows their profile details and collected amounts.
"""

import customtkinter as ctk
from tkinter import ttk, messagebox
from utils.fee_calculator import calculate_installments, summary
from views.add_student import AddStudentView

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"


class StudentLeftView(ctk.CTkFrame):
    def __init__(self, parent, db_manager):
        super().__init__(parent, fg_color="transparent")
        self.db = db_manager
        self._current_data = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(30, 10))

        title_f = ctk.CTkFrame(header, fg_color="transparent")
        title_f.pack(side="left")
        ctk.CTkLabel(
            title_f, text="Students Left",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_f, text="Students who have left the institute — their paid fee history is preserved",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12),
            text_color="#64748b",
        ).pack(anchor="w")

        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(0, 16)
        )

        # Search + filter bar
        sf = ctk.CTkFrame(self, fg_color="transparent")
        sf.pack(fill="x", padx=30, pady=(0, 12))
        sf.columnconfigure(0, weight=1)

        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", lambda *_: self.refresh())

        self.ent_search = ctk.CTkEntry(
            sf, textvariable=self.var_search,
            placeholder_text="\uE721  Search by name or ID…",
            height=42, corner_radius=10,
            border_width=1, border_color=("#e2e8f0", "#3f3f46"),
            font=ctk.CTkFont(size=13),
        )
        self.ent_search.grid(row=0, column=0, sticky="ew", padx=(0, 10))

        ctk.CTkButton(
            sf, text="\uE721  Search", width=100, height=42, corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self.refresh,
        ).grid(row=0, column=1)

        ctk.CTkLabel(sf, text="Course:", font=ctk.CTkFont(size=13), text_color="#64748b").grid(row=0, column=2, padx=(20, 10))
        self.var_course_filter = ctk.StringVar(value="All")
        ctk.CTkOptionMenu(
            sf, variable=self.var_course_filter,
            values=["All"] + AddStudentView.COURSES,
            width=110, height=42, corner_radius=10,
            fg_color=("#f8fafc", NAVY), button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=lambda _: self.refresh(),
        ).grid(row=0, column=3)

        # Summary card (total collected from left students)
        self.summary_frame = ctk.CTkFrame(self, fg_color=(NAVY_LIGHT, NAVY_LIGHT), corner_radius=12, border_width=1, border_color="#334155")
        self.summary_frame.pack(fill="x", padx=30, pady=(0, 12))

        sum_inner = ctk.CTkFrame(self.summary_frame, fg_color="transparent")
        sum_inner.pack(fill="x", padx=20, pady=12)

        self.lbl_count = ctk.CTkLabel(sum_inner, text="— students left",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
            text_color="#f97316")
        self.lbl_count.pack(side="left")

        self.lbl_amount = ctk.CTkLabel(sum_inner, text="Total Collected: —",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=13),
            text_color="#94a3b8")
        self.lbl_amount.pack(side="right")

        # Table
        table_frame = ctk.CTkFrame(
            self, fg_color=("#ffffff", NAVY_LIGHT),
            corner_radius=14, border_width=1,
            border_color=("#e2e8f0", "#334155"),
        )

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "Left.Treeview",
            background=NAVY_LIGHT, foreground="#f8fafc",
            rowheight=48, fieldbackground=NAVY_LIGHT, borderwidth=0,
            font=("Segoe UI", 12),
        )
        style.configure(
            "Left.Treeview.Heading",
            background=NAVY, foreground="#cbd5e1",
            relief="flat", font=("Segoe UI", 13, "bold"), padding=(6, 12),
        )
        style.map("Left.Treeview", background=[("selected", ORANGE)], foreground=[("selected", "white")])

        cols = ("id", "name", "gender", "category", "course", "course_type", "phone", "admission_date", "total_fee", "total_paid")
        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings", style="Left.Treeview")

        headers = {
            "id":             ("Member ID",      120, "center"),
            "name":           ("Student Name",   180, "w"),
            "gender":         ("Gender",          60, "center"),
            "category":       ("Category",        60, "center"),
            "course":         ("Course",          80, "center"),
            "course_type":    ("Type",           120, "w"),
            "phone":          ("Phone",          120, "center"),
            "admission_date": ("Admission",      100, "center"),
            "total_fee":      ("Total Fee",       90, "e"),
            "total_paid":     ("Collected",       90, "e"),
        }
        for c, (txt, w, anc) in headers.items():
            self.tree.heading(c, text=txt)
            self.tree.column(c, width=w, anchor=anc, stretch=(c == "name"))

        scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scroll_x = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree.grid(row=0, column=0, sticky="nsew", padx=(10, 0), pady=(10, 0))
        scroll_y.grid(row=0, column=1, sticky="ns", padx=(0, 10), pady=(10, 0))
        scroll_x.grid(row=1, column=0, sticky="ew", padx=(10, 0), pady=(0, 10))

        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self._show_details)
        self.tree.tag_configure("left_row", foreground="#94a3b8")

        # Action bar
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.pack(side="bottom", fill="x", padx=30, pady=(10, 20))

        ctk.CTkLabel(
            action_frame,
            text="\U0001F4A1 Double-click to view student details",
            font=ctk.CTkFont(size=12), text_color="#64748b",
        ).pack(side="left")

        ctk.CTkButton(
            action_frame, text="\uE8A5 View",
            width=100, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self._show_details,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            action_frame, text="\uE72C Refresh",
            width=100, height=36, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color="#475569", hover_color="#334155",
            command=self.refresh,
        ).pack(side="right", padx=(8, 0))

        table_frame.pack(fill="both", expand=True, padx=30, pady=(0, 0))

    def refresh(self, *_):
        import threading
        threading.Thread(target=self._load_data, daemon=True).start()

    def _load_data(self):
        try:
            query = self.var_search.get().strip() if hasattr(self, 'var_search') else ""
            course = self.var_course_filter.get() if hasattr(self, 'var_course_filter') else "All"
            try:
                academic_year_filter = self.winfo_toplevel()._current_academic_year
            except Exception:
                academic_year_filter = ""

            data = self.db.search_students(query, course, academic_year_filter=academic_year_filter, status_filter="LEFT")
            self.after(0, lambda: self._update_ui(data))
        except Exception as e:
            self.after(0, lambda: messagebox.showerror("Error", str(e)))

    def _update_ui(self, data):
        if not self.winfo_exists():
            return
        self._current_data = data
        self.tree.delete(*self.tree.get_children())

        total_paid = 0
        for item in data:
            paid = float(item.get("total_paid") or 0)
            total_paid += paid
            self.tree.insert("", "end", iid=item["id"], values=(
                item.get("member_id") or f"#{str(item['id'])[:8]}",
                item["name"],
                item.get("gender", ""),
                item.get("category", ""),
                item.get("course", ""),
                item.get("course_type", ""),
                item.get("phone", ""),
                str(item.get("admission_date", "") or ""),
                f"\u20b9{float(item.get('total_course_fee', 0)):,.0f}",
                f"\u20b9{paid:,.0f}",
            ), tags=("left_row",))

        count = len(data)
        self.lbl_count.configure(text=f"{count} student{'s' if count != 1 else ''} left")
        self.lbl_amount.configure(text=f"Total Collected from them: \u20b9{total_paid:,.0f}")

    def _show_details(self, *_):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Please select a student first.")
            return
        student_id = sel[0]
        item = next((s for s in self._current_data if s["id"] == student_id), None)
        if not item:
            return

        win = ctk.CTkToplevel(self)
        win.title(f"Details — {item['name']} (LEFT)")
        win.geometry("640x560")
        win.grab_set()

        ctk.CTkLabel(win, text=item["name"],
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=22, weight="bold"),
            text_color="#f97316"
        ).pack(pady=(20, 4))
        ctk.CTkLabel(win, text=f"\U0001F6AB Student has LEFT the institute",
            font=ctk.CTkFont(size=13), text_color="#ef4444"
        ).pack(pady=(0, 16))

        sf = ctk.CTkScrollableFrame(win, fg_color="transparent")
        sf.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        fields = [
            ("Member ID",       item.get("member_id", "")),
            ("Father's Name",   item.get("father_name", "")),
            ("Date of Birth",   str(item.get("dob", ""))),
            ("Gender",          item.get("gender", "")),
            ("Category",        item.get("category", "")),
            ("Phone",           item.get("phone", "")),
            ("Address",         item.get("address", "")),
            ("Course",          item.get("course", "")),
            ("Course Type",     item.get("course_type", "")),
            ("Medium",          item.get("medium", "")),
            ("Admission Date",  str(item.get("admission_date", ""))),
            ("Total Fee",       f"\u20b9{float(item.get('total_course_fee', 0)):,.0f}"),
            ("Discount",        f"\u20b9{float(item.get('discount', 0)):,.0f}"),
            ("Collected",       f"\u20b9{float(item.get('total_paid', 0)):,.0f}"),
        ]
        for label, value in fields:
            row = ctk.CTkFrame(sf, fg_color=("#f8fafc", "#1e293b"), corner_radius=8)
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=label, width=160,
                font=ctk.CTkFont(size=12, weight="bold"), text_color="#64748b", anchor="w"
            ).pack(side="left", padx=12, pady=8)
            ctk.CTkLabel(row, text=str(value) if value else "—",
                font=ctk.CTkFont(size=12), anchor="w"
            ).pack(side="left", padx=4)

        ctk.CTkButton(win, text="Close", width=120, height=36,
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=win.destroy
        ).pack(pady=(0, 20))
