import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime, date
from tkcalendar import DateEntry

ORANGE = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY = "#0f172a"
NAVY_LIGHT = "#1e293b"

class StaffManagementView(ctk.CTkFrame):
    def __init__(self, master, db):
        super().__init__(master, fg_color="transparent")
        self.db = db
        self.all_staff = []
        self._active_scroll_canvas = None  # tracks which canvas gets mousewheel
        self._build_ui()
        self.after(200, self._load_data)
        # Bind mousewheel on the real Tk root after widget is ready
        self.after(50, self._setup_scroll)

    def _setup_scroll(self):
        """Bind a single global scroll dispatcher on the Tk root window."""
        try:
            self.winfo_toplevel().bind("<MouseWheel>", self._dispatch_scroll, add="+")
        except Exception:
            pass

    def _dispatch_scroll(self, e):
        """Scroll only the canvas the mouse is physically over."""
        for attr in ('_tbl_canvas', '_ph_canvas'):
            canvas = getattr(self, attr, None)
            if canvas is None:
                continue
            try:
                cx, cy = canvas.winfo_rootx(), canvas.winfo_rooty()
                cw, ch = canvas.winfo_width(), canvas.winfo_height()
                if cx <= e.x_root <= cx + cw and cy <= e.y_root <= cy + ch:
                    bbox = canvas.bbox("all")
                    # Sirf tabhi scroll karo jab content canvas se bada ho (jabtak list se bahar student ni jate scroll mat kra)
                    if bbox and bbox[3] > ch:
                        canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
                    return
            except Exception:
                pass



    def _build_ui(self):
        # ── Header ──
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=30, pady=(30, 10))
        
        ctk.CTkLabel(hdr, text="👥 Staff Management", font=ctk.CTkFont(size=28, weight="bold"), text_color=ORANGE).pack(side="left")
        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(fill="x", padx=30, pady=(0, 20))

        # ── Tabs ──
        self.tab_dir = ctk.CTkFrame(self, fg_color="transparent")
        self.tab_payroll = ctk.CTkFrame(self, fg_color="transparent")
        
        self.tab_var = ctk.StringVar(value="Staff Directory")
        self.seg_btn = ctk.CTkSegmentedButton(
            self, values=["Staff Directory", "Staff Payroll"], 
            variable=self.tab_var, command=self._switch_tab,
            selected_color=ORANGE, selected_hover_color=ORANGE_HOV
        )
        self.seg_btn.pack(fill="x", padx=30, pady=(0, 10))
        
        self._build_directory_tab()
        self._build_payroll_tab()
        
        self._switch_tab("Staff Directory")

    def _switch_tab(self, tab_name):
        self.tab_dir.pack_forget()
        self.tab_payroll.pack_forget()
        
        if tab_name == "Staff Directory":
            self.tab_dir.pack(fill="both", expand=True, padx=30, pady=10)
        else:
            self.tab_payroll.pack(fill="both", expand=True, padx=30, pady=10)

    # ------------------------------------------------------------------ #
    #  TAB 1: Staff Directory & Registration                               #
    # ------------------------------------------------------------------ #

    def _build_directory_tab(self):
        self.tab_dir.columnconfigure(0, weight=1)
        self.tab_dir.columnconfigure(1, weight=2)
        self.tab_dir.rowconfigure(0, weight=1)
        
        # Left Panel: Registration Form (Scrollable)
        reg_outer = ctk.CTkFrame(self.tab_dir, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=12)
        reg_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        
        ctk.CTkLabel(reg_outer, text="Register New Staff", font=ctk.CTkFont(size=18, weight="bold"), text_color=ORANGE).pack(pady=(20, 5))
        
        reg_f = ctk.CTkScrollableFrame(reg_outer, fg_color="transparent")
        reg_f.pack(fill="both", expand=True, padx=5)
        
        self.v_name = ctk.StringVar()
        self.v_phone = ctk.StringVar()
        self.v_address = ctk.StringVar()
        self.v_role = ctk.StringVar(value="Teacher")
        self.v_custom_role = ctk.StringVar()
        self.v_salary = ctk.StringVar(value="0")
        
        self._inp(reg_f, "Full Name *", self.v_name)
        self._inp(reg_f, "Phone Number *", self.v_phone)
        self._inp(reg_f, "Address", self.v_address)
        
        f_role = ctk.CTkFrame(reg_f, fg_color="transparent")
        f_role.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(f_role, text="Work Type", font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(0, 2))
        WORK_TYPES = ["Teacher", "Admin", "Receptionist", "Management", "Helper", "Cleaner", "Security", "Custom..."]
        self.opt_role = ctk.CTkOptionMenu(f_role, variable=self.v_role, values=WORK_TYPES, height=38, fg_color=("#f1f5f9", NAVY), button_color=ORANGE, button_hover_color=ORANGE_HOV, command=self._on_role_change)
        self.opt_role.pack(fill="x")
        self.custom_role_frame = ctk.CTkFrame(f_role, fg_color="transparent")
        ctk.CTkLabel(self.custom_role_frame, text="Enter Custom Role", font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(8, 2))
        ctk.CTkEntry(self.custom_role_frame, textvariable=self.v_custom_role, height=38, corner_radius=8, placeholder_text="e.g. Lab Assistant").pack(fill="x")
        
        self._inp(reg_f, "Base Salary (Monthly) ₹", self.v_salary)
        
        f_date = ctk.CTkFrame(reg_f, fg_color="transparent")
        f_date.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(f_date, text="Joining Date", font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(0, 2))
        
        dc = ctk.CTkFrame(f_date, fg_color="transparent", height=42)
        dc.pack(fill="x")
        dc.pack_propagate(False)
        self.de_join = DateEntry(
            dc, width=12, background=ORANGE, foreground="white", borderwidth=0,
            font=("Segoe UI", 12), date_pattern="yyyy-mm-dd", headersbackground=NAVY,
            selectbackground=ORANGE_HOV, normalbackground="#ffffff", normalforeground="#0f172a"
        )
        self.de_join.pack(fill="both", expand=True, pady=2)
        
        ctk.CTkButton(reg_f, text="➕ Add Staff Member", height=42, corner_radius=8, font=ctk.CTkFont(weight="bold"), fg_color=ORANGE, hover_color=ORANGE_HOV, command=self._register_staff).pack(fill="x", padx=20, pady=(30, 20))

        # Right Panel: Staff List
        list_f = ctk.CTkFrame(self.tab_dir, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=12)
        list_f.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        
        top = ctk.CTkFrame(list_f, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(15, 8))
        ctk.CTkLabel(top, text="Current Staff Members", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="↻ Refresh", width=100, fg_color=("#f1f5f9", NAVY), text_color=("#334155", "#cbd5e1"), hover_color=("#e2e8f0", "#334155"), command=self._load_data).pack(side="right")
        
        # Search bar
        self.v_dir_search = ctk.StringVar()
        self.v_dir_search.trace_add("write", lambda *_: self._render_staff_list())
        ctk.CTkEntry(list_f, textvariable=self.v_dir_search, placeholder_text="🔍  Search by name, role, status...", height=36, corner_radius=8, border_color=("#e2e8f0", "#475569")).pack(fill="x", padx=20, pady=(0, 8))
        
        # Status filter
        self.v_dir_status = ctk.StringVar(value="All")
        sf = ctk.CTkFrame(list_f, fg_color="transparent")
        sf.pack(fill="x", padx=20, pady=(0, 8))
        for lbl in ["All", "Active", "Fired"]:
            ctk.CTkRadioButton(sf, text=lbl, variable=self.v_dir_status, value=lbl, command=self._render_staff_list, fg_color=ORANGE, hover_color=ORANGE_HOV).pack(side="left", padx=(0, 12))
        
        # Canvas + dual scrollbars (header + rows scroll together horizontally)
        import tkinter as tk
        tbl_cont = tk.Frame(list_f, bg="#1e293b" if ctk.get_appearance_mode() == "Dark" else "#f8fafc")
        tbl_cont.pack(fill="both", expand=True, padx=20, pady=(4, 8))

        # Horizontal scrollbar at BOTTOM
        hbar = tk.Scrollbar(tbl_cont, orient="horizontal")
        hbar.pack(side="bottom", fill="x")

        # Canvas
        self._tbl_canvas = tk.Canvas(
            tbl_cont,
            bg="#1e293b" if ctk.get_appearance_mode() == "Dark" else "#f8fafc",
            highlightthickness=0, xscrollcommand=hbar.set
        )
        vbar = tk.Scrollbar(tbl_cont, orient="vertical", command=self._tbl_canvas.yview)
        self._tbl_canvas.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
        hbar.configure(command=self._tbl_canvas.xview)
        vbar.pack(side="right", fill="y")
        self._tbl_canvas.pack(side="left", fill="both", expand=True)

        # Inner frame: header row + data rows all inside canvas (scrolls together)
        self.staff_list_frame = tk.Frame(
            self._tbl_canvas,
            bg="#1e293b" if ctk.get_appearance_mode() == "Dark" else "#f8fafc"
        )
        self._tbl_canvas_window = self._tbl_canvas.create_window(
            (0, 0), window=self.staff_list_frame, anchor="nw"
        )

        # ── Sticky header row inside canvas ──
        COL_DEFS = [
            ("☐", 28), ("Staff ID", 95), ("Name", 120), ("Role", 95),
            ("Salary", 78), ("Joined", 88), ("Status", 68),
            ("Action", 82), ("Edit", 44), ("Fire", 44), ("Del", 50)
        ]
        is_dark_hdr = ctk.get_appearance_mode() == "Dark"
        hdr_row_inner = tk.Frame(self.staff_list_frame, bg="#c2410c", height=36)
        hdr_row_inner.pack(fill="x")
        hdr_row_inner.pack_propagate(False)
        for title, w in COL_DEFS:
            tk.Label(
                hdr_row_inner, text=title, width=w // 8, anchor="w",
                bg="#c2410c", fg="white",
                font=("Segoe UI", 9, "bold")
            ).pack(side="left", padx=4)

        self.staff_list_frame.bind(
            "<Configure>",
            lambda e: self._tbl_canvas.configure(scrollregion=self._tbl_canvas.bbox("all"))
        )
        self._tbl_canvas.bind(
            "<Configure>",
            lambda e: self._tbl_canvas.itemconfig(self._tbl_canvas_window, width=max(e.width, 950))
        )

        # Track selected staff checkboxes
        self._selected_staff_ids: dict = {}

        # "Delete Selected" action bar (shown below table when items selected)
        self._del_sel_bar = ctk.CTkFrame(list_f, fg_color="#450a0a", corner_radius=8)
        self._del_sel_btn = ctk.CTkButton(
            self._del_sel_bar,
            text="🗑  Delete Selected Staff",
            fg_color="#dc2626", hover_color="#b91c1c",
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._delete_selected_staff
        )
        self._del_sel_btn.pack(side="left", padx=12, pady=6)
        self._del_sel_count_lbl = ctk.CTkLabel(
            self._del_sel_bar, text="",
            font=ctk.CTkFont(size=12), text_color="#fca5a5"
        )
        self._del_sel_count_lbl.pack(side="left", padx=4)



    def _on_role_change(self, val):
        if val == "Custom...":
            self.custom_role_frame.pack(fill="x", pady=(4, 0))
        else:
            self.custom_role_frame.pack_forget()

    def _inp(self, parent, label, var):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(f, text=label, font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(0, 2))
        ctk.CTkEntry(f, textvariable=var, height=38, corner_radius=8, border_color=("#e2e8f0", "#475569")).pack(fill="x")

    def _register_staff(self):
        name = self.v_name.get().strip()
        phone = self.v_phone.get().strip()
        if not name or not phone:
            messagebox.showerror("Error", "Name and Phone are required.")
            return
        role = self.v_custom_role.get().strip() if self.v_role.get() == "Custom..." else self.v_role.get()
        if not role:
            messagebox.showerror("Error", "Please enter a custom role name.")
            return
        try:
            salary = float(self.v_salary.get() or 0)
            self.db.add_staff(
                name=name, phone=phone, address=self.v_address.get(),
                work_type=role, base_salary=salary,
                join_date=self.de_join.get_date().strftime("%Y-%m-%d")
            )
            messagebox.showinfo("Success", f"Staff '{name}' registered successfully!")
            self.v_name.set(""); self.v_phone.set(""); self.v_address.set(""); self.v_salary.set("0")
            self.v_custom_role.set("")
            self._load_data()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _load_data(self):
        try:
            self.all_staff = self.db.get_all_staff()
            # Backfill staff_id for any existing records missing it
            self._backfill_staff_ids()
            self._render_staff_list()

            # Refresh search suggestions if payroll tab is open
            if hasattr(self, '_on_pay_search_change'):
                self._on_pay_search_change()

            self._update_pay_calc()
            self._load_payroll_history()

        except Exception as e:
            print("Error loading staff data:", e)

    def _backfill_staff_ids(self):
        """Auto-assign SRJN-STF-XXX IDs to existing staff missing them."""
        try:
            conn = self.db.pool.get_connection()
            cur = conn.cursor()
            # Ensure column exists (MySQL-compatible check)
            cur.execute("""
                SELECT COUNT(*) FROM information_schema.columns
                WHERE table_schema = DATABASE()
                  AND table_name = 'staff_members'
                  AND column_name = 'staff_id'
            """)
            if cur.fetchone()[0] == 0:
                cur.execute("ALTER TABLE staff_members ADD COLUMN staff_id VARCHAR(20) UNIQUE")
            conn.commit()
            # Fill blanks
            cur.execute("SELECT id FROM staff_members WHERE staff_id IS NULL OR staff_id = ''")
            rows = cur.fetchall()
            for (rid,) in rows:
                short_id = f"STF-{str(rid)[:6].upper()}"
                cur.execute("UPDATE staff_members SET staff_id = %s WHERE id = %s", (short_id, rid))
            if rows:
                conn.commit()
                # Reload
                self.all_staff = self.db.get_all_staff()
            cur.close()
            conn.close()
        except Exception as e:
            print("Backfill staff_id error:", e)


    def _render_staff_list(self, *args):
        import tkinter as tk
        for w in self.staff_list_frame.winfo_children():
            w.destroy()
        query = getattr(self, 'v_dir_search', None)
        query = query.get().strip().lower() if query else ""
        status_f = getattr(self, 'v_dir_status', None)
        status_f = status_f.get() if status_f else "All"

        is_dark = ctk.get_appearance_mode() == "Dark"
        bg_row1 = "#1e293b" if is_dark else "#f8fafc"
        bg_row2 = "#0f172a" if is_dark else "#f1f5f9"
        fg_text = "white" if is_dark else "#0f172a"

        visible = []
        for s in self.all_staff:
            if status_f != "All" and s["status"] != status_f:
                continue
            if query and query not in s["name"].lower() and query not in s["work_type"].lower() and query not in s["status"].lower() and query not in s.get("staff_id", "").lower():
                continue
            visible.append(s)

        self._selected_staff_ids.clear()

        for i, s in enumerate(visible):
            bg = bg_row1 if i % 2 == 0 else bg_row2
            row = tk.Frame(self.staff_list_frame, bg=bg, height=38)
            row.pack(fill="x", pady=1)
            row.pack_propagate(False)

            # Checkbox column
            cb_var = tk.BooleanVar(value=False)
            def _on_cb_toggle(var=cb_var, sid=s['id'], sname=s['name']):
                if var.get():
                    self._selected_staff_ids[sid] = sname
                else:
                    self._selected_staff_ids.pop(sid, None)
                self._refresh_del_sel_bar()
            cb = tk.Checkbutton(row, variable=cb_var, command=_on_cb_toggle, bg=bg,
                                activebackground=bg, selectcolor="#450a0a",
                                relief="flat", cursor="hand2")
            cb.pack(side="left", padx=4)

            sid_lbl = s.get('staff_id')
            if not sid_lbl:
                sid_lbl = f"STF-{str(s['id'])[:6].upper()}"
            tk.Label(row, text=sid_lbl, width=12, anchor="w", bg=bg, fg="#f59e0b", font=("Segoe UI", 9, "bold")).pack(side="left", padx=4)
            tk.Label(row, text=s["name"], width=15, anchor="w", bg=bg, fg=fg_text, font=("Segoe UI", 10, "bold")).pack(side="left", padx=4)
            tk.Label(row, text=s["work_type"], width=12, anchor="w", bg=bg, fg=fg_text, font=("Segoe UI", 10)).pack(side="left", padx=4)
            tk.Label(row, text=f"\u20b9{float(s['base_salary']):,.0f}", width=9, anchor="w", bg=bg, fg=fg_text, font=("Segoe UI", 10)).pack(side="left", padx=4)
            tk.Label(row, text=str(s["join_date"]), width=11, anchor="w", bg=bg, fg=fg_text, font=("Segoe UI", 10)).pack(side="left", padx=4)

            sc = "#10b981" if s["status"] == "Active" else ("#f59e0b" if s["status"] == "Inactive" else "#ef4444")
            tk.Label(row, text=s["status"], width=9, anchor="w", bg=bg, fg=sc, font=("Segoe UI", 10, "bold")).pack(side="left", padx=4)

            if s["status"] == "Active":
                tk.Button(row, text="Deactivate", bg="#f59e0b", fg="white", relief="flat", font=("Segoe UI", 9), padx=5, pady=2, cursor="hand2", command=lambda sid=s['id']: self._update_status(sid, "Inactive")).pack(side="left", padx=3)
            elif s["status"] == "Inactive":
                tk.Button(row, text="Activate", bg="#10b981", fg="white", relief="flat", font=("Segoe UI", 9), padx=5, pady=2, cursor="hand2", command=lambda sid=s['id']: self._update_status(sid, "Active")).pack(side="left", padx=3)
            else:
                tk.Button(row, text="Rehire", bg="#10b981", fg="white", relief="flat", font=("Segoe UI", 9), padx=5, pady=2, cursor="hand2", command=lambda sid=s['id']: self._update_status(sid, "Active")).pack(side="left", padx=3)

            if s["status"] != "Fired":
                tk.Button(row, text="Fire", bg="#ef4444", fg="white", relief="flat", font=("Segoe UI", 9), padx=5, pady=2, cursor="hand2", command=lambda sid=s['id'], sn=s['name']: self._fire_staff(sid, sn)).pack(side="left", padx=3)

            tk.Button(row, text="Edit", bg="#3b82f6", fg="white", relief="flat", font=("Segoe UI", 9), padx=5, pady=2, cursor="hand2", command=lambda sid=s['id'], sn=s['name'], sal=s['base_salary']: self._edit_salary_prompt(sid, sn, sal)).pack(side="left", padx=3)

            tk.Button(row, text="\U0001f5d1 Del", bg="#7f1d1d", fg="#fca5a5", relief="flat", font=("Segoe UI", 9), padx=5, pady=2, cursor="hand2", command=lambda sid=s['id'], sn=s['name']: self._remove_staff(sid, sn)).pack(side="left", padx=3)

            # Double-click for history popup
            row.bind("<Double-Button-1>", lambda e, st=s: self._show_staff_history(st))
            for child in row.winfo_children():
                if isinstance(child, tk.Label):
                    child.bind("<Double-Button-1>", lambda e, st=s: self._show_staff_history(st))

        self.staff_list_frame.update_idletasks()
        if hasattr(self, '_tbl_canvas'):
            self._tbl_canvas.configure(scrollregion=self._tbl_canvas.bbox("all"))
            self._tbl_canvas.yview_moveto(0)

        self._refresh_del_sel_bar()

    def _refresh_del_sel_bar(self):
        """Show/hide the Delete Selected bar based on selection count."""
        count = len(self._selected_staff_ids)
        if count > 0:
            names_preview = ", ".join(list(self._selected_staff_ids.values())[:3])
            if count > 3:
                names_preview += f" +{count - 3} more"
            self._del_sel_count_lbl.configure(text=f"{count} selected: {names_preview}")
            self._del_sel_bar.pack(fill="x", padx=20, pady=(4, 8))
        else:
            self._del_sel_bar.pack_forget()

    def _delete_selected_staff(self):
        """Delete all selected staff members after confirmation."""
        if not self._selected_staff_ids:
            return
        count = len(self._selected_staff_ids)
        names = "\n".join(f"• {n}" for n in self._selected_staff_ids.values())
        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Permanently delete {count} staff member(s)?\n\n{names}\n\n"
            "This will also delete their payroll records. Cannot be undone.",
            icon="warning"
        )
        if not confirm:
            return
        errors = []
        for sid in list(self._selected_staff_ids.keys()):
            try:
                conn = self.db.pool.getconn()
                cur = conn.cursor()
                cur.execute("DELETE FROM staff_payroll WHERE staff_id = %s", (sid,))
                cur.execute("DELETE FROM staff_members WHERE id = %s", (sid,))
                conn.commit()
                cur.close()
                self.db.pool.putconn(conn)
            except Exception as e:
                errors.append(str(e))
        if errors:
            messagebox.showerror("Partial Error", f"Some deletions failed:\n" + "\n".join(errors))
        else:
            messagebox.showinfo("Done", f"✔ {count} staff member(s) deleted successfully.")
        self._selected_staff_ids.clear()
        self._load_data()

    def _edit_salary_prompt(self, staff_id, staff_name, current_salary):
        import tkinter.simpledialog as sd
        new_val = sd.askstring("Edit Salary", f"Enter new base salary for {staff_name}:", initialvalue=str(float(current_salary)))
        if new_val is not None:
            try:
                new_salary = float(new_val)
                if new_salary < 0:
                    raise ValueError("Salary cannot be negative.")
                self.db.update_staff_salary(staff_id, new_salary)
                self._load_data()
            except ValueError:
                messagebox.showerror("Invalid Input", "Please enter a valid numeric salary.")
            except Exception as e:
                messagebox.showerror("Error", str(e))

    def _show_staff_history(self, staff):
        """Double-click popup showing full payroll history for a staff member."""
        try:
            payrolls = self.db.get_staff_payrolls(staff_id=staff["id"])
        except Exception:
            payrolls = []

        popup = ctk.CTkToplevel(self)
        popup.title(f"History — {staff['name']}")
        popup.geometry("700x480")
        popup.grab_set()

        # Header
        hf = ctk.CTkFrame(popup, fg_color=ORANGE, corner_radius=0)
        hf.pack(fill="x")
        sid_display = staff.get('staff_id')
        if not sid_display:
            sid_display = f"STF-{str(staff['id'])[:6].upper()}"
        ctk.CTkLabel(hf, text=f"\U0001f464 {staff['name']}", font=ctk.CTkFont(size=20, weight="bold"), text_color="white").pack(side="left", padx=20, pady=12)
        ctk.CTkLabel(hf, text=sid_display, font=ctk.CTkFont(size=13), text_color="#fed7aa").pack(side="left", padx=10)
        ctk.CTkLabel(hf, text=f"{staff['work_type']}  |  \u20b9{float(staff['base_salary']):,.0f}/mo  |  {staff['status']}", font=ctk.CTkFont(size=12), text_color="#fef3c7").pack(side="right", padx=20)

        # Info strip
        inf = ctk.CTkFrame(popup, fg_color=("#f1f5f9", NAVY_LIGHT), corner_radius=0)
        inf.pack(fill="x")
        ctk.CTkLabel(inf, text=f"Phone: {staff.get('phone', '-')}   |   Address: {staff.get('address', '-')}   |   Joined: {staff.get('join_date', '-')}", font=ctk.CTkFont(size=11), text_color=("#475569", "#94a3b8")).pack(padx=20, pady=6)

        # Payroll table
        ctk.CTkLabel(popup, text="Payroll History", font=ctk.CTkFont(size=15, weight="bold"), text_color=ORANGE).pack(anchor="w", padx=20, pady=(12, 4))

        hdr_row = ctk.CTkFrame(popup, fg_color=ORANGE, height=34, corner_radius=6)
        hdr_row.pack(fill="x", padx=20)
        hdr_row.pack_propagate(False)
        for title, w in [("Date", 100), ("Period", 110), ("Days", 60), ("Base", 90), ("Incentive", 90), ("Advance", 80), ("Total", 110), ("Remarks", 100)]:
            ctk.CTkLabel(hdr_row, text=title, width=w, anchor="w", text_color="white", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=4)

        scroll_f = ctk.CTkScrollableFrame(popup, fg_color="transparent")
        scroll_f.pack(fill="both", expand=True, padx=20, pady=(4, 12))

        total_paid = 0
        for p in payrolls:
            r = ctk.CTkFrame(scroll_f, fg_color=("#f8fafc", "#0f172a"), corner_radius=4, height=32)
            r.pack(fill="x", pady=1)
            r.pack_propagate(False)
            ctk.CTkLabel(r, text=str(p["payment_date"]), width=100, anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(r, text=p["payment_period"], width=110, anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(r, text=str(p["days_worked"]), width=60, anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(r, text=f"\u20b9{float(p['base_amount']):,.0f}", width=90, anchor="w").pack(side="left", padx=4)
            ctk.CTkLabel(r, text=f"\u20b9{float(p['incentive']):,.0f}", width=90, anchor="w", text_color="#10b981").pack(side="left", padx=4)
            ctk.CTkLabel(r, text=f"-\u20b9{float(p['bonus']):,.0f}", width=80, anchor="w", text_color="#ef4444").pack(side="left", padx=4)
            ctk.CTkLabel(r, text=f"\u20b9{float(p['total_paid']):,.2f}", width=110, anchor="w", text_color=ORANGE, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=4)
            ctk.CTkLabel(r, text=p.get("remarks", "") or "", width=100, anchor="w", text_color=("#64748b", "#94a3b8")).pack(side="left", padx=4)
            total_paid += float(p["total_paid"])

        # Summary footer
        foot = ctk.CTkFrame(popup, fg_color=("#fff7ed", "#1c0a00"), corner_radius=0, border_width=1, border_color=ORANGE)
        foot.pack(fill="x", padx=20, pady=(0, 12))
        ctk.CTkLabel(foot, text=f"Total Payments: {len(payrolls)}   |   Total Paid: \u20b9{total_paid:,.2f}", font=ctk.CTkFont(size=13, weight="bold"), text_color=ORANGE).pack(pady=8)

    def _fire_staff(self, sid, name):
        if messagebox.askyesno("Confirm Fire", f"Mark '{name}' as Fired?"):
            self._update_status(sid, "Fired")
            
    def _update_status(self, sid, status):
        try:
            self.db.update_staff_status(sid, status)
            self._load_data()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _remove_staff(self, sid, name):
        if messagebox.askyesno("Confirm Delete", f"Permanently DELETE '{name}' and all their payroll records?\n\nThis CANNOT be undone!"):
            try:
                conn = self.db.pool.getconn()
                cur = conn.cursor()
                cur.execute("DELETE FROM staff_members WHERE id = %s", (sid,))
                conn.commit()
                cur.close()
                self.db.pool.putconn(conn)
                self._load_data()
            except Exception as e:
                messagebox.showerror("Error", str(e))


    # ------------------------------------------------------------------ #
    #  TAB 2: Payroll & Receipts                                           #
    # ------------------------------------------------------------------ #

    def _on_pay_search_change(self, *args):
        q = self.v_pay_search.get().strip().lower()
        for w in self.pay_suggest_frame.winfo_children():
            w.destroy()
            
        if not q:
            self.pay_suggest_frame.pack_forget()
            return
            
        active = [s for s in self.all_staff if s["status"] == "Active"]
        matches = [s for s in active if q in s["name"].lower() or q in s["work_type"].lower() or q in s.get("staff_id", "").lower()]
        
        if matches:
            self.pay_suggest_frame.pack(fill="x", pady=(2, 0))
            for s in matches[:6]:
                ctk.CTkButton(
                    self.pay_suggest_frame,
                    text=f"[{s.get('staff_id', 'ID')}] {s['name']} ({s['work_type']}) - \u20b9{float(s['base_salary']):,.0f}/mo",
                    anchor="w", height=32, fg_color="transparent",
                    text_color=("#0f172a", "white"), hover_color=("#f1f5f9", "#334155"),
                    command=lambda st=s: self._select_pay_staff(st)
                ).pack(fill="x", padx=4, pady=1)
        else:
            self.pay_suggest_frame.pack_forget()

    def _select_pay_staff(self, staff):
        self._selected_staff_id = staff["id"]
        self.v_pay_search.set(f"{staff['name']} ({staff['work_type']})")
        self.pay_suggest_frame.pack_forget()
        self._update_pay_calc()

    def _build_payroll_tab(self):
        self.tab_payroll.columnconfigure(0, weight=1)
        self.tab_payroll.columnconfigure(1, weight=2)
        self.tab_payroll.rowconfigure(0, weight=1)

        # Left Panel: Pay Form (Scrollable)
        pay_outer = ctk.CTkFrame(self.tab_payroll, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=12)
        pay_outer.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ctk.CTkLabel(pay_outer, text="Issue Payroll / Receipt", font=ctk.CTkFont(size=18, weight="bold"), text_color=ORANGE).pack(pady=(20, 5))
        pay_f = ctk.CTkScrollableFrame(pay_outer, fg_color="transparent")
        pay_f.pack(fill="both", expand=True, padx=5)

        self.v_pay_period = ctk.StringVar(value=datetime.now().strftime("%B %Y"))
        self.v_pay_days = ctk.StringVar(value="30")
        self.v_pay_inc = ctk.StringVar(value="0")
        self.v_pay_advance = ctk.StringVar(value="0")
        self.v_pay_remarks = ctk.StringVar()
        self._selected_staff_id = None
        self.opt_pay_staff = type('obj', (object,), {'configure': lambda self, **k: None})()

        f_s = ctk.CTkFrame(pay_f, fg_color="transparent")
        f_s.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(f_s, text="Search Staff *", font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(0, 2))
        self.v_pay_search = ctk.StringVar()
        self.ent_pay_search = ctk.CTkEntry(f_s, textvariable=self.v_pay_search, placeholder_text="Type staff name...", height=38, corner_radius=8, border_color=("#e2e8f0", "#475569"))
        self.ent_pay_search.pack(fill="x")
        self.pay_suggest_frame = ctk.CTkFrame(f_s, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=6, border_width=1, border_color=ORANGE)
        self.v_pay_search.trace_add("write", self._on_pay_search_change)


        self._inp(pay_f, "Payment Period (e.g. May 2026)", self.v_pay_period)
        
        f_grid = ctk.CTkFrame(pay_f, fg_color="transparent")
        f_grid.pack(fill="x", padx=20, pady=5)
        f_grid.columnconfigure((0,1,2), weight=1)
        
        self._g_inp(f_grid, "Days Worked", self.v_pay_days, 0)
        self._g_inp(f_grid, "Incentive ₹", self.v_pay_inc, 1)
        self._g_inp(f_grid, "Advance ₹", self.v_pay_advance, 2)
        
        self.v_pay_days.trace_add("write", lambda *_: self._update_pay_calc())
        self.v_pay_inc.trace_add("write", lambda *_: self._update_pay_calc())
        self.v_pay_advance.trace_add("write", lambda *_: self._update_pay_calc())
        
        self._inp(pay_f, "Remarks / Work Done", self.v_pay_remarks)
        
        # Summary Box
        sum_f = ctk.CTkFrame(pay_f, fg_color=("#f8fafc", "#020617"), corner_radius=8, border_width=1, border_color=ORANGE)
        sum_f.pack(fill="x", padx=20, pady=20)
        
        self.lbl_pay_calc = ctk.CTkLabel(sum_f, text="Base: ₹0 + Inc: ₹0 - Advance: ₹0", font=ctk.CTkFont(size=12), text_color="#64748b")
        self.lbl_pay_calc.pack(pady=(10, 0))
        self.lbl_pay_total = ctk.CTkLabel(sum_f, text="Total: ₹0", font=ctk.CTkFont(size=24, weight="bold"), text_color=ORANGE)
        self.lbl_pay_total.pack(pady=(0, 10))
        
        ctk.CTkButton(pay_f, text="💸 Record Payment", height=42, corner_radius=8, font=ctk.CTkFont(weight="bold"), fg_color=ORANGE, hover_color=ORANGE_HOV, command=self._issue_payroll).pack(fill="x", padx=20, pady=(0, 20))

        # Right Panel: Payroll History with dual scroll
        import tkinter as tk
        hist_f = ctk.CTkFrame(self.tab_payroll, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=12)
        hist_f.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        top = ctk.CTkFrame(hist_f, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(15, 8))
        ctk.CTkLabel(top, text="Payroll History", font=ctk.CTkFont(size=18, weight="bold")).pack(side="left")
        ctk.CTkButton(top, text="\u21bb Refresh", width=90, fg_color=("#f1f5f9", NAVY), text_color=("#334155", "#cbd5e1"), hover_color=("#e2e8f0", "#334155"), command=self._load_payroll_history).pack(side="right")

        # ── Sticky header (OUTSIDE canvas — never scrolls) ──
        hdr_bg = "#c2410c"
        ph_hdr = tk.Frame(hist_f, bg=hdr_bg, height=34)
        ph_hdr.pack(fill="x", padx=20)
        ph_hdr.pack_propagate(False)
        # col widths in chars — must match data rows in _load_payroll_history exactly
        for title, cw in [("Date", 12), ("Staff", 14), ("Period", 11), ("Base", 10), ("Extra", 9), ("Total", 13), ("\U0001f5a8", 4)]:
            tk.Label(ph_hdr, text=title, width=cw, anchor="w", bg=hdr_bg, fg="white",
                     font=("Segoe UI", 9, "bold")).pack(side="left", padx=4)

        # ── Canvas (only data rows scroll here) ──
        ph_cont = tk.Frame(hist_f, bg="#1e293b" if ctk.get_appearance_mode()=="Dark" else "#f8fafc")
        ph_cont.pack(fill="both", expand=True, padx=20, pady=(2, 20))
        self._ph_canvas = tk.Canvas(ph_cont, bg="#1e293b" if ctk.get_appearance_mode()=="Dark" else "#f8fafc", highlightthickness=0)
        ph_vbar = tk.Scrollbar(ph_cont, orient="vertical", command=self._ph_canvas.yview)
        ph_hbar = tk.Scrollbar(ph_cont, orient="horizontal", command=self._ph_canvas.xview)
        self._ph_canvas.configure(yscrollcommand=ph_vbar.set, xscrollcommand=ph_hbar.set)
        ph_vbar.pack(side="right", fill="y")
        ph_hbar.pack(side="bottom", fill="x")
        self._ph_canvas.pack(side="left", fill="both", expand=True)
        self.pay_list_frame = tk.Frame(self._ph_canvas, bg="#1e293b" if ctk.get_appearance_mode()=="Dark" else "#f8fafc")
        self._ph_win = self._ph_canvas.create_window((0, 0), window=self.pay_list_frame, anchor="nw")
        self.pay_list_frame.bind("<Configure>", lambda e: self._ph_canvas.configure(scrollregion=self._ph_canvas.bbox("all")))
        self._ph_canvas.bind("<Configure>", lambda e: self._ph_canvas.itemconfig(self._ph_win, width=max(e.width, 620)))




    def _g_inp(self, parent, label, var, col):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.grid(row=0, column=col, sticky="ew", padx=5)
        ctk.CTkLabel(f, text=label, font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(0, 2))
        ctk.CTkEntry(f, textvariable=var, height=38, corner_radius=8, border_color=("#e2e8f0", "#475569")).pack(fill="x")

    def _update_pay_calc(self, *args):
        sid = getattr(self, '_selected_staff_id', None)
        if not sid:
            self.lbl_pay_total.configure(text="Total: \u20b90")
            return
        try:
            staff = next((s for s in self.all_staff if s["id"] == sid), None)
            if not staff:
                self.lbl_pay_total.configure(text="Total: \u20b90")
                return
            base_sal = float(staff["base_salary"])
            days = int(self.v_pay_days.get() or 0)
            inc = float(self.v_pay_inc.get() or 0)
            advance = float(self.v_pay_advance.get() or 0)
            calc_base = (base_sal / 30.0) * days
            total = calc_base + inc - advance
            self.lbl_pay_calc.configure(text=f"Base (\u20b9{base_sal:,.0f}/mo): \u20b9{calc_base:,.1f} + Inc: \u20b9{inc:g} - Adv: \u20b9{advance:g}")
            self.lbl_pay_total.configure(text=f"Total: \u20b9{total:,.2f}")
        except Exception:
            self.lbl_pay_total.configure(text="Total: \u20b90")

    def _issue_payroll(self):
        sid = getattr(self, '_selected_staff_id', None)
        if not sid:
            messagebox.showerror("Error", "Please search and select a staff member first.")
            return
        try:
            staff = next((s for s in self.all_staff if s["id"] == sid), None)
            if not staff:
                messagebox.showerror("Error", "Selected staff not found.")
                return
            base_sal = float(staff["base_salary"])
            days = int(self.v_pay_days.get() or 0)
            inc = float(self.v_pay_inc.get() or 0)
            advance = float(self.v_pay_advance.get() or 0)
            calc_base = (base_sal / 30.0) * days
            total = calc_base + inc - advance
            ay = getattr(self.winfo_toplevel(), '_current_academic_year', '2026-2027')
            data = {
                "staff_id": sid, "academic_year": ay,
                "payment_period": self.v_pay_period.get(),
                "days_worked": days, "base_amount": calc_base,
                "incentive": inc, "bonus": advance, "total_paid": total,
                "payment_date": datetime.now().strftime("%Y-%m-%d"),
                "remarks": self.v_pay_remarks.get()
            }
            self.db.save_staff_payroll(data)
            if messagebox.askyesno("Success", f"Payment of \u20b9{total:,.2f} recorded for {staff['name']}.\n\nPrint receipt now?"):
                self._print_receipt(staff, data)
            self.v_pay_days.set("30"); self.v_pay_inc.set("0")
            self.v_pay_advance.set("0"); self.v_pay_remarks.set("")
            self._selected_staff_id = None
            self.v_pay_search.set("")
            self._load_payroll_history()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _print_receipt(self, staff, data):
        try:
            import os
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.units import cm
            from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                            Table, TableStyle, HRFlowable, Image)
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

            os.makedirs("staff_receipts", exist_ok=True)
            safe = str(data.get('payment_period', 'Period')).replace(' ','_').replace('/', '-')
            fname = f"staff_receipts/Receipt_{staff.get('staff_id', 'STF')}_{safe}.pdf"

            doc = SimpleDocTemplate(
                fname, pagesize=A4,
                leftMargin=1.2*cm, rightMargin=1.2*cm,
                topMargin=1.0*cm, bottomMargin=1.0*cm
            )

            # Colors
            NAVY       = colors.HexColor("#1e293b")
            PRIMARY    = colors.HexColor("#ea580c")
            TEXT_DARK  = colors.HexColor("#334155")
            TEXT_MUTED = colors.HexColor("#64748b")
            BORDER     = colors.HexColor("#e2e8f0")
            GREEN      = colors.HexColor("#059669")

            # Typography
            styles = getSampleStyleSheet()
            title_st = ParagraphStyle("title",  fontSize=26, fontName="Helvetica-Bold", textColor=NAVY,        alignment=TA_RIGHT)
            inst_nm  = ParagraphStyle("inst",   fontSize=11, fontName="Helvetica-Bold", textColor=NAVY,        spaceAfter=4)
            inst_sub = ParagraphStyle("isub",   fontSize=8,  fontName="Helvetica-Oblique", textColor=TEXT_MUTED)
            tagline_st = ParagraphStyle("tagline", fontSize=13, fontName="Helvetica-Bold", textColor=PRIMARY, alignment=TA_LEFT, spaceBefore=4, spaceAfter=8)
            lbl_st   = ParagraphStyle("lbl",    fontSize=9,  fontName="Helvetica-Bold", textColor=TEXT_MUTED,  spaceAfter=2)
            val_st   = ParagraphStyle("val",    fontSize=10, fontName="Helvetica",      textColor=TEXT_DARK,   spaceAfter=6)
            val_bold = ParagraphStyle("valb",   fontSize=10, fontName="Helvetica-Bold", textColor=TEXT_DARK,   spaceAfter=6)
            th_st    = ParagraphStyle("th",     fontSize=10, fontName="Helvetica-Bold", textColor=colors.white, alignment=TA_CENTER)
            tc_st    = ParagraphStyle("tc",     fontSize=10, fontName="Helvetica",      textColor=TEXT_DARK,   alignment=TA_CENTER)
            td_st    = ParagraphStyle("td",     fontSize=10, fontName="Helvetica",      textColor=TEXT_DARK,   alignment=TA_LEFT)

            story = []

            # 1. HEADER
            ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
            logo_path = os.path.join(ASSETS_DIR, "logo.png")
            inst_block = []
            if os.path.exists(logo_path):
                img = Image(logo_path, width=4*cm, height=4*cm, kind='proportional')
                img.hAlign = 'LEFT'
                inst_block.append(img)
            else:
                inst_block.append(Paragraph("SRIJAN INSTITUTE", inst_nm))
                inst_block.append(Paragraph("LEARN • GROW • SUCCEED",
                                            ParagraphStyle("tag", fontSize=10, fontName="Helvetica", textColor=PRIMARY)))

            hdr_tbl = Table([[inst_block, Paragraph("RECEIPT", title_st)]], colWidths=[9*cm, 9*cm])
            hdr_tbl.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
                ('ALIGN',  (1,0), (1,0),  'RIGHT'),
            ]))
            story.append(hdr_tbl)
            
            # HIGHLIGHTED COMPANY TAGLINE
            story.append(Paragraph("A UNIT OF SRJN EDUCATION PVT. LTD.", tagline_st))
            
            story.append(Spacer(1, 0.2*cm))
            story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY, spaceAfter=8))

            # 2. META
            inst_info = [
                Paragraph("<b>SRIJAN INSTITUTE</b>", inst_nm),
                Paragraph("Banaras Rd, near Jayka Hotel, Cseb Chowk", val_st),
                Paragraph("Ambikapur, Chhattisgarh — 497001", val_st),
                Paragraph("Phone: 098898 07321", val_st)
            ]

            inv_rows = [
                [Paragraph("Receipt No:",     lbl_st), Paragraph(f"PAY-{staff.get('staff_id', 'STF')}-{str(data.get('payment_period', '')).replace(' ', '')}", val_bold)],
                [Paragraph("Payment Date:",   lbl_st), Paragraph(str(data.get('payment_date', '-')), val_st)],
                [Paragraph("Payment Period:", lbl_st), Paragraph(str(data.get('payment_period', '-')), val_st)],
                [Paragraph("Academic Year:",  lbl_st), Paragraph(str(data.get('academic_year', '-')), val_st)],
            ]
            inv_tbl = Table(inv_rows, colWidths=[3.2*cm, 4.8*cm])
            inv_tbl.setStyle(TableStyle([
                ('ALIGN',  (0,0), (-1,-1), 'LEFT'),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ]))
            meta_tbl = Table([[inst_info, inv_tbl]], colWidths=[10*cm, 8*cm])
            meta_tbl.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP')]))
            story.append(meta_tbl)
            story.append(Spacer(1, 0.4*cm))

            # 3. STAFF INFO
            def _block(title, lines):
                b = [
                    Paragraph(title, ParagraphStyle("bh", fontSize=11, fontName="Helvetica-Bold", textColor=NAVY, spaceAfter=6)),
                    HRFlowable(width="100%", thickness=1, color=BORDER, spaceAfter=8)
                ]
                for L in lines:
                    b.append(Paragraph(L, val_st))
                return b

            staff_lines = [
                f"<b>{staff.get('name', 'N/A')}</b>",
                f"Staff ID: {staff.get('staff_id', 'N/A')}",
                f"Role/Work Type: {staff.get('work_type', 'N/A')}",
                f"Phone: {staff.get('phone', 'N/A')}",
                f"Address: {staff.get('address', 'N/A')}",
            ]
            staff_tbl = Table([[_block("ISSUED TO", staff_lines), ""]], colWidths=[9*cm, 9*cm])
            story.append(staff_tbl)
            story.append(Spacer(1, 0.4*cm))

            base_amt  = float(data.get('base_amount', 0))
            inc_amt   = float(data.get('incentive', 0))
            advance_amt = float(data.get('bonus', 0))
            total_amt = float(data.get('total_paid', 0))
            remarks   = data.get('remarks', '')

            item_data = [
                [Paragraph("EARNINGS", th_st), Paragraph("DAYS", th_st), Paragraph("AMOUNT (Rs.)", th_st)],
                [Paragraph(f"Base Salary (Rs. {float(staff.get('base_salary', 0) or 0):,.0f}/mo pro-rated)", td_st), Paragraph(str(data.get('days_worked', 30)), tc_st), Paragraph(f"{base_amt:,.2f}", tc_st)]
            ]
            if inc_amt > 0:
                item_data.append([Paragraph("Incentive", td_st), Paragraph("-", tc_st), Paragraph(f"{inc_amt:,.2f}", tc_st)])
            if advance_amt > 0:
                item_data.append([Paragraph("Advance Deduction", td_st), Paragraph("-", tc_st), Paragraph(f"-{advance_amt:,.2f}", tc_st)])

            item_tbl = Table(item_data, colWidths=[11.5*cm, 3*cm, 3.5*cm])
            item_tbl.setStyle(TableStyle([
                ('BACKGROUND',    (0,0), (-1,0), NAVY),
                ('ALIGN',         (0,0), (-1,0), 'CENTER'),
                ('VALIGN',        (0,0), (-1,-1), 'MIDDLE'),
                ('TOPPADDING',    (0,0), (-1,-1), 10),
                ('BOTTOMPADDING', (0,0), (-1,-1), 10),
                ('LINEBELOW',     (0,1), (-1,-1), 1, BORDER),
            ]))
            story.append(item_tbl)
            story.append(Spacer(1, 0.2*cm))

            # 5. TOTALS & REMARKS
            def _tot_row(lbl, val, bold=False):
                c_lbl = NAVY if bold else TEXT_MUTED
                c_val = NAVY if bold else TEXT_DARK
                f_lbl = "Helvetica-Bold" if bold else "Helvetica"
                return [
                    Paragraph(lbl, ParagraphStyle("tl", fontSize=10, fontName=f_lbl, textColor=c_lbl)),
                    Paragraph(f"Rs. {val:,.2f}", ParagraphStyle("tv", fontSize=11 if bold else 10, fontName="Helvetica-Bold", textColor=c_val, alignment=TA_RIGHT))
                ]

            tot_data = [
                _tot_row("Total Earnings", total_amt, bold=True),
                _tot_row("Net Payable", total_amt, bold=True)
            ]
            tot_tbl = Table(tot_data, colWidths=[4*cm, 3.5*cm])
            tot_tbl.setStyle(TableStyle([
                ('ALIGN',         (0,0), (0,-1), 'LEFT'),
                ('ALIGN',         (1,0), (1,-1), 'RIGHT'),
                ('TOPPADDING',    (0,0), (-1,-1), 6),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('LINEABOVE',     (0,-1), (-1,-1), 2, NAVY),
            ]))

            remarks_block = []
            if remarks:
                remarks_block.append(Paragraph("<b>Remarks / Work Details:</b>", ParagraphStyle("n1", fontSize=10, fontName="Helvetica-Bold", textColor=NAVY, spaceAfter=4)))
                remarks_block.append(Paragraph(remarks, val_st))
            
            bottom = Table([[remarks_block, tot_tbl]], colWidths=[10.5*cm, 7.5*cm])
            bottom.setStyle(TableStyle([
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
                ('ALIGN',  (1,0), (1,0),  'RIGHT'),
            ]))
            story.append(bottom)
            story.append(Spacer(1, 0.6*cm))

            # 6. FOOTER
            story.append(HRFlowable(width="100%", thickness=1, color=BORDER, spaceAfter=8))
            story.append(Paragraph(
                "<b>✓ PAYMENT PROCESSED</b>",
                ParagraphStyle("st", fontSize=11, fontName="Helvetica-Bold", textColor=GREEN, alignment=TA_LEFT)
            ))
            story.append(Spacer(1, 0.4*cm))

            sig_tbl = Table([[
                Paragraph(
                    "This is a computer generated receipt.<br/>"
                    "<b>A UNIT OF SRJN EDUCATION PVT. LTD.</b>",
                    ParagraphStyle("ty", fontSize=9, fontName="Helvetica-Oblique", textColor=TEXT_MUTED)
                ),
                Paragraph(
                    "Authorized Signatory",
                    ParagraphStyle("sig", fontSize=10, fontName="Helvetica-Bold", textColor=NAVY, alignment=TA_RIGHT)
                )
            ]], colWidths=[9*cm, 9*cm])
            story.append(sig_tbl)

            doc.build(story)
            os.startfile(os.path.abspath(fname))
        except ImportError:
            import tkinter.messagebox as messagebox
            messagebox.showerror("Missing Library", "Please install reportlab:\npip install reportlab")
        except Exception as e:
            import tkinter.messagebox as messagebox
            messagebox.showerror("Receipt Error", str(e))

    def _load_payroll_history(self):
        try:
            import tkinter as tk
            ay = getattr(self.winfo_toplevel(), '_current_academic_year', '')
            payrolls = self.db.get_staff_payrolls(academic_year=ay)
            for w in self.pay_list_frame.winfo_children():
                w.destroy()

            is_dark = ctk.get_appearance_mode() == "Dark"
            bg1 = "#1e293b" if is_dark else "#f8fafc"
            bg2 = "#0f172a" if is_dark else "#f1f5f9"
            fg = "white" if is_dark else "#0f172a"

            # ─── Data rows only (header is sticky outside) ───
            for i, p in enumerate(payrolls):
                bg = bg1 if i % 2 == 0 else bg2
                row = tk.Frame(self.pay_list_frame, bg=bg, height=36)
                row.pack(fill="x", pady=1)
                row.pack_propagate(False)
                tk.Label(row, text=str(p["payment_date"]), width=12, anchor="w", bg=bg, fg=fg, font=("Segoe UI", 9)).pack(side="left", padx=4)
                tk.Label(row, text=p["staff_name"], width=14, anchor="w", bg=bg, fg=fg, font=("Segoe UI", 9, "bold")).pack(side="left", padx=4)
                tk.Label(row, text=p["payment_period"], width=11, anchor="w", bg=bg, fg=fg, font=("Segoe UI", 9)).pack(side="left", padx=4)
                tk.Label(row, text=f"\u20b9{float(p['base_amount']):,.0f}", width=10, anchor="w", bg=bg, fg=fg, font=("Segoe UI", 9)).pack(side="left", padx=4)
                extra = float(p["incentive"]) - float(p["bonus"])
                sign = "+" if extra >= 0 else ""
                tk.Label(row, text=f"{sign}\u20b9{extra:,.0f}", width=9, anchor="w", bg=bg, fg="#10b981" if extra >= 0 else "#ef4444", font=("Segoe UI", 9, "bold")).pack(side="left", padx=4)
                tk.Label(row, text=f"\u20b9{float(p['total_paid']):,.2f}", width=13, anchor="w", bg=bg, fg="#f97316", font=("Segoe UI", 9, "bold")).pack(side="left", padx=4)
                
                # Build full staff info — fetch from all_staff first, then fallback safely
                staff_info = next((s for s in self.all_staff if s["id"] == p["staff_id"]), None)
                if staff_info is None:
                    # Fallback: reconstruct from payroll record itself
                    staff_info = {
                        "id":          p["staff_id"],
                        "name":        p["staff_name"],
                        "work_type":   p.get("work_type", "—"),
                        "phone":       "—",
                        "address":     "—",
                        "base_salary": float(p.get("base_amount", 0)),
                        "staff_id":    f"SRJN-STF-{p['staff_id']:03d}",
                        "join_date":   "—",
                        "status":      "—",
                    }
                def _do_print(s=staff_info, d=dict(p)):
                    try:
                        self._print_receipt(s, d)
                    except Exception as ex:
                        messagebox.showerror("Receipt Error", str(ex))
                tk.Button(row, text="\U0001f5a8", bg="#1e40af", fg="white", relief="flat",
                          font=("Segoe UI", 10), padx=4, pady=0, cursor="hand2",
                          command=_do_print).pack(side="left", padx=3)

            self.pay_list_frame.update_idletasks()
            if hasattr(self, '_ph_canvas'):
                self._ph_canvas.configure(scrollregion=self._ph_canvas.bbox("all"))
                self._ph_canvas.yview_moveto(0)
        except Exception as e:
            print("Error loading payroll history:", e)



