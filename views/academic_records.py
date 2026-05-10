"""
views/academic_records.py
-------------------------
UI View to record and view student academic performance and exam marks.
"""

import customtkinter as ctk
from tkinter import messagebox
from datetime import date
from tkcalendar import DateEntry

ORANGE     = "#c2410c"
ORANGE_HOV = "#9a3412"
NAVY       = "#0f172a"
NAVY_LIGHT = "#1e293b"


class AcademicRecordsView(ctk.CTkFrame):
    def __init__(self, parent, db, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.db = db
        self._selected_student = None
        self._search_results = []
        self._is_selecting = False
        
        self.all_students = []
        self.filtered_students = []
        self.perf_current_page = 1
        self.perf_page_size = 20
        
        self._build_ui()
        self._load_students()

    def refresh(self):
        """Called automatically when the global academic year is changed."""
        self._load_students()
        
        # Reset current selection state if year changes
        self._selected_student = None
        self.var_search.set("")
        for w in self.suggest_frame.winfo_children():
            w.destroy()
        self.suggest_frame.pack_forget()
        
        if hasattr(self, 'subjects_frame'):
            for w in self.subjects_frame.winfo_children():
                w.destroy()
            ctk.CTkLabel(self.subjects_frame, text="Please select a student to load subjects.", text_color="#64748b").pack(pady=30)

    def _build_ui(self):
        # ── Page Header ──
        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=30, pady=(22, 6))
        ctk.CTkLabel(hdr, text="🎓  Academic Records",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
            text_color=(ORANGE, "#fb923c")
        ).pack(anchor="w")
        
        ctk.CTkFrame(self, height=2, fg_color=("#e2e8f0", NAVY_LIGHT)).pack(fill="x", padx=30, pady=(0, 20))

        # ── Tabs ──
        self.tab_record = ctk.CTkFrame(self, fg_color="transparent")
        self.tab_bulk   = ctk.CTkFrame(self, fg_color="transparent")
        self.tab_perf   = ctk.CTkFrame(self, fg_color="transparent")
        
        self.tab_var = ctk.StringVar(value="Record Marks")
        self.seg_btn = ctk.CTkSegmentedButton(
            self, values=["Record Marks", "Bulk Marks Entry", "Student Performance"], 
            variable=self.tab_var, command=self._switch_tab,
            selected_color=ORANGE, selected_hover_color=ORANGE_HOV
        )
        self.seg_btn.pack(fill="x", padx=30, pady=(0, 10))
        
        self._build_record_tab()
        self._build_bulk_tab()
        self._build_perf_tab()
        
        self._switch_tab("Record Marks")

    def _switch_tab(self, tab_name):
        self.tab_record.pack_forget()
        self.tab_bulk.pack_forget()
        self.tab_perf.pack_forget()
        
        if tab_name == "Record Marks":
            self.tab_record.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        elif tab_name == "Bulk Marks Entry":
            self.tab_bulk.pack(fill="both", expand=True, padx=30, pady=(0, 20))
        else:
            self.tab_perf.pack(fill="both", expand=True, padx=30, pady=(0, 20))

    def _build_record_tab(self):
        scroll = ctk.CTkScrollableFrame(self.tab_record, fg_color="transparent")
        scroll.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            scroll, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=16,
            border_width=1, border_color=("#e2e8f0", "#334155"),
        )
        card.pack(fill="x", pady=5)
        inn = ctk.CTkFrame(card, fg_color="transparent")
        inn.pack(fill="both", expand=True, padx=30, pady=25)

        # 1. Select Student
        ctk.CTkLabel(inn, text="Select Student", font=ctk.CTkFont(size=15, weight="bold"), text_color=(ORANGE, "#fb923c")).pack(anchor="w")
        ctk.CTkFrame(inn, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", pady=(5, 15))
        
        search_container = ctk.CTkFrame(inn, fg_color="transparent")
        search_container.pack(fill="x", pady=5)
        
        self.var_search = ctk.StringVar()
        self.var_search.trace_add("write", self._on_search_type)
        
        self.ent_search = ctk.CTkEntry(
            search_container, textvariable=self.var_search,
            placeholder_text="Start typing student name or ID...",
            height=42, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#334155"),
            font=ctk.CTkFont(size=14)
        )
        self.ent_search.pack(fill="x")

        # Suggestion dropdown — sits directly below the entry
        self.suggest_frame = ctk.CTkScrollableFrame(
            search_container, fg_color=("#ffffff", "#1e293b"),
            border_width=2, border_color=(ORANGE, "#c2410c"),
            height=160, corner_radius=8
        )
        # NOT packed yet — shown dynamically when user types

        # 2. Exam Details
        ctk.CTkLabel(inn, text="Exam Details", font=ctk.CTkFont(size=15, weight="bold"), text_color=(ORANGE, "#fb923c")).pack(anchor="w", pady=(20, 0))
        ctk.CTkFrame(inn, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", pady=(5, 15))

        r1 = ctk.CTkFrame(inn, fg_color="transparent")
        r1.pack(fill="x", pady=5)
        r1.grid_columnconfigure(0, weight=1)
        r1.grid_columnconfigure(1, weight=1)

        f_type = ctk.CTkFrame(r1, fg_color="transparent")
        f_type.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        ctk.CTkLabel(f_type, text="Exam Type *", font=ctk.CTkFont(size=12, weight="bold"), text_color=("#64748b", "#94a3b8")).pack(anchor="w", pady=(0, 4))
        self.cmb_exam_type = ctk.CTkComboBox(
            f_type, values=["Mock Test 1", "Mock Test 2", "Class Test", "Practice Test", "Pre-board 1", "Pre-board 2", "Final Exam"],
            height=38, corner_radius=8, border_color=("#e2e8f0", "#475569")
        )
        self.cmb_exam_type.pack(fill="x")

        f_date = ctk.CTkFrame(r1, fg_color="transparent")
        f_date.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        ctk.CTkLabel(f_date, text="Exam Date *", font=ctk.CTkFont(size=12, weight="bold"), text_color=("#64748b", "#94a3b8")).pack(anchor="w", pady=(0, 4))
        
        container = ctk.CTkFrame(f_date, fg_color="transparent", height=42)
        container.pack(fill="x")
        container.pack_propagate(False)
        
        self.de_date = DateEntry(
            container, width=12,
            background=ORANGE, foreground="white", borderwidth=0,
            font=("Segoe UI", 12), date_pattern="yyyy-mm-dd",
            headersbackground=NAVY, headersforeground="white",
            selectbackground=ORANGE_HOV, normalbackground="#ffffff",
            normalforeground="#0f172a", bottombackground="#f8fafc",
            weekendbackground="#f8fafc", weekendforeground="#dc2626",
        )
        self.de_date.pack(fill="both", expand=True, pady=2)

        # 3. Subjects & Marks
        ctk.CTkLabel(inn, text="Subject-wise Marks", font=ctk.CTkFont(size=15, weight="bold"), text_color=(ORANGE, "#fb923c")).pack(anchor="w", pady=(20, 0))
        ctk.CTkFrame(inn, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", pady=(5, 15))

        self.subjects_frame = ctk.CTkFrame(inn, fg_color="transparent")
        self.subjects_frame.pack(fill="x", pady=5)
        
        self.lbl_no_subjects = ctk.CTkLabel(self.subjects_frame, text="Please select a student to load subjects.", text_color="#64748b", font=ctk.CTkFont(slant="italic"))
        self.lbl_no_subjects.pack(pady=10)

        # 4. Save Button
        ctk.CTkButton(
            inn, text="💾  Save Marks", height=42, corner_radius=8,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=self._save_marks
        ).pack(anchor="e", pady=(30, 0))

    def _build_bulk_tab(self):
        # Master container for split layout
        split = ctk.CTkFrame(self.tab_bulk, fg_color="transparent")
        split.pack(fill="both", expand=True)

        # ── Side Panel (Exam Details) ──
        side_panel = ctk.CTkFrame(split, width=320, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=16, border_width=1, border_color=("#e2e8f0", "#334155"))
        side_panel.pack(side="left", fill="y", padx=(0, 20))
        side_panel.pack_propagate(False)

        inn_side = ctk.CTkFrame(side_panel, fg_color="transparent")
        inn_side.pack(fill="both", expand=True, padx=25, pady=25)

        ctk.CTkLabel(inn_side, text="Exam Details", font=ctk.CTkFont(size=18, weight="bold"), text_color=(ORANGE, "#fb923c")).pack(anchor="w")
        ctk.CTkFrame(inn_side, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", pady=(5, 20))

        # Exam Type
        ctk.CTkLabel(inn_side, text="Exam Type *", font=ctk.CTkFont(size=12, weight="bold"), text_color=("#64748b", "#94a3b8")).pack(anchor="w", pady=(0, 4))
        self.bulk_exam_type = ctk.CTkComboBox(
            inn_side, values=["Mock Test 1", "Mock Test 2", "Class Test", "Practice Test", "Pre-board 1", "Pre-board 2", "Final Exam"],
            height=38, corner_radius=8, border_color=("#e2e8f0", "#475569")
        )
        self.bulk_exam_type.pack(fill="x", pady=(0, 15))

        # Exam Date
        ctk.CTkLabel(inn_side, text="Exam Date *", font=ctk.CTkFont(size=12, weight="bold"), text_color=("#64748b", "#94a3b8")).pack(anchor="w", pady=(0, 4))
        date_container = ctk.CTkFrame(inn_side, fg_color="transparent", height=42)
        date_container.pack(fill="x", pady=(0, 15))
        date_container.pack_propagate(False)
        self.bulk_exam_date = DateEntry(
            date_container, width=12,
            background=ORANGE, foreground="white", borderwidth=0,
            font=("Segoe UI", 12), date_pattern="yyyy-mm-dd",
            headersbackground=NAVY, headersforeground="white",
            selectbackground=ORANGE_HOV, normalbackground="#ffffff",
            normalforeground="#0f172a", bottombackground="#f8fafc",
            weekendbackground="#f8fafc", weekendforeground="#dc2626",
        )
        self.bulk_exam_date.pack(fill="both", expand=True, pady=2)

        # Subject Selection
        ctk.CTkLabel(inn_side, text="Subject *", font=ctk.CTkFont(size=12, weight="bold"), text_color=("#64748b", "#94a3b8")).pack(anchor="w", pady=(0, 4))
        self.var_bulk_subject = ctk.StringVar(value="Select Subject")
        self.bulk_subject = ctk.CTkOptionMenu(
            inn_side, variable=self.var_bulk_subject, values=["Select Subject"],
            height=38, corner_radius=8, fg_color=("#f1f5f9", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV, text_color=("#334155", "white")
        )
        self.bulk_subject.pack(fill="x", pady=(0, 15))

        # Total Marks
        ctk.CTkLabel(inn_side, text="Total Marks *", font=ctk.CTkFont(size=12, weight="bold"), text_color=("#64748b", "#94a3b8")).pack(anchor="w", pady=(0, 4))
        self.bulk_total_marks = ctk.CTkEntry(
            inn_side, height=38, corner_radius=8, border_color=("#e2e8f0", "#475569")
        )
        self.bulk_total_marks.insert(0, "100")
        self.bulk_total_marks.pack(fill="x", pady=(0, 30))

        # Save Button
        ctk.CTkButton(
            inn_side, text="💾  Save All Marks", height=46, corner_radius=8,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#10b981", hover_color="#059669",
            command=self._save_bulk_marks
        ).pack(side="bottom", fill="x")

        # ── Main Panel (Student List) ──
        main_panel = ctk.CTkFrame(split, fg_color="transparent")
        main_panel.pack(side="left", fill="both", expand=True)

        toolbar = ctk.CTkFrame(main_panel, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 15))

        self.var_bulk_search = ctk.StringVar()
        self.var_bulk_search.trace_add("write", self._filter_bulk_students)
        
        ctk.CTkEntry(
            toolbar, textvariable=self.var_bulk_search,
            placeholder_text="Search student by name or ID...",
            height=38, corner_radius=8, width=250,
            border_color=("#e2e8f0", "#475569")
        ).pack(side="left", padx=(0, 10))

        ctk.CTkLabel(toolbar, text="Filter By Course:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(0, 10))
        self.var_bulk_course = ctk.StringVar(value="Select Course")
        self.bulk_course_opt = ctk.CTkOptionMenu(
            toolbar, variable=self.var_bulk_course, values=["Select Course"],
            height=38, corner_radius=8, fg_color=("#f1f5f9", NAVY),
            button_color=ORANGE, button_hover_color=ORANGE_HOV, text_color=("#334155", "white"),
            command=self._filter_bulk_students
        )
        self.bulk_course_opt.pack(side="left")

        # Table Header
        hdr = ctk.CTkFrame(main_panel, fg_color=ORANGE, height=40, corner_radius=6)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        cols = [("Mem. ID", 100), ("Student Name", 300), ("Marks Obtained", 150)]
        for title, w in cols:
            ctk.CTkLabel(hdr, text=title, font=ctk.CTkFont(size=12, weight="bold"), text_color="white", width=w, anchor="w").pack(side="left", padx=15)

        # Scrollable Students List
        self.bulk_list = ctk.CTkScrollableFrame(main_panel, fg_color="transparent")
        self.bulk_list.pack(fill="both", expand=True, pady=(5, 0))
        
        self.bulk_student_entries = []

    def _build_perf_tab(self):
        # Top toolbar
        toolbar = ctk.CTkFrame(self.tab_perf, fg_color="transparent")
        toolbar.pack(fill="x", pady=(0, 10))
        
        search_frame = ctk.CTkFrame(toolbar, fg_color="transparent")
        search_frame.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        self.var_perf_search = ctk.StringVar()
        self.var_perf_search.trace_add("write", self._filter_perf_students)
        
        ctk.CTkEntry(
            search_frame, textvariable=self.var_perf_search,
            placeholder_text="Search students by name, ID, or course...",
            height=38, corner_radius=8, border_color=("#e2e8f0", "#475569")
        ).pack(side="left", fill="x", expand=True)
        
        self.var_perf_course = ctk.StringVar(value="All Courses")
        self.opt_perf_course = ctk.CTkOptionMenu(
            search_frame, variable=self.var_perf_course,
            values=["All Courses"], height=38, corner_radius=8, width=150,
            fg_color=("#f1f5f9", NAVY), text_color=("#334155", "white"),
            button_color=ORANGE, button_hover_color=ORANGE_HOV,
            command=self._filter_perf_students
        )
        self.opt_perf_course.pack(side="left", padx=(10, 0))
        
        ctk.CTkButton(
            toolbar, text="↻ Refresh", width=100, height=38,
            fg_color=("#f1f5f9", NAVY), text_color=("#334155", "#cbd5e1"),
            hover_color=("#e2e8f0", "#334155"),
            command=self._load_students
        ).pack(side="right")

        # Table Headers
        hdr = ctk.CTkFrame(self.tab_perf, fg_color=ORANGE, height=40, corner_radius=6)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        cols = [
            ("Mem. ID", 90),
            ("Student Name", 220),
            ("Course", 160),
            ("Actions", 220)
        ]
        for title, w in cols:
            ctk.CTkLabel(hdr, text=title, font=ctk.CTkFont(size=12, weight="bold"), text_color="white", width=w, anchor="w").pack(side="left", padx=10)

        # Scrollable table list
        self.perf_list = ctk.CTkScrollableFrame(self.tab_perf, fg_color="transparent")
        self.perf_list.pack(fill="both", expand=True, pady=(5, 0))

        # Pagination Controls for perf tab
        pag_f = ctk.CTkFrame(self.tab_perf, fg_color="transparent", height=36)
        pag_f.pack(fill="x", pady=(4, 0))

        self.perf_btn_prev = ctk.CTkButton(pag_f, text="< Previous", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._perf_prev_page)
        self.perf_btn_prev.pack(side="left", padx=10)

        self.perf_lbl_page = ctk.CTkLabel(pag_f, text="Page 1 of 1",
            font=ctk.CTkFont(size=12, weight="bold"), text_color="#94a3b8")
        self.perf_lbl_page.pack(side="left", expand=True)

        self.perf_btn_next = ctk.CTkButton(pag_f, text="Next >", width=90, height=28,
            fg_color=("#e2e8f0", "#334155"), text_color=("#0f172a", "white"),
            hover_color=("#cbd5e1", "#475569"), command=self._perf_next_page)
        self.perf_btn_next.pack(side="right", padx=10)

    def _on_search_type(self, *args):
        if self._is_selecting: return
        query = self.var_search.get().strip()
        
        # Clear old suggestions
        for w in self.suggest_frame.winfo_children():
            w.destroy()
            
        if not query:
            self.suggest_frame.pack_forget()
            return
            
        try:
            academic_year = getattr(self.winfo_toplevel(), '_current_academic_year', '')
            results = self.db.search_students(query, academic_year_filter=academic_year)
            self._search_results = results
            
            if not results:
                self.suggest_frame.pack_forget()
                return
            
            # Show dropdown below entry
            self.suggest_frame.pack(fill="x", pady=(4, 0))
            self.suggest_frame.lift()
            
            for s in results[:8]:
                disp_id = s.get('member_id') or f"#{str(s['id'])[:8]}"
                text = f"  {disp_id}   {s['name']}   ({s['course']})"
                btn = ctk.CTkButton(
                    self.suggest_frame, text=text, anchor="w",
                    fg_color="transparent",
                    text_color=("#0f172a", "#f1f5f9"),
                    hover_color=("#fff7ed", "#7c2d12"),
                    height=36, corner_radius=6,
                    font=ctk.CTkFont(size=13),
                    command=lambda sid=s['id']: self._select_student(sid)
                )
                btn.pack(fill="x", padx=4, pady=1)
        except Exception as e:
            print("[Search Error]:", e)

    def _select_student(self, sid):
        try:
            student = next(s for s in self._search_results if s['id'] == sid)
            self._selected_student = student
            
            self._is_selecting = True
            disp_id = student.get('member_id') or f"#{str(student['id'])[:8]}"
            self.var_search.set(f"{disp_id} - {student['name']} ({student['course']})")
            self._is_selecting = False
            
            self.suggest_frame.pack_forget()
            
            # Load Subjects
            for w in self.subjects_frame.winfo_children():
                w.destroy()
                
            raw_subjects = student.get("subjects", "")
            if raw_subjects and raw_subjects != "N/A":
                sub_list = [s.strip() for s in raw_subjects.split(",") if s.strip()]
                self.subject_entries = []
                
                # Headers for subjects
                hdr_f = ctk.CTkFrame(self.subjects_frame, fg_color="transparent")
                hdr_f.pack(fill="x", pady=(0, 5))
                ctk.CTkLabel(hdr_f, text="Subject", width=200, anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
                ctk.CTkLabel(hdr_f, text="Marks Obtained", width=150, anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
                ctk.CTkLabel(hdr_f, text="Total Marks", width=150, anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
                
                for subj in sub_list:
                    row = ctk.CTkFrame(self.subjects_frame, fg_color="transparent")
                    row.pack(fill="x", pady=4)
                    
                    lbl = ctk.CTkLabel(row, text=subj, width=200, anchor="w")
                    lbl.pack(side="left", padx=5)
                    
                    ent_obt = ctk.CTkEntry(row, width=150, height=36, corner_radius=6, border_color=("#cbd5e1", "#475569"))
                    ent_obt.pack(side="left", padx=5)
                    
                    ent_tot = ctk.CTkEntry(row, width=150, height=36, corner_radius=6, border_color=("#cbd5e1", "#475569"))
                    ent_tot.insert(0, "100") # default total
                    ent_tot.pack(side="left", padx=5)
                    
                    self.subject_entries.append({
                        "subject": subj,
                        "obt": ent_obt,
                        "tot": ent_tot
                    })
            else:
                ctk.CTkLabel(self.subjects_frame, text="This student has no registered subjects.", text_color="#ef4444").pack(pady=10)
                
        except Exception as e:
            print("Selection error:", e)

    def _save_marks(self):
        if not self._selected_student:
            messagebox.showwarning("Warning", "Please select a student first.")
            return
            
        exam_type = self.cmb_exam_type.get().strip()
        if not exam_type:
            messagebox.showwarning("Warning", "Please enter an Exam Type.")
            return
            
        exam_date = str(self.de_date.get_date())
        
        if not hasattr(self, 'subject_entries') or not self.subject_entries:
            messagebox.showwarning("Warning", "No subjects available to save marks.")
            return
            
        marks_list = []
        for se in self.subject_entries:
            obt_val = se["obt"].get().strip()
            tot_val = se["tot"].get().strip()
            
            if not obt_val or not tot_val:
                continue # Skip empty fields
                
            try:
                obt = float(obt_val)
                tot = float(tot_val)
                if tot <= 0: raise ValueError
            except ValueError:
                messagebox.showerror("Error", f"Invalid marks for {se['subject']}. Must be numbers and total > 0.")
                return
                
            marks_list.append({
                "subject": se["subject"],
                "marks_obtained": obt,
                "total_marks": tot
            })
            
        if not marks_list:
            messagebox.showwarning("Warning", "Please enter marks for at least one subject.")
            return
            
        try:
            self.db.save_student_marks(self._selected_student["id"], exam_type, exam_date, marks_list)
            messagebox.showinfo("Success", "Marks saved successfully!")
            
            # Clear fields
            for se in self.subject_entries:
                se["obt"].delete(0, "end")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save marks: {e}")

    def _load_students(self):
        try:
            academic_year = getattr(self.winfo_toplevel(), '_current_academic_year', '')
            raw_students = self.db.get_all_students(academic_year_filter=academic_year)
            
            # Strictly filter out students not belonging to the selected academic year
            if academic_year:
                self.all_students = [s for s in raw_students if s.get('academic_year') == academic_year]
            else:
                self.all_students = raw_students
                
            # Sort by member_id ascending
            self.all_students.sort(key=lambda x: x.get('member_id') or str(x['id']))
            
            if hasattr(self, "opt_perf_course"):
                courses = sorted(list(set(s.get('course', '') for s in self.all_students if s.get('course'))))
                self.opt_perf_course.configure(values=["All Courses"] + courses)
                
            if hasattr(self, "bulk_course_opt"):
                try:
                    from views.add_student import AddStudentView
                    courses = AddStudentView.COURSES
                except ImportError:
                    courses = sorted(list(set(s.get('course', '') for s in self.all_students if s.get('course'))))
                self.bulk_course_opt.configure(values=["Select Course"] + courses)
                
            self._filter_perf_students()
        except Exception as e:
            print("Error loading students:", e)

    def _filter_bulk_students(self, *args):
        for w in self.bulk_list.winfo_children():
            w.destroy()
        self.bulk_student_entries.clear()

        selected_course = self.var_bulk_course.get()
        if selected_course == "Select Course":
            self.bulk_subject.configure(values=["Select Subject"])
            self.var_bulk_subject.set("Select Subject")
            return

        # Aggregate subjects based on course
        course_students = [s for s in self.all_students if s.get('course') == selected_course]
        subject_set = set()
        for s in course_students:
            raw_subjects = s.get("subjects", "")
            if raw_subjects and raw_subjects != "N/A":
                subject_set.update(sub.strip() for sub in raw_subjects.split(",") if sub.strip())
        
        if subject_set:
            self.bulk_subject.configure(values=sorted(list(subject_set)))
            if self.var_bulk_subject.get() not in subject_set:
                self.var_bulk_subject.set("Select Subject")
        else:
            self.bulk_subject.configure(values=["Select Subject"])
            self.var_bulk_subject.set("Select Subject")

        search_query = self.var_bulk_search.get().strip().lower()

        # Render rows
        for idx, s in enumerate(course_students):
            if search_query:
                disp_id = str(s.get('member_id', '')).lower() or str(s['id']).lower()
                name = str(s.get('name', '')).lower()
                if search_query not in name and search_query not in disp_id:
                    continue

            row = ctk.CTkFrame(self.bulk_list, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=6)
            row.pack(fill="x", pady=2, padx=2)

            disp_id = s.get('member_id') or f"#{str(s['id'])[:8]}"
            
            ctk.CTkLabel(row, text=disp_id, width=100, anchor="w", font=ctk.CTkFont(size=12)).pack(side="left", padx=15, pady=8)
            ctk.CTkLabel(row, text=s['name'], width=300, anchor="w", font=ctk.CTkFont(size=12)).pack(side="left", padx=15, pady=8)

            marks_ent = ctk.CTkEntry(row, width=150, height=32, corner_radius=6, border_color=("#cbd5e1", "#475569"))
            marks_ent.pack(side="left", padx=15)
            
            self.bulk_student_entries.append({
                "student_id": s["id"],
                "entry": marks_ent
            })

        # Keyboard Navigation: Bind Enter and Down Arrow
        for i, data in enumerate(self.bulk_student_entries):
            ent = data["entry"]
            
            def make_focus_func(index):
                def _focus(event):
                    if index < len(self.bulk_student_entries):
                        self.bulk_student_entries[index]["entry"].focus_set()
                return _focus
                
            ent.bind("<Return>", make_focus_func(i + 1))
            ent.bind("<Down>", make_focus_func(i + 1))
            if i > 0:
                ent.bind("<Up>", make_focus_func(i - 1))

    def _save_bulk_marks(self):
        exam_type = self.bulk_exam_type.get().strip()
        exam_date = str(self.bulk_exam_date.get_date())
        subject = self.var_bulk_subject.get()
        total_marks_str = self.bulk_total_marks.get().strip()

        if not exam_type:
            messagebox.showwarning("Warning", "Please select an Exam Type.", parent=self.winfo_toplevel())
            return
        if subject == "Select Subject":
            messagebox.showwarning("Warning", "Please select a Subject.", parent=self.winfo_toplevel())
            return
            
        try:
            total_marks = float(total_marks_str)
            if total_marks <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Invalid Total Marks. Must be a positive number.", parent=self.winfo_toplevel())
            return

        marks_data = []
        for item in self.bulk_student_entries:
            val = item["entry"].get().strip()
            if not val: continue
            
            try:
                obt = float(val)
            except ValueError:
                messagebox.showerror("Error", f"Invalid marks '{val}'. Must be a number.", parent=self.winfo_toplevel())
                return
                
            marks_data.append({
                "student_id": item["student_id"],
                "marks_obtained": obt,
                "total_marks": total_marks
            })

        if not marks_data:
            messagebox.showinfo("Info", "No marks entered to save.", parent=self.winfo_toplevel())
            return

        from utils.loader import GlobalLoader
        loader = GlobalLoader(self.winfo_toplevel())
        
        def save_task():
            self.db.save_bulk_student_marks(exam_type, exam_date, subject, marks_data)
            
        def on_success(res):
            messagebox.showinfo("Success", f"Successfully saved marks for {len(marks_data)} students!", parent=self.winfo_toplevel())
            # Clear entries
            for item in self.bulk_student_entries:
                item["entry"].delete(0, "end")
                
        loader.start_task(
            task_func=save_task,
            status_text="Saving bulk marks...",
            on_complete=on_success,
            min_duration=1.0
        )

    def _perf_next_page(self):
        self.perf_current_page += 1
        self._render_perf_page()

    def _perf_prev_page(self):
        self.perf_current_page -= 1
        self._render_perf_page()

    def _filter_perf_students(self, *args):
        query = self.var_perf_search.get().strip().lower()
        course_val = getattr(self, "var_perf_course", None)
        course = course_val.get() if course_val else "All Courses"
        
        self.filtered_students = []
        for s in self.all_students:
            if course != "All Courses" and s.get('course') != course:
                continue
            if not query or query in s['name'].lower() or query in str(s.get('member_id', '')).lower() or query in s['course'].lower():
                self.filtered_students.append(s)

        self.perf_current_page = 1
        self._render_perf_page()

    def _render_perf_page(self):
        data = self.filtered_students
        total = len(data)
        total_pages = max(1, (total + self.perf_page_size - 1) // self.perf_page_size)
        self.perf_current_page = max(1, min(self.perf_current_page, total_pages))

        start = (self.perf_current_page - 1) * self.perf_page_size
        end   = start + self.perf_page_size
        page_data = data[start:end]

        self.perf_lbl_page.configure(text=f"Page {self.perf_current_page} of {total_pages}  ({total} students)")
        self.perf_btn_prev.configure(state="normal" if self.perf_current_page > 1 else "disabled")
        self.perf_btn_next.configure(state="normal" if self.perf_current_page < total_pages else "disabled")

        for w in self.perf_list.winfo_children():
            w.destroy()

        for s in page_data:
            row = ctk.CTkFrame(self.perf_list, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=6)
            row.pack(fill="x", pady=2, padx=2)
            
            disp_id = s.get('member_id') or f"#{str(s['id'])[:8]}"
            
            cols = [
                (disp_id,      90),
                (s['name'],   220),
                (s['course'], 160)
            ]
            
            for val, w in cols:
                ctk.CTkLabel(row, text=val, width=w, anchor="w", font=ctk.CTkFont(size=12)).pack(side="left", padx=10, pady=8)
                
            ctk.CTkButton(
                row, text="View Report", width=85, height=28, corner_radius=6,
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color="transparent", border_width=1, border_color=ORANGE, text_color=ORANGE,
                hover_color=("#fff7ed", "#431407"),
                command=lambda st=s: self._open_perf_modal(st)
            ).pack(side="left", padx=(5, 3))

            ctk.CTkButton(
                row, text="🖨 Report Card", width=115, height=28, corner_radius=6,
                font=ctk.CTkFont(size=11, weight="bold"),
                fg_color=ORANGE, hover_color=ORANGE_HOV,
                command=lambda st=s: self._print_report_card(st, exam_filter=None)
            ).pack(side="left", padx=(3, 5))
            
            # Double click binding
            row.bind("<Double-1>", lambda e, st=s: self._open_perf_modal(st))
            for child in row.winfo_children():
                child.bind("<Double-1>", lambda e, st=s: self._open_perf_modal(st))

    def _open_perf_modal(self, student):
        modal = ctk.CTkToplevel(self)
        modal.title(f"Academic Performance — {student['name']}")
        modal.geometry("700x750")
        modal.transient(self.winfo_toplevel())
        modal.grab_set()

        hdr = ctk.CTkFrame(modal, fg_color=ORANGE, corner_radius=0, height=80)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        
        left_f = ctk.CTkFrame(hdr, fg_color="transparent")
        left_f.pack(side="left", padx=20, pady=12)
        ctk.CTkLabel(left_f, text=student['name'], font=ctk.CTkFont(size=24, weight="bold"), text_color="white").pack(anchor="w")
        ctk.CTkLabel(left_f, text=f"Course: {student.get('course', 'N/A')}", font=ctk.CTkFont(size=13), text_color="#ffedd5").pack(anchor="w", pady=(2, 0))
        
        disp_id = student.get('member_id') or f"#{str(student['id'])[:8]}"
        ctk.CTkLabel(hdr, text=f"ID: {disp_id}", font=ctk.CTkFont(size=14), text_color="#fcd34d").pack(side="right", padx=20)

        # ── Filters Frame ──
        filter_f = ctk.CTkFrame(modal, fg_color="transparent")
        filter_f.pack(fill="x", padx=20, pady=(20, 0))
        
        self.var_modal_search = ctk.StringVar()
        
        ent_search = ctk.CTkEntry(
            filter_f, textvariable=self.var_modal_search,
            placeholder_text="🔍 Search exam name...",
            height=38, corner_radius=8, width=250,
            border_width=1, border_color=("#e2e8f0", "#3f3f46")
        )
        ent_search.pack(side="left", padx=(0, 10))
        
        self.var_modal_date = ctk.StringVar(value="All Dates")
        
        self.opt_modal_date = ctk.CTkOptionMenu(
            filter_f, variable=self.var_modal_date,
            values=["All Dates"], height=38, corner_radius=8,
            fg_color=("#f1f5f9", NAVY_LIGHT),
            button_color=ORANGE, button_hover_color=ORANGE_HOV
        )
        self.opt_modal_date.pack(side="left", padx=(0, 10))
        
        scroll = ctk.CTkScrollableFrame(modal, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=20, pady=20)
        
        self.var_modal_search.trace_add("write", lambda *_: self._filter_and_render_modal(scroll, student))
        self.opt_modal_date.configure(command=lambda *_: self._filter_and_render_modal(scroll, student))
        
        ctk.CTkButton(
            filter_f, text="Clear Filters", height=38, width=100, corner_radius=8,
            fg_color="transparent", border_width=1, border_color="#64748b", text_color="#64748b",
            hover_color=("#e2e8f0", "#334155"),
            command=lambda: [self.var_modal_search.set(""), self.var_modal_date.set("All Dates")]
        ).pack(side="right", padx=(5, 0))

        # ── Print Full Report Card button ──
        ctk.CTkButton(
            filter_f, text="🖨  Print Report Card", height=38, corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=ORANGE, hover_color=ORANGE_HOV,
            command=lambda: self._print_report_card(student, exam_filter=None)
        ).pack(side="right", padx=(0, 5))

        # ── WhatsApp Full Report Card button ──
        ctk.CTkButton(
            filter_f, text="💬  WhatsApp", height=38, corner_radius=8,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#10b981", hover_color="#059669",
            command=lambda: self._whatsapp_report_card(student, exam_filter=None)
        ).pack(side="right", padx=(0, 4))

        try:
            self._current_modal_marks = self.db.get_student_marks(student["id"])
            if self._current_modal_marks:
                dates = sorted(list(set(str(m["exam_date"]) for m in self._current_modal_marks)), reverse=True)
                self.opt_modal_date.configure(values=["All Dates"] + dates)
            
            self._filter_and_render_modal(scroll, student)
        except Exception as e:
            import traceback
            traceback.print_exc()
            messagebox.showerror("Error", f"Failed to load performance: {e}")

    def _filter_and_render_modal(self, scroll, student):
        for w in scroll.winfo_children():
            w.destroy()
            
        marks = getattr(self, "_current_modal_marks", [])
        if not marks:
            ctk.CTkLabel(scroll, text="No academic records found for this student.", font=ctk.CTkFont(size=14, slant="italic"), text_color="#64748b").pack(pady=40)
            return
            
        query = self.var_modal_search.get().strip().lower()
        date_filter = self.var_modal_date.get()
        
        filtered_marks = []
        for m in marks:
            if query and query not in m["exam_type"].lower():
                continue
            if date_filter != "All Dates" and date_filter != str(m["exam_date"]):
                continue
            filtered_marks.append(m)
            
        if not filtered_marks:
            ctk.CTkLabel(scroll, text="No exams match your filters.", font=ctk.CTkFont(size=14, slant="italic"), text_color="#64748b").pack(pady=40)
            return

        from collections import defaultdict
        grouped = defaultdict(list)
        for m in filtered_marks:
            key = (m["exam_type"], str(m["exam_date"]))
            grouped[key].append(m)
            
        sorted_keys = sorted(grouped.keys(), key=lambda x: x[1], reverse=True)
        
        for (etype, edate) in sorted_keys:
            card = ctk.CTkFrame(scroll, fg_color=("#ffffff", NAVY_LIGHT), corner_radius=12, border_width=1, border_color=("#e2e8f0", "#334155"))
            card.pack(fill="x", pady=(0, 20))
            
            c_hdr = ctk.CTkFrame(card, fg_color="transparent")
            c_hdr.pack(fill="x", padx=15, pady=10)
            ctk.CTkLabel(c_hdr, text=etype, font=ctk.CTkFont(size=16, weight="bold"), text_color=(ORANGE, "#fb923c")).pack(side="left")
            ctk.CTkLabel(c_hdr, text=f"Date: {edate}", font=ctk.CTkFont(size=12), text_color="#64748b").pack(side="right")
            
            ctk.CTkFrame(card, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", padx=15)
            
            t_hdr = ctk.CTkFrame(card, fg_color="transparent")
            t_hdr.pack(fill="x", padx=15, pady=5)
            ctk.CTkLabel(t_hdr, text="Subject", width=200, anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
            ctk.CTkLabel(t_hdr, text="Marks", width=100, anchor="e", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
            ctk.CTkLabel(t_hdr, text="Total", width=100, anchor="e", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
            ctk.CTkLabel(t_hdr, text="%", width=80, anchor="e", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
            
            total_obt = 0
            total_tot = 0
            
            for m in grouped[(etype, edate)]:
                row = ctk.CTkFrame(card, fg_color="transparent")
                row.pack(fill="x", padx=15, pady=2)
                ctk.CTkLabel(row, text=m["subject"], width=200, anchor="w").pack(side="left", padx=5)
                
                obt = float(m["marks_obtained"])
                tot = float(m["total_marks"])
                pct = (obt / tot * 100) if tot > 0 else 0
                
                total_obt += obt
                total_tot += tot
                
                color = "#10b981" if pct >= 33 else "#ef4444"
                
                ctk.CTkLabel(row, text=f"{obt:g}", width=100, anchor="e", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
                ctk.CTkLabel(row, text=f"{tot:g}", width=100, anchor="e", text_color="#64748b").pack(side="left", padx=5)
                ctk.CTkLabel(row, text=f"{pct:.1f}%", width=80, anchor="e", text_color=color, font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
                
            if total_tot > 0:
                ctk.CTkFrame(card, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", padx=15, pady=5)
                f_row = ctk.CTkFrame(card, fg_color="transparent")
                f_row.pack(fill="x", padx=15, pady=(0, 10))
                ctk.CTkLabel(f_row, text="Total", width=200, anchor="w", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
                
                t_pct = (total_obt / total_tot * 100)
                t_color = "#10b981" if t_pct >= 33 else "#ef4444"
                
                ctk.CTkLabel(f_row, text=f"{total_obt:g}", width=100, anchor="e", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
                ctk.CTkLabel(f_row, text=f"{total_tot:g}", width=100, anchor="e", text_color="#64748b", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
                ctk.CTkLabel(f_row, text=f"{t_pct:.1f}%", width=80, anchor="e", text_color=t_color, font=ctk.CTkFont(size=14, weight="bold")).pack(side="left", padx=5)

                # ── Print button — separate row so it's never cut off ──
                btn_row = ctk.CTkFrame(card, fg_color="transparent")
                btn_row.pack(fill="x", padx=15, pady=(0, 12))
                ctk.CTkButton(
                    btn_row, text="🖨  Print This Exam's Report Card",
                    height=32, corner_radius=8,
                    font=ctk.CTkFont(size=12, weight="bold"),
                    fg_color=ORANGE, hover_color=ORANGE_HOV,
                    command=lambda et=etype, st=student: self._print_report_card(st, exam_filter=et)
                ).pack(side="right", padx=(4, 0))
                ctk.CTkButton(
                    btn_row, text="💬  WhatsApp",
                    height=32, corner_radius=8,
                    font=ctk.CTkFont(size=12, weight="bold"),
                    fg_color="#10b981", hover_color="#059669",
                    command=lambda et=etype, edate=edate, st=student: self._whatsapp_report_card(st, exam_filter=et, exam_date=edate)
                ).pack(side="right", padx=(0, 4))

    def _print_report_card(self, student: dict, exam_filter: str = None):
        """Generate and open a PDF report card for the given student."""
        from tkinter import messagebox
        try:
            marks = self.db.get_student_marks(student["id"])
            if not marks:
                messagebox.showinfo("No Records", "No academic records found for this student.",
                                    parent=self.winfo_toplevel())
                return
            from utils import report_card_generator as rcg
            fpath = rcg.generate(student, marks, exam_filter=exam_filter)
            rcg.open_report(fpath)
        except Exception as e:
            import traceback
            traceback.print_exc()
            messagebox.showerror("Error", f"Failed to generate report card:\n{e}",
                                 parent=self.winfo_toplevel())

    def _whatsapp_report_card(self, student: dict, exam_filter: str = None, exam_date: str = None):
        """
        Generate the report card PDF, copy it to clipboard, open WhatsApp Web
        with the student's phone number and a formal pre-filled message.
        """
        import urllib.parse, webbrowser, threading, time, subprocess
        from tkinter import messagebox

        # ── Fetch marks ──
        try:
            marks = self.db.get_student_marks(student["id"])
            if not marks:
                messagebox.showinfo("No Records", "No academic records found.",
                                    parent=self.winfo_toplevel())
                return
        except Exception as e:
            messagebox.showerror("Error", f"Could not load marks: {e}", parent=self.winfo_toplevel())
            return

        # ── Generate PDF ──
        try:
            from utils import report_card_generator as rcg
            fpath = rcg.generate(student, marks, exam_filter=exam_filter)
        except Exception as e:
            messagebox.showerror("Error", f"Could not generate PDF: {e}", parent=self.winfo_toplevel())
            return

        # ── Format phone number ──
        raw_phone = student.get("phone", "") or ""
        # Handle "9876543210 / P:9999999999" format — take student's number
        if " / P:" in raw_phone:
            raw_phone = raw_phone.split(" / P:")[0]
        clean_phone = "".join(c for c in raw_phone if c.isdigit() or c == "+")
        if not clean_phone:
            messagebox.showwarning("No Phone",
                f"No phone number found for {student['name']}.\n"
                "Please update the student record with a phone number.",
                parent=self.winfo_toplevel())
            return
        if not clean_phone.startswith("+"):
            clean_phone = "+91" + clean_phone if len(clean_phone) == 10 else "+" + clean_phone

        # ── Compose formal message ──
        name       = student.get("name", "")
        exam_label = exam_filter if exam_filter else "All Examinations"
        date_label = exam_date   if exam_date   else "the recently conducted tests"

        message = (
            f"Dear Parent / Guardian,\n\n"
            f"Greetings from *Srijan Institute*!\n\n"
            f"We are pleased to share the academic performance report of your ward, "
            f"*{name}*, for the examination — *{exam_label}* "
            f"conducted on *{date_label}*.\n\n"
            f"Please find the attached Report Card for your reference. "
            f"We encourage you to review the performance and discuss the same with your ward.\n\n"
            f"For any queries or further guidance, please feel free to contact us at the institute.\n\n"
            f"Warm Regards,\n"
            f"*Srijan Institute*\n"
            f"_A Unit of SRJN Education Pvt. Ltd._"
        )

        encoded_msg = urllib.parse.quote(message)
        wa_url = f"https://wa.me/{clean_phone.replace('+', '')}?text={encoded_msg}"

        # ── Copy PDF to clipboard so user can Ctrl+V to attach ──
        try:
            subprocess.run(
                ["powershell", "-command", f"Set-Clipboard -Path '{fpath}'"],
                check=False, creationflags=subprocess.CREATE_NO_WINDOW
            )
        except Exception:
            pass

        # ── Open WhatsApp Web ──
        try:
            webbrowser.open(wa_url)

            # Auto-paste PDF after WhatsApp Web loads (~6 seconds)
            def _auto_paste():
                time.sleep(7)
                try:
                    subprocess.run([
                        "powershell", "-command",
                        "$wshell = New-Object -ComObject wscript.shell; $wshell.SendKeys('^v')"
                    ], check=False, creationflags=subprocess.CREATE_NO_WINDOW)
                except Exception:
                    pass

            threading.Thread(target=_auto_paste, daemon=True).start()

        except Exception as e:
            messagebox.showerror("Error", f"Could not open browser: {e}", parent=self.winfo_toplevel())

