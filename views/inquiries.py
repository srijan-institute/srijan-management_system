import customtkinter as ctk
from tkinter import messagebox, ttk
from datetime import datetime

NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"
ORANGE     = "#f97316"
ORANGE_HOV = "#ea580c"

STATUS_COLORS = {
    "Pending":       ("#422006", "#fde047"), # Dark Yellow bg, Yellow fg
    "Follow Up":     ("#1e1b4b", "#93c5fd"), # Dark Blue bg, Light Blue fg
    "Joined":        ("#022c22", "#6ee7b7"), # Dark Green bg, Light Green fg
    "Not Interested":("#450a0a", "#fca5a5"), # Dark Red bg, Light Red fg
}

class InquiryDetailDialog(ctk.CTkToplevel):
    def __init__(self, parent, db, inquiry_data, on_done):
        super().__init__(parent)
        self.db = db
        self.inquiry = inquiry_data
        self.on_done = on_done

        self.title(f"Inquiry Details — {self.inquiry['name']}")
        self.geometry("450x550")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.configure(fg_color=NAVY)
        
        self._build_ui()

    def _build_ui(self):
        # ── Header ──
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=20, pady=(20, 10))
        
        ctk.CTkLabel(hdr, text=self.inquiry['name'], 
                     font=ctk.CTkFont(size=20, weight="bold"), text_color="white").pack(anchor="w")
        
        info = f"Phone: {self.inquiry['phone']}  |  Course: {self.inquiry['course']}"
        ctk.CTkLabel(hdr, text=info, font=ctk.CTkFont(size=12), text_color="#94a3b8").pack(anchor="w")
        
        if self.inquiry['address']:
            ctk.CTkLabel(hdr, text=f"Address: {self.inquiry['address']}", 
                         font=ctk.CTkFont(size=12), text_color="#94a3b8", wraplength=400).pack(anchor="w")
        
        ctk.CTkFrame(self, height=1, fg_color="#334155").pack(fill="x", padx=20, pady=(10, 10))
        
        # ── Status Dropdown ──
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=20, pady=5)
        
        ctk.CTkLabel(body, text="Current Status", font=ctk.CTkFont(size=13, weight="bold"), text_color="white").pack(anchor="w", pady=(0, 5))
        
        self.var_status = ctk.StringVar(value=self.inquiry['status'] or "Pending")
        self.cmb_status = ctk.CTkComboBox(body, values=list(STATUS_COLORS.keys()),
                                          variable=self.var_status, height=36, corner_radius=8,
                                          font=ctk.CTkFont(size=13))
        self.cmb_status.pack(fill="x", pady=(0, 15))
        
        # ── Notes Textbox ──
        ctk.CTkLabel(body, text="Follow-up Notes / Calling Remarks", font=ctk.CTkFont(size=13, weight="bold"), text_color="white").pack(anchor="w", pady=(0, 5))
        
        self.txt_notes = ctk.CTkTextbox(body, height=180, corner_radius=8,
                                        border_width=1, border_color="#334155",
                                        font=ctk.CTkFont(size=13))
        self.txt_notes.pack(fill="both", expand=True, pady=(0, 15))
        
        # Insert existing notes if any
        if self.inquiry['notes']:
            self.txt_notes.insert("1.0", self.inquiry['notes'])
            
        # ── Action Buttons ──
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=(0, 20))
        
        ctk.CTkButton(btn_frame, text="Save Updates", height=38, corner_radius=8,
                      fg_color=ORANGE, hover_color=ORANGE_HOV,
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self._save).pack(side="right", padx=(10, 0))
                      
        ctk.CTkButton(btn_frame, text="Cancel", height=38, corner_radius=8,
                      fg_color="transparent", border_width=1, border_color="#334155",
                      hover_color="#1e293b", text_color="#94a3b8",
                      font=ctk.CTkFont(size=14),
                      command=self.destroy).pack(side="right")

    def _save(self):
        new_status = self.var_status.get()
        new_notes = self.txt_notes.get("1.0", "end-1c").strip()
        
        try:
            self.db.update_inquiry(self.inquiry['id'], new_status, new_notes)
            messagebox.showinfo("Success", "Inquiry updated successfully.", parent=self)
            self.destroy()
            self.on_done()
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)


