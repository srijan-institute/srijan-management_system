"""
views/add_student.py
--------------------
Student registration form + inline installment manager — Srijan Institute.
"""

import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime, date
from utils.fee_calculator import INSTALLMENT_OPTIONS
from tkcalendar import DateEntry

# ── Institute Palette ──────────────────────────────────────────────────────
ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"


class AddStudentView(ctk.CTkFrame):
    COURSES = [
        "NEET", "JEE",
        "6th", "7th", "8th", "9th", "10th", "11th", "12th",
    ]
    
    COURSE_SUBJECTS = {
        "NEET": ["Physics", "Chemistry", "Biology", "English", "Mock Tests"],
        "JEE": ["Physics", "Chemistry", "Mathematics", "English", "Mock Tests"],
        "11th": ["Physics", "Chemistry", "Mathematics", "Biology", "Computer Science", "English", "Hindi"],
        "12th": ["Physics", "Chemistry", "Mathematics", "Biology", "Computer Science", "English", "Hindi"],
        "10th": ["Mathematics", "Science", "Social Science", "English", "Hindi"],
        "9th": ["Mathematics", "Science", "Social Science", "English", "Hindi"],
        "8th": ["Mathematics", "Science", "Social Science", "English"],
        "7th": ["Mathematics", "Science", "Social Science", "English"],
        "6th": ["Mathematics", "Science", "Social Science", "English"],
    }

    COURSE_TYPES = ["Annual Course", "Summer Course", "Crash Course", "Test Series"]
    COURSE_TYPE_MONTHS = {"Annual Course": 12, "Summer Course": 2, "Crash Course": 1, "Test Series": 3}
    GENDERS     = ["Male", "Female", "Other", "Not Specified"]
    CATEGORIES  = ["General", "OBC", "SC", "ST"]
    MEDIUMS     = ["Hindi", "English"]

    def __init__(self, parent, db, on_success=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db         = db
        self.on_success = on_success
        self._build_ui()

    # -- Build ---------------------------------------------------------- #

    def _build_ui(self):
        # -- Page Header --
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(12, 4))

        title_f = ctk.CTkFrame(header, fg_color="transparent")
        title_f.pack(side="left")
        ctk.CTkLabel(title_f, text="New Admission",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=26, weight="bold"),
        ).pack(anchor="w")
        ctk.CTkLabel(title_f,
            text="Enroll a new student — installments are managed separately",
            font=ctk.CTkFont(size=12), text_color="#64748b").pack(anchor="w")

        ctk.CTkFrame(self, height=1, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(
            fill="x", padx=30, pady=(6, 0))

        # ── Admission Form Frame ────────────────────────────────────────
        self.frame_admission = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_admission.pack(fill="both", expand=True)
        self._build_admission_form(self.frame_admission)
    def _build_admission_form(self, parent):
        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=30)

        card = ctk.CTkFrame(
            scroll, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=16,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        card.pack(fill="x", pady=5)
        inn = ctk.CTkFrame(card, fg_color="transparent")
        inn.pack(fill="both", expand=True, padx=30, pady=25)

        # ── Personal Info ────────────────────────────────────────────────
        self._selected_inquiry_id = None
        self._section(inn, "\uE77B  Personal Information")
        r1 = self._row(inn)
        
        name_frame = ctk.CTkFrame(r1, fg_color="transparent")
        name_frame.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self._label(name_frame, "Student Full Name *")
        self.var_search_name = ctk.StringVar()
        self.var_search_name.trace_add("write", self._on_name_type)
        self.ent_name = ctk.CTkEntry(
            name_frame, textvariable=self.var_search_name, placeholder_text="e.g. Aarav Sharma", 
            height=42, corner_radius=8, border_width=1, border_color=("#e2e8f0", "#334155")
        )
        self.ent_name.pack(fill="x")
        self.suggest_frame = ctk.CTkScrollableFrame(
            name_frame, fg_color=("#f1f5f9", "#0f172a"),
            border_width=1, border_color=("#e2e8f0", "#334155"),
            height=120, corner_radius=8
        )
        
        # Hide dropdown on focus out
        def _on_focus_out(e):
            self.after(150, lambda: self.suggest_frame.pack_forget() if str(self.focus_get()) not in [str(w) for w in self.suggest_frame.winfo_children()] else None)
        self.ent_name.bind("<FocusOut>", _on_focus_out)
        self.ent_father_name = self._entry(r1, 1, "Guardian Name *",     "e.g. Rajesh Sharma")

        r2 = self._row(inn)
        self.de_dob    = self._date_picker(r2, 0, "Date of Birth *")
        self.ent_phone = self._entry(r2, 1, "Student Phone", "e.g. 9876543210")

        r2p = self._row(inn)
        self.ent_parent_phone = self._entry(r2p, 0, "Parent Phone Number", "e.g. 9876543210")

        r2b = self._row(inn)
        self.var_gender   = ctk.StringVar(value=self.GENDERS[0])
        self.var_category = ctk.StringVar(value=self.CATEGORIES[0])
        self._dropdown(r2b, 0, "Gender", self.GENDERS, self.var_gender)
        self._dropdown(r2b, 1, "Category", self.CATEGORIES, self.var_category)
        
        # ── Advance Booking ──
        r2_adv = self._row(inn)
        adv_frame = ctk.CTkFrame(r2_adv, fg_color="transparent")
        adv_frame.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.var_advance = ctk.BooleanVar(value=False)
        self.sw_advance = ctk.CTkSwitch(
            adv_frame, text="Advance Seat Booking", variable=self.var_advance,
            font=ctk.CTkFont(size=13, weight="bold"), text_color=("#c2410c", "#fdba74"),
            command=self._toggle_advance
        )
        self.sw_advance.pack(anchor="w", pady=(10, 0))
        
        ay_frame = ctk.CTkFrame(r2_adv, fg_color="transparent")
        ay_frame.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self._label(ay_frame, "Target Academic Year")
        
        # Get global app academic year or generate some defaults
        from datetime import date as _d
        y = _d.today().year
        default_years = [f"{i}-{i+1}" for i in range(y, 2036)]
        
        # Try to fetch global academic year if app exists, otherwise default
        try:
            current_app_year = self.winfo_toplevel()._current_academic_year
            if current_app_year and current_app_year not in default_years:
                default_years.insert(0, current_app_year)
        except Exception:
            pass
            
        self.var_acad_year = ctk.StringVar(value=default_years[0])
        self.cmb_acad_year = ctk.CTkComboBox(
            ay_frame, values=default_years, variable=self.var_acad_year, height=42, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#334155")
        )
        self.cmb_acad_year.pack(fill="x")
        self.cmb_acad_year.configure(state="disabled") # Disabled by default unless advance booking is ON

        r2c = self._row(inn)
        self.var_course = ctk.StringVar(value=self.COURSES[0])
        self.var_medium = ctk.StringVar(value="English")
        
        # Course dropdown (chota karke side me Medium)
        self._dropdown(r2c, 0, "Course / Class *", self.COURSES, self.var_course)
        # Adjusting weights to make course chota and medium next to it if possible
        # Actually _dropdown uses grid(row, col). Let's put Medium in col 1 or 2.
        self._dropdown(r2c, 1, "Medium", self.MEDIUMS, self.var_medium)
        
        # ── Subjects Panel ──
        self.subj_frame = ctk.CTkFrame(inn, fg_color="transparent")
        self.subj_frame.pack(fill="x", pady=(10, 0))
        self.subj_vars = {} # Dictionary to store Checkbox variables
        
        # Monitor course changes to update subjects
        self.var_course.trace_add("write", self._update_subjects_ui)
        self._update_subjects_ui() # Trigger initial render

        # ── Address ──────────────────────────────────────────────────────
        self._section(inn, "\uE819  Address")
        ctk.CTkLabel(
            inn, text="Address *",
            font=ctk.CTkFont(size=12), text_color=("#64748b", "#94a3b8"), anchor="w",
        ).pack(fill="x")
        self.txt_address = ctk.CTkTextbox(
            inn, height=72, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        self.txt_address.pack(fill="x", pady=(4, 0))

        # ── Fee Structure Container ──────────────────────────────────────
        self.fee_container = ctk.CTkFrame(inn, fg_color="transparent")
        self.fee_container.pack(fill="x")
        
        self._section(self.fee_container, "\uE825  Fee Structure")
        r3 = self._row(self.fee_container)
        self.ent_fee       = self._entry(r3, 0, "Total Course Fee (₹) *", "e.g. 45000")
        self.var_ctype     = ctk.StringVar(value=self.COURSE_TYPES[0])
        self._dropdown(r3, 1, "Course Type *", self.COURSE_TYPES, self.var_ctype)

        r4 = self._row(self.fee_container)
        self.de_admission = self._date_picker(r4, 0, "Admission Date *")
        # Installment count removed — 1 default installment is auto-created.
        # User splits via Manage Installments tab.
        self.var_freq = ctk.StringVar(value="1")  # Always 1 installment at admission
        self.var_ctype.trace_add("write", self._update_preview)

        # ── Discount Row ──────────────────────────────────────────────────
        disc_row = ctk.CTkFrame(self.fee_container, fg_color=("#f0fdf4", "#052e16"),
            corner_radius=8, border_width=1, border_color=("#86efac", "#166534"))
        disc_row.pack(fill="x", pady=(8, 0))
        disc_inner = ctk.CTkFrame(disc_row, fg_color="transparent")
        disc_inner.pack(fill="x", padx=14, pady=8)
        disc_inner.columnconfigure(1, weight=1)

        self.var_disc_type = ctk.StringVar(value="Percentage (%)")
        self.opt_disc_type = ctk.CTkOptionMenu(
            disc_inner, values=["Percentage (%)", "Flat Amount (₹)"],
            variable=self.var_disc_type, width=140, height=34, corner_radius=8,
            fg_color=("#e6f4ea", "#064e3b"), button_color=("#86efac", "#059669"),
            button_hover_color=("#4ade80", "#10b981"), text_color=("#065f46", "#34d399"),
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._on_disc_type_change
        )
        self.opt_disc_type.grid(row=0, column=0, sticky="w", padx=(0, 10))
        
        self.ent_discount = ctk.CTkEntry(disc_inner, width=100, height=34, corner_radius=8,
            border_width=1, border_color=("#86efac", "#166534"),
            placeholder_text="0",
        )
        self.ent_discount.insert(0, "0")
        self.ent_discount.grid(row=0, column=1, sticky="w")
        self.lbl_disc_info = ctk.CTkLabel(disc_inner, text="",
            font=ctk.CTkFont(size=11), text_color=("#059669", "#34d399"))
        self.lbl_disc_info.grid(row=0, column=2, sticky="e", padx=(10, 0))
        ctk.CTkLabel(disc_inner,
            text="  ← Enter discount percentage or flat amount",
            font=ctk.CTkFont(size=10), text_color=("#64748b", "#6b7280"),
        ).grid(row=1, column=0, columnspan=3, sticky="w")

        # ── Fee Preview ──────────────────────────────────────────────────
        prev_frame = ctk.CTkFrame(
            self.fee_container, fg_color=("#fff7ed", "#431407"),
            corner_radius=8, border_width=1, border_color=("#fed7aa", "#7c2d12"),
        )
        prev_frame.pack(fill="x", pady=(12, 0))
        self.preview_inner = ctk.CTkFrame(prev_frame, fg_color="transparent")
        self.preview_inner.pack(fill="x", padx=14, pady=10)
        self.lbl_preview = ctk.CTkLabel(
            self.preview_inner, text="💡  Enter fee and select installments to see schedule",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12),
            text_color=(ORANGE, "#fdba74"), anchor="w",
        )
        self.lbl_preview.pack(fill="x")

        self.var_freq.trace_add("write", self._update_preview)
        self.ent_fee.bind("<KeyRelease>", lambda _: self._update_preview())
        self.de_admission.bind("<<DateEntrySelected>>", lambda _: self._update_preview())
        self.ent_discount.bind("<KeyRelease>", lambda _: self._update_preview())

        # Custom per-installment amount frame (appears dynamically)
        self.custom_inst_frame = ctk.CTkFrame(self.fee_container, fg_color="transparent")
        self.custom_inst_frame.pack(fill="x", pady=(4, 0))
        self._custom_inst_entries   = []  # list of CTkEntry (amount)
        self._custom_inst_entries   = []  # list of CTkEntry (amount)
        self._custom_inst_pay_modes = []  # list of StringVar (when to pay)

        # ── Advance Booking Container ────────────────────────────────────
        self.adv_booking_container = ctk.CTkFrame(inn, fg_color="transparent")
        # Hidden by default
        
        self._section(self.adv_booking_container, "\uE81C  Booking Details")
        rb = self._row(self.adv_booking_container)
        self.ent_booking_amt = self._entry(rb, 0, "Booking Amount (₹) *", "e.g. 5000")
        self.de_booking_date = self._date_picker(rb, 1, "Payment Date *")

        # ── Action Buttons ───────────────────────────────────────────────
        self.bf = ctk.CTkFrame(inn, fg_color="transparent")
        self.bf.pack(fill="x", pady=(18, 0))

        ctk.CTkButton(
            self.bf, text="✔  Register Student", height=46, corner_radius=10,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=14, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self._submit,
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            self.bf, text="Clear Form", height=46, corner_radius=10,
            fg_color="transparent", border_width=1,
            border_color=("#e2e8f0", "#3f3f46"),
            text_color=("#3f3f46", "#d4d4d8"),
            hover_color=("#f4f4f5", "#27272a"),
            command=self._clear,
        ).pack(side="left")

        # Status label
        self.lbl_status = ctk.CTkLabel(inn, text="", font=ctk.CTkFont(size=13), anchor="w")
        self.lbl_status.pack(fill="x", pady=(10, 0))

    # ── Helpers ────────────────────────────────────────────────────────── #

    def _toggle_advance(self):
        if self.var_advance.get():
            self.cmb_acad_year.configure(state="normal")
            self.fee_container.pack_forget()
            self.adv_booking_container.pack(fill="x", before=self.bf)
        else:
            self.cmb_acad_year.configure(state="disabled")
            self.adv_booking_container.pack_forget()
            self.fee_container.pack(fill="x", before=self.bf)

    def _section(self, p, text):
        parts = text.split("  ", 1)
        icon  = parts[0].strip()
        label = parts[1].strip() if len(parts) > 1 else icon
        f = ctk.CTkFrame(p, fg_color="transparent")
        f.pack(fill="x", pady=(10, 4))  # Reduced from (18, 6)
        ctk.CTkLabel(
            f, text=icon,
            font=ctk.CTkFont(family="Segoe Fluent Icons", size=16),
            text_color=ORANGE, anchor="w",
        ).pack(side="left")
        ctk.CTkLabel(
            f, text=label,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=14, weight="bold"),
            text_color=(ORANGE, "#fb923c"), anchor="w",
        ).pack(side="left", padx=(8, 0))
        ctk.CTkFrame(p, height=1, fg_color=("#e2e8f0", "#27272a")).pack(fill="x", pady=(0, 5))

    def _row(self, p):
        f = ctk.CTkFrame(p, fg_color="transparent")
        f.pack(fill="x", pady=3)  # Reduced from pady=6
        f.columnconfigure(0, weight=1)
        f.columnconfigure(1, weight=1)
        return f

    def _label(self, p, text):
        ctk.CTkLabel(
            p, text=text,
            font=ctk.CTkFont(size=12), text_color=("#64748b", "#94a3b8"), anchor="w",
        ).pack(anchor="w", pady=(0, 4))

    def _entry(self, row, col, label, placeholder) -> ctk.CTkEntry:
        f = ctk.CTkFrame(row, fg_color="transparent")
        f.grid(row=0, column=col, sticky="ew", padx=(0, 8) if col == 0 else (8, 0))
        self._label(f, label)
        e = ctk.CTkEntry(
            f, placeholder_text=placeholder, height=42, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        e.pack(fill="x")
        return e

    def _date_picker(self, row, col, label):
        f = ctk.CTkFrame(row, fg_color="transparent")
        f.grid(row=0, column=col, sticky="ew", padx=(0, 8) if col == 0 else (8, 0))
        self._label(f, label)
        container = ctk.CTkFrame(f, fg_color="transparent", height=42)
        container.pack(fill="x")
        container.pack_propagate(False)
        de = DateEntry(
            container, width=12,
            background=ORANGE, foreground="white", borderwidth=0,
            font=("Segoe UI", 12), date_pattern="yyyy-mm-dd",
            headersbackground=NAVY, headersforeground="white",
            selectbackground=ORANGE_HOV, normalbackground="#ffffff",
            normalforeground="#0f172a", bottombackground="#f8fafc",
            weekendbackground="#f8fafc", weekendforeground="#dc2626",
        )
        de.pack(fill="both", expand=True, pady=2)
        return de

    def _dropdown(self, row, col, label, values, var):
        f = ctk.CTkFrame(row, fg_color="transparent")
        f.grid(row=0, column=col, sticky="ew", padx=(0, 8) if col == 0 else (8, 0))
        self._label(f, label)
        ctk.CTkOptionMenu(
            f, values=values, variable=var, height=42, corner_radius=8,
            fg_color=("#f8fafc", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
        ).pack(fill="x")

    def _on_disc_type_change(self, new_type):
        try:
            total_fee = float(self.ent_fee.get().strip() or 0)
        except ValueError:
            total_fee = 0.0
            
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
            
        self._update_preview()

    def _update_preview(self, *_):
        for w in self.preview_inner.winfo_children():
            w.destroy()
        for w in self.custom_inst_frame.winfo_children():
            w.destroy()
        self._custom_inst_entries = []
        self._custom_inst_pay_modes = []

        try:
            fee = float(self.ent_fee.get().strip() or 0)
            adm = str(self.de_admission.get_date())

            # Discount
            is_pct = "Percentage" in getattr(self, "var_disc_type", ctk.StringVar(value="Percentage")).get()
            try:
                disc_val = float(self.ent_discount.get().strip() or 0)
            except (ValueError, AttributeError):
                disc_val = 0.0

            disc_amt = round(fee * disc_val / 100, 2) if is_pct else disc_val
            effective = round(max(0, fee - disc_amt), 2)

            # Update discount info label
            if disc_amt > 0:
                self.lbl_disc_info.configure(
                    text=f"Save ₹{disc_amt:,.2f}  →  Payable ₹{effective:,.2f}")
            else:
                self.lbl_disc_info.configure(text="No discount")

            disc_text = f"{disc_val:.1f}% off" if is_pct else f"₹{disc_val:,.0f} off"

            # Summary
            ctk.CTkLabel(self.preview_inner,
                text=f"💡  Fee ₹{fee:,.2f}  •  {disc_text}  •  Payable ₹{effective:,.2f}",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=(ORANGE, "#fdba74"), anchor="w",
            ).pack(fill="x")

            # Single installment info
            ctk.CTkLabel(self.preview_inner,
                text=f"     📅 #1 → {adm}  (1 default installment for full balance)",
                font=ctk.CTkFont(size=11),
                text_color=("#92400e", "#fcd34d"), anchor="w",
            ).pack(fill="x")

            ctk.CTkLabel(self.preview_inner,
                text="     💡 Split into multiple installments via Manage Installments tab",
                font=ctk.CTkFont(size=10),
                text_color=("#64748b", "#6b7280"), anchor="w",
            ).pack(fill="x", pady=(2, 0))

        except Exception:
            ctk.CTkLabel(self.preview_inner,
                text="💡  Enter fee to see preview",
                font=ctk.CTkFont(size=12),
                text_color=(ORANGE, "#fdba74"), anchor="w",
            ).pack(fill="x")

    # ── Logic ──────────────────────────────────────────────────────────── #

    def _submit(self):
        name         = self.ent_name.get().strip()
        father_name  = self.ent_father_name.get().strip()
        dob          = str(self.de_dob.get_date())
        address      = self.txt_address.get("1.0", "end").strip()
        course       = self.var_course.get()
        phone        = self.ent_phone.get().strip()
        parent_phone = self.ent_parent_phone.get().strip()
        gender       = self.var_gender.get()
        category     = self.var_category.get()
        medium       = self.var_medium.get()
        course_type  = self.var_ctype.get()

        # Gather checked subjects
        selected_subjects = [subj for subj, var in self.subj_vars.items() if var.get() == "on"]
        subjects_str = ", ".join(selected_subjects)

        is_advance = getattr(self, "var_advance", ctk.BooleanVar(value=False)).get()

        if is_advance:
            fee_str = self.ent_booking_amt.get().strip()
            adm_date = str(self.de_booking_date.get_date())
            freq = "1"
        else:
            fee_str  = self.ent_fee.get().strip()
            freq     = self.var_freq.get()
            adm_date = str(self.de_admission.get_date())

        dur = self.COURSE_TYPE_MONTHS.get(course_type, 12)

        if not all([name, father_name, dob, address, fee_str, adm_date]):
            self.lbl_status.configure(text="⚠  All required fields must be filled.", text_color="#dc2626")
            return
        try:
            fee = float(fee_str)
            if fee <= 0:
                raise ValueError
        except ValueError:
            self.lbl_status.configure(
                text="⚠  Fee must be a positive number.", text_color="#dc2626"
            )
            return

        try:
            try:
                disc_val = float(self.ent_discount.get().strip() or 0)
            except (ValueError, AttributeError):
                disc_val = 0.0
                
            is_pct = "Percentage" in getattr(self, "var_disc_type", ctk.StringVar(value="Percentage")).get()
            if is_pct:
                disc_amt = round(fee * (disc_val / 100), 2)
            else:
                disc_amt = disc_val
                
            effective = round(max(0, fee - disc_amt), 2)

            # Combine phone info — safely truncated to 58 chars
            phone_combined = phone
            if parent_phone:
                phone_combined = f"{phone} / P:{parent_phone}"
            phone_combined = phone_combined[:58]  # Guard against DB column limit
            
            is_advance = getattr(self, "var_advance", ctk.BooleanVar(value=False)).get()
            try:
                # If not advance, use global app year. If advance, use selected year.
                app_year = self.winfo_toplevel()._current_academic_year
                acad_year_val = self.var_acad_year.get() if is_advance else app_year
            except Exception:
                acad_year_val = self.var_acad_year.get()
                
            # If advance booking, total course fee can be 0 or the booking amount for now
            total_fee_db = fee if not is_advance else 0
                
            def _db_task():
                sid = self.db.add_student(name, father_name, dob, address, course,
                                          total_fee_db, dur, "1", adm_date, phone_combined,
                                          subjects_str, gender, category, course_type,
                                          academic_year=acad_year_val, is_advance_booking=is_advance,
                                          discount=disc_amt if not is_advance else 0.0,
                                          medium=medium)
                
                # Update inquiry status if linked
                if getattr(self, '_selected_inquiry_id', None):
                    try:
                        self.db.update_inquiry(self._selected_inquiry_id, 'Joined', 'Admitted via Admission form')
                        self._selected_inquiry_id = None
                    except Exception as e:
                        print(f"Failed to update inquiry status: {e}")
                
                if is_advance:
                    self.db.add_payment(sid, fee, adm_date, "Advance Booking")
                else:
                    # Create 1 default installment = full effective fee
                    self.db.add_single_installment(sid, 1, adm_date, effective)
                return sid

            def _on_success(sid):
                self.lbl_status.configure(
                    text=f"✔  Student registered! (ID: #{str(sid)[:8]})",
                    text_color="#059669",
                )
                self._clear()
                if not is_advance:
                    # Navigate to Installment Management page with this student
                    try:
                        app = self.winfo_toplevel()
                        self._last_registered_sid = sid
                        app.after(600, lambda: self._navigate_to_installments(sid))
                    except Exception:
                        pass
                if self.on_success:
                    self.on_success()
                    
            def _on_error(err):
                self.lbl_status.configure(text=f"✖  {err}", text_color="#dc2626")

            try:
                loader = self.winfo_toplevel().loader
                loader.start_task(
                    task_func=_db_task,
                    status_text="Registering Student...",
                    on_complete=_on_success,
                    on_error=_on_error,
                    min_duration=2.0
                )
            except AttributeError:
                # Fallback if loader is not available
                sid = _db_task()
                _on_success(sid)
                
        except Exception as e:
            self.lbl_status.configure(text=f"✖  {e}", text_color="#dc2626")

    def _clear(self):
        for e in (self.ent_name, self.ent_father_name, self.ent_phone,
                  self.ent_parent_phone, self.ent_fee):
            e.delete(0, "end")
        self.de_dob.set_date(date.today())
        self.de_admission.set_date(date.today())
        self.txt_address.delete("1.0", "end")
        for var in self.subj_vars.values():
            var.set("off")
        self.var_course.set(self.COURSES[0])
        self.var_ctype.set(self.COURSE_TYPES[0])
        self.var_gender.set(self.GENDERS[0])
        self.var_category.set(self.CATEGORIES[0])
        self.lbl_status.configure(text="")
        self._custom_inst_pay_modes = []
        self._selected_inquiry_id = None
        self._update_preview()
            
    def _update_subjects_ui(self, *args):
        # Clear existing subjects
        for widget in self.subj_frame.winfo_children():
            widget.destroy()
        self.subj_vars.clear()
        
        course = self.var_course.get()
        subjects = self.COURSE_SUBJECTS.get(course, [])
        
        if subjects:
            top_frame = ctk.CTkFrame(self.subj_frame, fg_color="transparent")
            top_frame.pack(fill="x", pady=(5, 5))
            
            ctk.CTkLabel(
                top_frame, text="\uE734  Select Applicable Subjects:",
                font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
                text_color=("#64748b", "#94a3b8")
            ).pack(side="left")
            
            def select_all_subjects():
                for var in self.subj_vars.values():
                    var.set("on")
            
            ctk.CTkButton(
                top_frame, text="Select All", width=80, height=24,
                corner_radius=6, fg_color=("#e2e8f0", "#1e293b"),
                text_color=("#0f172a", "#f8fafc"), hover_color=("#cbd5e1", "#334155"),
                font=ctk.CTkFont(size=11, weight="bold"),
                command=select_all_subjects
            ).pack(side="right", padx=(0, 10))
            
            chk_frame = ctk.CTkFrame(self.subj_frame, fg_color="transparent")
            chk_frame.pack(fill="x")
            
            col = 0
            row = 0
            for subj in subjects:
                var = ctk.StringVar(value="off")
                self.subj_vars[subj] = var
                chk = ctk.CTkCheckBox(
                    chk_frame, text=subj, variable=var, onvalue="on", offvalue="off",
                    font=ctk.CTkFont(size=12), fg_color=ORANGE, hover_color=ORANGE_HOV
                )
                chk.grid(row=row, column=col, padx=(0, 15), pady=5, sticky="w")
                col += 1
                if col > 3: # 4 columns
                    col = 0
                    row += 1

    def _navigate_to_installments(self, student_id):
        """Navigate to the standalone Installment Management page and pre-select the student."""
        try:
            app = self.winfo_toplevel()
            app._navigate("installment_mgmt")
            # Pre-select the student after navigation
            def _select_student():
                view = app._views.get("installment_mgmt")
                if view and hasattr(view, "select_student_by_id"):
                    view.select_student_by_id(student_id)
            app.after(800, _select_student)
        except Exception as e:
            print(f"[Redirect] {e}")

    def refresh(self):
        """Called when navigating to this page."""
        pass

    def _on_name_type(self, *args):
        if getattr(self, '_is_selecting', False):
            return
            
        if hasattr(self, '_search_timer'):
            self.after_cancel(self._search_timer)
            
        self._search_timer = self.after(300, self._do_search_inquiries)
        
    def _do_search_inquiries(self):
        query = self.var_search_name.get().strip()
        if not query:
            self.suggest_frame.pack_forget()
            return
            
        def _fetch_inquiries():
            try:
                try:
                    academic_year = self.winfo_toplevel()._current_academic_year
                except Exception:
                    academic_year = ""
                results = self.db.search_inquiries(query, academic_year)
                self.after(0, lambda: self._render_suggestions(results))
            except Exception:
                pass
                
        import threading
        threading.Thread(target=_fetch_inquiries, daemon=True).start()

    def _render_suggestions(self, results):
        for child in self.suggest_frame.winfo_children():
            child.destroy()
            
        if not results:
            self.suggest_frame.pack_forget()
            return
            
        self.suggest_frame.pack(fill="x", pady=(2, 0))
        self._search_results = results
        
        for s in results:
            btn_text = f"{s['name']} - {s['phone']} ({s['course']})"
            btn = ctk.CTkButton(
                self.suggest_frame, text=btn_text, anchor="w", font=ctk.CTkFont(size=13),
                fg_color="transparent", text_color=("#0f172a", "#f8fafc"),
                hover_color=("#e2e8f0", "#1e293b"), height=32, corner_radius=6,
                command=lambda iid=s['id']: self._select_inquiry(iid)
            )
            btn.pack(fill="x", padx=2, pady=1)


    def _select_inquiry(self, iid):
        inquiry = next(s for s in self._search_results if s['id'] == iid)
        self._selected_inquiry_id = inquiry['id']
        
        self._is_selecting = True
        self.var_search_name.set(inquiry['name'])
        self._is_selecting = False
        
        self.suggest_frame.pack_forget()
        
        self.ent_phone.delete(0, "end")
        self.ent_phone.insert(0, inquiry['phone'] or "")
        
        self.txt_address.delete("1.0", "end")
        self.txt_address.insert("1.0", inquiry['address'] or "")
        
        course = inquiry['course']
        if course in self.COURSES:
            self.var_course.set(course)