class InquiriesView(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self._all_inquiries = []
        self._build_ui()
        self.after(200, self.refresh)

    def _build_ui(self):
        # Top Header
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=30, pady=(22, 10))
        
        ctk.CTkLabel(hdr, text="Inquiry Management",
                     font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
                     text_color="white").pack(anchor="w")
        ctk.CTkLabel(hdr, text="Log new walk-ins and track calling status without affecting student records.",
                     font=ctk.CTkFont(size=13), text_color="#64748b").pack(anchor="w")
                     
        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(fill="x", padx=30, pady=(6, 16))

        # Main Content Split
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        
        main.columnconfigure(0, weight=1) # Form panel (narrow)
        main.columnconfigure(1, weight=3) # List panel (wide)
        main.rowconfigure(0, weight=1)
        
        # ── Left: Add Inquiry Form ──
        form_panel = ctk.CTkFrame(main, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=12,
                                  border_width=1, border_color=("#e2e8f0", "#334155"))
        form_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self._build_form(form_panel)
        
        # ── Right: Inquiries List ──
        list_panel = ctk.CTkFrame(main, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=12,
                                  border_width=1, border_color=("#e2e8f0", "#334155"))
        list_panel.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        self._build_list(list_panel)

    def _build_form(self, parent):
        ctk.CTkLabel(parent, text="📝 Log New Inquiry", 
                     font=ctk.CTkFont(size=16, weight="bold"), text_color="white").pack(pady=(20, 20), padx=20, anchor="w")
                     
        fields_frame = ctk.CTkFrame(parent, fg_color="transparent")
        fields_frame.pack(fill="both", expand=True, padx=20)
        
        # Name
        ctk.CTkLabel(fields_frame, text="Student Name *", font=ctk.CTkFont(size=12, weight="bold"), text_color="#cbd5e1").pack(anchor="w", pady=(0, 2))
        self.ent_name = ctk.CTkEntry(fields_frame, height=36, corner_radius=8, font=ctk.CTkFont(size=13))
        self.ent_name.pack(fill="x", pady=(0, 15))
        
        # Phone
        ctk.CTkLabel(fields_frame, text="Phone Number *", font=ctk.CTkFont(size=12, weight="bold"), text_color="#cbd5e1").pack(anchor="w", pady=(0, 2))
        self.ent_phone = ctk.CTkEntry(fields_frame, height=36, corner_radius=8, font=ctk.CTkFont(size=13))
        self.ent_phone.pack(fill="x", pady=(0, 15))
        
        # Course
        ctk.CTkLabel(fields_frame, text="Course Interested In *", font=ctk.CTkFont(size=12, weight="bold"), text_color="#cbd5e1").pack(anchor="w", pady=(0, 2))
        self.ent_course = ctk.CTkComboBox(fields_frame, values=["NEET", "JEE", "12th", "11th", "10th", "9th", "8th", "7th", "6th"], height=36, corner_radius=8, font=ctk.CTkFont(size=13))
        self.ent_course.pack(fill="x", pady=(0, 15))
        
        # Address
        ctk.CTkLabel(fields_frame, text="Address (Optional)", font=ctk.CTkFont(size=12, weight="bold"), text_color="#cbd5e1").pack(anchor="w", pady=(0, 2))
        self.ent_address = ctk.CTkEntry(fields_frame, height=36, corner_radius=8, font=ctk.CTkFont(size=13))
        self.ent_address.pack(fill="x", pady=(0, 25))
        
        # Submit Btn
        ctk.CTkButton(fields_frame, text="Save Inquiry", height=42, corner_radius=8,
                      fg_color=ORANGE, hover_color=ORANGE_HOV,
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self._submit_inquiry).pack(fill="x")

    def _build_list(self, parent):
        # Toolbar inside list
        toolbar = ctk.CTkFrame(parent, fg_color="transparent")
        toolbar.pack(fill="x", padx=15, pady=15)
        
        ctk.CTkLabel(toolbar, text="Inquiry Directory", 
                     font=ctk.CTkFont(size=16, weight="bold"), text_color="white").pack(side="left")
                     
        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", lambda *_: self._apply_filter())
        ctk.CTkEntry(toolbar, textvariable=self.var_search, placeholder_text="🔍 Search Name or Phone...",
                     width=160, height=32, corner_radius=6, font=ctk.CTkFont(size=12)).pack(side="left", padx=(15, 5))

        self.var_filter = ctk.StringVar(value="All Statuses")
        filter_vals = ["All Statuses"] + list(STATUS_COLORS.keys())
        ctk.CTkOptionMenu(toolbar, values=filter_vals, variable=self.var_filter,
                          width=140, height=32, corner_radius=6, font=ctk.CTkFont(size=12),
                          fg_color=NAVY, button_color=ORANGE, button_hover_color=ORANGE_HOV,
                          command=lambda _: self._apply_filter()).pack(side="left", padx=5)

        ctk.CTkButton(toolbar, text="🔄 Refresh", width=80, height=32, corner_radius=6,
                      fg_color=NAVY, hover_color="#334155", text_color="white",
                      command=self.refresh).pack(side="right", padx=(4, 0))
        
        ctk.CTkButton(toolbar, text="🗑 Clear All", width=90, height=32, corner_radius=6,
                      fg_color="#7f1d1d", hover_color="#991b1b", text_color="white",
                      font=ctk.CTkFont(size=12, weight="bold"),
                      command=self._clear_all).pack(side="right", padx=(4, 0))
        
        ctk.CTkButton(toolbar, text="✖ Delete", width=80, height=32, corner_radius=6,
                      fg_color="#dc2626", hover_color="#b91c1c", text_color="white",
                      font=ctk.CTkFont(size=12, weight="bold"),
                      command=self._delete_selected).pack(side="right", padx=(4, 0))
        
        # Treeview
        tf = ctk.CTkFrame(parent, fg_color="transparent")
        tf.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        style = ttk.Style()
        try: style.theme_use("clam")
        except Exception: pass
        
        style.configure("Inq.Treeview", background=NAVY_LIGHT, foreground="#f8fafc",
                        rowheight=40, fieldbackground=NAVY_LIGHT, borderwidth=0, font=("Segoe UI", 11))
        style.configure("Inq.Treeview.Heading", background=NAVY, foreground="#cbd5e1",
                        relief="flat", font=("Segoe UI", 12, "bold"), padding=(6, 8))
        style.map("Inq.Treeview", background=[("selected", ORANGE)], foreground=[("selected", "white")])

        cols = ("id", "date", "name", "phone", "course", "status")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", style="Inq.Treeview", selectmode="browse")

        headers = [
            ("id", "ID", 50, "center"),
            ("date", "Date", 100, "center"),
            ("name", "Name", 180, "w"),
            ("phone", "Phone", 120, "w"),
            ("course", "Course", 150, "w"),
            ("status", "Status", 120, "center"),
        ]
        for col, text, width, anchor in headers:
            self.tree.heading(col, text=text, anchor=anchor)
            self.tree.column(col, width=width, anchor=anchor, stretch=True)

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        
        # Status Tag Colors
        for st, (bg, fg) in STATUS_COLORS.items():
            self.tree.tag_configure(st, background=bg, foreground=fg)
            
        self.tree.bind("<Double-1>", self._on_double_click)

    # ── Actions ──

    def _submit_inquiry(self):
        name = self.ent_name.get().strip()
        phone = self.ent_phone.get().strip()
        course = self.ent_course.get().strip()
        address = self.ent_address.get().strip()
        
        if not name or not phone or not course:
            messagebox.showwarning("Incomplete", "Please fill Name, Phone, and Course.", parent=self)
            return
            
        try:
            # Get current academic year from root window
            try:
                academic_year = self.winfo_toplevel()._current_academic_year
            except Exception:
                academic_year = ""
            self.db.add_inquiry(name, phone, address, course, academic_year)
            # Clear form
            self.ent_name.delete(0, "end")
            self.ent_phone.delete(0, "end")
            self.ent_course.set("NEET")
            self.ent_address.delete(0, "end")
            self.ent_name.focus()
            
            self.refresh()
        except Exception as e:
            messagebox.showerror("Error", str(e), parent=self)

    def refresh(self):
        try:
            try:
                academic_year = self.winfo_toplevel()._current_academic_year
            except Exception:
                academic_year = ""
            self._all_inquiries = self.db.get_all_inquiries(academic_year)
            self._apply_filter()
        except Exception as e:
            print(f"[Inquiries] fetch error: {e}")

    def _apply_filter(self):
        self.tree.delete(*self.tree.get_children())
        q = self.var_search.get().strip().lower()
        filt = self.var_filter.get()
        
        for r in self._all_inquiries:
            st = r['status'] or "Pending"
            
            # Apply Filter
            if filt != "All Statuses" and st != filt:
                continue
                
            # Apply Search
            if q:
                match = False
                if q in r['name'].lower(): match = True
                if q in r['phone'].lower(): match = True
                if r['course'] and q in r['course'].lower(): match = True
                if not match:
                    continue

            dt = ""
            if r['created_at']:
                if isinstance(r['created_at'], str):
                    dt = r['created_at'][:10]
                else:
                    dt = r['created_at'].strftime("%Y-%m-%d")
                    
            self.tree.insert("", "end", iid=r['id'], values=(
                f"#{str(r['id'])[:8]}",
                dt,
                r['name'],
                r['phone'],
                r['course'],
                st
            ), tags=(st,))

    def _on_double_click(self, event):
        sel = self.tree.selection()
        if not sel: return
        iid = sel[0]
        
        row_data = next((r for r in self._all_inquiries if r['id'] == iid), None)
        if not row_data: return
        
        InquiryDetailDialog(self, self.db, row_data, on_done=self.refresh)

    def _delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("No Selection", "Please select an inquiry to delete.", parent=self)
            return
        iid = sel[0]
        row_data = next((r for r in self._all_inquiries if r['id'] == iid), None)
        if not row_data:
            return
        confirm = messagebox.askyesno(
            "Delete Inquiry",
            f"Delete inquiry for '{row_data['name']}'?\nThis cannot be undone.",
            parent=self
        )
        if confirm:
            try:
                self.db.delete_inquiry(iid)
                self.refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=self)

    def _clear_all(self):
        try:
            academic_year = self.winfo_toplevel()._current_academic_year
        except Exception:
            academic_year = ""
        
        year_label = f" for {academic_year}" if academic_year else ""
        count = len(self._all_inquiries)
        if count == 0:
            messagebox.showinfo("Clear All", f"No inquiries to clear{year_label}.", parent=self)
            return
        
        confirm = messagebox.askyesno(
            "Clear All Inquiries",
            f"This will permanently delete ALL {count} inquiries{year_label}.\nAre you sure?",
            parent=self
        )
        if confirm:
            try:
                self.db.clear_all_inquiries(academic_year)
                self.refresh()
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=self)

