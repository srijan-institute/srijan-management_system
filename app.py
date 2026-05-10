"""
app.py
------
Main entry point — Student Fee Management System (Professional Edition).
Features: animated sidebar nav, top bar with live clock,
          startup payment reminders, toast notifications.
"""

import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime
from PIL import Image

from database_manager import DatabaseManager
from local_db_manager  import LocalDBManager
from sync_worker       import SyncWorker
from utils.toast       import ToastManager
from utils.loader      import GlobalLoader
from utils.path_utils  import resource_path
from utils.toast_notifications import ToastNotification

from views.dashboard      import DashboardView
from views.add_student    import AddStudentView
from views.fee_records    import FeeRecordsView
from views.defaulters     import DefaultersView
from views.reminders      import RemindersView
from views.student_directory import StudentDirectoryView
from views.invoice_generator import InvoiceGeneratorView
from views.invoice_records   import InvoiceRecordsView
from views.installment_status import InstallmentStatusView
from views.installment_manager import InstallmentManagerView
from views.danger_zone        import DangerZoneView
from views.inquiries          import InquiriesView
from views.academic_records   import AcademicRecordsView
from views.staff_management   import StaffManagementView
from views.sync_monitor       import SyncMonitorView
from views.advance_bookings   import AdvanceBookingsView
from views.payment_records    import PaymentRecordsView
from views.student_left       import StudentLeftView
from views.delete_history     import DeleteHistoryView


# ──────────────────────────────────────────────────────────────────────────────
#  Constants
# ──────────────────────────────────────────────────────────────────────────────
APP_TITLE   = "Srijan Management System"
APP_WIDTH   = 1340
APP_HEIGHT  = 820
SIDEBAR_W   = 280
TOPBAR_H    = 52
ACCENT      = "#f97316" # Vibrant Orange
ACCENT_DARK = "#ea580c" # Darker Orange
SIDEBAR_BG  = ("#1e3a8a", "#0f172a") # Modern Navy
TOPBAR_BG   = ("#ffffff", "#1e293b")
CONTENT_BG  = ("#f8fafc", "#020617")

NAV_ITEMS = [
    {"id": "dashboard",      "icon": "\uE80F", "label": "Dashboard"},
    {"id": "add_student",    "icon": "\uE77B", "label": "Admission"},
    {"id": "installment_mgmt", "icon": "\uE825", "label": "Installment Manager"},
    {"id": "student_directory", "icon": "\uE71C", "label": "Student Directory"},
    {"id": "academic_records",  "icon": "🎓", "label": "Academic Records"},
    {"id": "advance_bookings",  "icon": "\uE823", "label": "Advance Bookings"},
    {"id": "fee_records",    "icon": "\uE825", "label": "Fee Records"},
    {"id": "installment_status", "icon": "\uE787", "label": "Installment Status"},
    {"id": "payment_records", "icon": "₹", "label": "Payment Records"},
    {"id": "inquiries",      "icon": "\uE8F2", "label": "Inquiries"},
    {"id": "reminders",      "icon": "\uEA8F", "label": "Reminders"},
    {"id": "defaulters",     "icon": "\uE7BA", "label": "Defaulters"},
    {"id": "invoice_generator", "icon": "\uE8A5", "label": "Invoice Generator"},
    {"id": "invoice_records",   "icon": "\uE81C", "label": "Invoice Records"},
    {"id": "staff_management",  "icon": "👥", "label": "Staff & Payroll"},
    {"id": "sync_monitor",      "icon": "🔄", "label": "Sync Monitor"},
    {"id": "student_left",      "icon": "🚫", "label": "Students Left"},
    {"id": "delete_history",    "icon": "🗑", "label": "Delete History"},
    {"id": "danger_zone",       "icon": "\uE74D", "label": "Danger Zone"},
]

PAGE_TITLES = {
    "dashboard":      ("\uE80F", "Dashboard"),
    "student_directory": ("\uE71C", "Student Directory"),
    "academic_records":  ("🎓", "Academic Records & Marks"),
    "staff_management":  ("👥", "Staff & Payroll Management"),
    "sync_monitor":      ("🔄", "System Sync Monitor"),
    "advance_bookings":  ("\uE823", "Advance Bookings"),
    "add_student":    ("\uE77B", "Admission"),
    "installment_mgmt": ("\uE825", "Installment Manager"),
    "fee_records":    ("\uE825", "Fee Records"),
    "installment_status": ("📊", "Installment Status"),
    "payment_records":    ("₹", "Global Payment Records"),
    "inquiries":      ("📞", "Inquiries"),
    "reminders":      ("\uEA8F", "Reminders"),
    "defaulters":     ("\uE7BA", "Defaulters"),
    "invoice_generator": ("\uE8A5", "Invoice Generator"),
    "invoice_records":   ("\uE81C", "Invoice Records"),
    "danger_zone":       ("⚠", "Danger Zone"),
    "delete_history":    ("🗑", "Delete History"),
}


# ──────────────────────────────────────────────────────────────────────────────
#  Main Application
# ──────────────────────────────────────────────────────────────────────────────
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.db           = None
        self.local_db     = None
        self.sync_worker  = None
        self.sync_toast   = None
        self._active_nav  = None
        self._views: dict[str, ctk.CTkFrame] = {}

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title(APP_TITLE)
        self.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        self.minsize(1060, 680)

        # Open in maximized state by default (standard Windows "fullscreen")
        self.after(0, lambda: self.state('zoomed'))

        # Fullscreen key bindings
        self.bind("<F11>", lambda e: self.attributes("-fullscreen", not self.attributes("-fullscreen")))
        self.bind("<Escape>", lambda e: self.attributes("-fullscreen", False))

        self._build_root_layout()
        self._show_preloader()

    def _show_preloader(self):
        self.preloader = ctk.CTkFrame(self, fg_color="#0f172a", corner_radius=0)
        self.preloader.grid(row=0, column=0, rowspan=2, columnspan=2, sticky="nsew")
        self.preloader.tkraise()
        
        # Center content
        center = ctk.CTkFrame(self.preloader, fg_color="transparent")
        center.place(relx=0.5, rely=0.5, anchor="center")
        
        try:
            logo_img = ctk.CTkImage(
                light_image=Image.open(resource_path("assets/logo.png")),
                dark_image=Image.open(resource_path("assets/logo.png")),
                size=(180, 130)
            )
            ctk.CTkLabel(center, image=logo_img, text="").pack(pady=(0, 20))
        except Exception:
            ctk.CTkLabel(center, text="\uE835", font=ctk.CTkFont(family="Segoe Fluent Icons", size=64), text_color="white").pack(pady=(0, 20))
            
        self.lbl_pre_title = ctk.CTkLabel(center, text="Srijan Management System", font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"), text_color="white")
        self.lbl_pre_title.pack()
        
        # Pulse animation logic
        self._alpha = 255
        self._fade_dir = -15
        self._animate_pulse()
        ctk.CTkLabel(center, text="Initializing Database & Resources...", font=ctk.CTkFont(family="Segoe UI Variable Display", size=14), text_color="#94a3b8").pack(pady=10)
        
        self.pb = ctk.CTkProgressBar(center, width=250, height=6, progress_color="#c2410c", fg_color="#1e293b")
        self.pb.pack(pady=20)
        self.pb.configure(mode="indeterminate")
        self.pb.start()
        
        # Start DB init synchronously
        self.after(100, self._init_db_async)

    def _animate_pulse(self):
        if not hasattr(self, 'preloader') or not self.preloader.winfo_exists():
            return
        self._alpha += self._fade_dir
        if self._alpha <= 100:
            self._alpha = 100
            self._fade_dir = 15
        elif self._alpha >= 255:
            self._alpha = 255
            self._fade_dir = -15
            
        hex_color = f"#{self._alpha:02x}{self._alpha:02x}{self._alpha:02x}"
        self.lbl_pre_title.configure(text_color=hex_color)
        self.after(50, self._animate_pulse)

    def _init_db_async(self):
        try:
            # Initialize Local MySQL (offline layer)
            try:
                self.local_db = LocalDBManager()
                print("[LOCAL DB] MySQL initialized successfully.")
            except Exception as le:
                print(f"[LOCAL DB] MySQL init failed: {le}")
                self.local_db = None
                raise RuntimeError(f"Local database initialization failed: {le}")
                
            # Initialize main DatabaseManager (now also pointing to Local MySQL)
            self.db = DatabaseManager()
            
            self.after(1000, self._on_db_ready)
        except Exception as e:
            self._show_db_error(e)
            
    def _show_db_error(self, e):
        import traceback
        traceback.print_exc()
        print(f"DATABASE INITIALIZATION ERROR: {e}")
        messagebox.showerror("Database Connection Failed", str(e))
        self.destroy()

    def _on_db_ready(self):
        self.pb.stop()
        self.preloader.destroy()
        # Start Sync Worker (uses its own dedicated MySQL connection)
        if self.db:
            def _toast_cb(msg, is_error):
                if self.sync_toast:
                    if is_error:
                        self.after(0, lambda: self.sync_toast.show_error(msg))
                    else:
                        self.after(0, lambda: self.sync_toast.show_success(msg))

            def _on_sync_done():
                """Called after any push/pull sweep — refresh dashboard if loaded."""
                def _refresh():
                    try:
                        if "dashboard" in self._views and hasattr(self._views["dashboard"], "refresh"):
                            self._views["dashboard"].refresh()
                    except Exception:
                        pass
                self.after(0, _refresh)

            self.sync_worker = SyncWorker(self.db, toast_callback=_toast_cb, on_sync_complete=_on_sync_done)
        self._show_login()

    def _show_login(self):
        from views.login import LoginView
        self.login_view = LoginView(self, self.db, self._on_login_success)
        self.login_view.grid(row=0, column=0, rowspan=2, columnspan=2, sticky="nsew")

    def _on_login_success(self, user_data):
        if hasattr(self, "login_view") and self.login_view:
            self.login_view.destroy()
            
        self.user_role = user_data.get('role', 'staff')
        self._build_topbar()
        self.lbl_user_role.configure(
            text=self.user_role.upper(),
            text_color="#f97316" if self.user_role == "admin" else "#94a3b8"
        )
        self._build_sidebar()
        self._build_content_area()
        self._init_views()
        self._navigate("dashboard", animated=False)
        
        self._resize_timer = None
        self.bind("<Configure>", self._on_resize_debounced)

    # ── Root Layout & Scaling ─────────────────────────────────────────────── #

    def _on_resize_debounced(self, event):
        # Only intercept main window resizes, ignore internal widget resizes
        if event.widget == self:
            if self._resize_timer:
                self.after_cancel(self._resize_timer)
            # Debounce time of 150ms masks stutter during rapid window drag
            self._resize_timer = self.after(150, self._handle_resize_end)

    def _handle_resize_end(self):
        self._resize_timer = None
        # Flush idle tasks to ensure a crisp sub-pixel grid snap
        self.update_idletasks()

    def _build_root_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(0, minsize=TOPBAR_H)

    # ── Sidebar ───────────────────────────────────────────────────────────── #

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(
            self, width=SIDEBAR_W, corner_radius=0, fg_color=SIDEBAR_BG,
        )
        self.sidebar.grid(row=0, column=0, rowspan=2, sticky="nsew")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(2, weight=1)  # Expand scrollable area
        self.sidebar.grid_columnconfigure(0, weight=1)

        # Accent stripe
        ctk.CTkFrame(self.sidebar, height=4, fg_color=ACCENT, corner_radius=0).grid(
            row=0, column=0, sticky="ew")

        # Logo block — Centered Logo Only
        logo_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        logo_frame.grid(row=1, column=0, sticky="ew", padx=0, pady=(25, 15))

        try:
            logo_img = ctk.CTkImage(
                light_image=Image.open(resource_path("assets/logo.png")),
                dark_image=Image.open(resource_path("assets/logo.png")),
                size=(135, 90)   # Original 3:2 aspect ratio without stretching
            )
            ctk.CTkLabel(logo_frame, image=logo_img, text="").pack(pady=(0, 16))
        except Exception:
            ctk.CTkLabel(logo_frame, text="\uE835",
                         font=ctk.CTkFont(family="Segoe Fluent Icons", size=48),
                         text_color="white").pack(pady=(0, 16))
                         
        ctk.CTkLabel(logo_frame, text="A Unit of SRJN Education Pvt. Ltd.",
                     font=ctk.CTkFont(family="Segoe UI Variable Display", size=10, weight="bold"),
                     text_color="#94a3b8").pack(pady=(0, 4))
                     
        ctk.CTkLabel(logo_frame, text="Director: Navin Rajput",
                     font=ctk.CTkFont(family="Segoe UI Variable Display", size=11),
                     text_color="#64748b").pack(pady=(0, 0))

        # Nav Scrollable Frame
        self.nav_scroll = ctk.CTkScrollableFrame(
            self.sidebar, fg_color="transparent", corner_radius=0,
            scrollbar_button_color="#1e293b", scrollbar_button_hover_color="#334155"
        )
        self.nav_scroll.grid(row=2, column=0, sticky="nsew", pady=(0, 10), padx=0)

        # Nav buttons
        self._nav_buttons: dict[str, ctk.CTkButton] = {}
        self._nav_notches: dict[str, ctk.CTkFrame] = {}
        self._reminder_badge: dict[str, ctk.CTkLabel] = {}

        # RBAC Filter for navigation — hide danger_zone and delete_history from staff
        visible_nav_items = [
            item for item in NAV_ITEMS 
            if self.user_role == "admin" or item["id"] not in ("danger_zone", "delete_history")
        ]

        for item in visible_nav_items:
            btn_frame = ctk.CTkFrame(self.nav_scroll, fg_color="transparent", height=44)
            btn_frame.pack(fill="x", padx=10, pady=4)
            btn_frame.grid_propagate(False)
            btn_frame.columnconfigure(0, weight=1)
            btn_frame.rowconfigure(0, weight=1)

            btn = ctk.CTkButton(
                btn_frame,
                text=f" \u200b {item['icon']} \u200b  {item['label']}",
                anchor="w",
                width=240,
                height=44,
                corner_radius=22,
                font=ctk.CTkFont(family="Segoe UI Variable Display", size=13, weight="bold"),
                fg_color="transparent",
                text_color="#9da0b5",
                hover_color="#1e293b",
                command=lambda nav_id=item["id"]: self._navigate(nav_id),
            )
            btn.grid(row=0, column=0, sticky="nsew")

            notch = ctk.CTkFrame(btn_frame, width=22, corner_radius=0, fg_color="transparent")
            notch.place(relx=1.0, rely=0, relheight=1.0, anchor="ne")
            self._nav_notches[item["id"]] = notch
            self._nav_buttons[item["id"]] = btn

            # Badge label for reminders
            if item["id"] == "reminders":
                badge = ctk.CTkLabel(
                    btn_frame, text="",
                    width=22, height=22,
                    corner_radius=11,
                    fg_color="#dc2626",
                    font=ctk.CTkFont(size=10, weight="bold"),
                    text_color="white",
                )
                badge.place(relx=0.75, rely=0.5, anchor="center")
                self._reminder_badge["label"] = badge

        # Divider + theme toggle at bottom
        ctk.CTkFrame(self.sidebar, height=1, fg_color="#1e293b").grid(
            row=3, column=0, sticky="ew", padx=0, pady=10)

        theme_frame = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        theme_frame.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 10))
        ctk.CTkLabel(theme_frame, text="Appearance",
                     font=ctk.CTkFont(size=11), text_color="#475569").pack(anchor="w", pady=(0,6))
        self.theme_switch = ctk.CTkSwitch(
            theme_frame, text="Dark Mode",
            command=self._toggle_theme,
            font=ctk.CTkFont(size=12),
            progress_color=ACCENT,
            onvalue="dark", offvalue="light",
        )
        self.theme_switch.select()
        self.theme_switch.pack(anchor="w")
        
        footer_lbl = ctk.CTkLabel(
            self.sidebar, text="A UNIT OF SRJN EDUCATION PVT. LTD.",
            font=ctk.CTkFont(size=9, weight="bold"), text_color="#64748b"
        )
        footer_lbl.grid(row=5, column=0, sticky="s", pady=(0, 15))

    # ── Top Bar ───────────────────────────────────────────────────────────── #

    def _build_topbar(self):
        self.topbar = ctk.CTkFrame(
            self, height=TOPBAR_H, corner_radius=0,
            fg_color=TOPBAR_BG,
            border_width=0,
        )
        self.topbar.grid(row=0, column=1, sticky="nsew")
        self.topbar.grid_propagate(False)
        self.topbar.columnconfigure(1, weight=1)

        # Left: page title
        self.lbl_page_title = ctk.CTkLabel(
            self.topbar, text="Welcome to SRJN",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=16, weight="bold"),
            text_color=ACCENT,
            anchor="w",
        )
        self.lbl_page_title.grid(row=0, column=0, sticky="w", padx=20)

        # Right: clock + reminder button
        right_frame = ctk.CTkFrame(self.topbar, fg_color="transparent")
        right_frame.grid(row=0, column=2, padx=18, pady=8)

        # Academic Year Combobox
        from datetime import date
        y = date.today().year
        years = [f"{i}-{i+1}" for i in range(y-1, 2036)]
        self._current_academic_year = f"{y}-{y+1}"
        
        # Load from DB in thread later
        def load_years():
            if self.db:
                db_years = self.db.get_academic_years()
                if db_years:
                    # Merge and remove duplicates keeping order
                    for yr in db_years:
                        if yr not in years: years.append(yr)
                    self.cmb_academic_year.configure(values=years)
                    if self._current_academic_year not in years:
                        self.var_global_year.set(years[0])
                        self._current_academic_year = years[0]
        self.after(2000, load_years)
        
        self.var_global_year = ctk.StringVar(value=self._current_academic_year)
        self.cmb_academic_year = ctk.CTkComboBox(
            right_frame, values=years, variable=self.var_global_year,
            width=140, height=34, corner_radius=8,
            border_width=1, border_color=("#e2e8f0", "#27272a"),
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            text_color=(ACCENT, "#fb923c"),
            command=self._on_academic_year_change
        )
        self.cmb_academic_year.pack(side="left", padx=(0, 14))

        ctk.CTkButton(
            right_frame, text="\uEA8F Notifications", width=120, height=34,
            corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=12, weight="bold"),
            fg_color=("#ffffff","#27272a"),
            text_color=ACCENT,
            hover_color=("#f4f0f7","#18181b"),
            command=lambda: self._navigate("reminders"),
        ).pack(side="left", padx=(0, 10))

        # Connectivity indicator dot
        self._conn_dot = ctk.CTkLabel(
            right_frame, text="\u2B24",  # Unicode filled circle
            font=ctk.CTkFont(size=14),
            text_color="#ef4444",  # Start as red (offline)
            width=20
        )
        self._conn_dot.pack(side="left", padx=(0, 4))
        self._conn_label = ctk.CTkLabel(
            right_frame, text="Offline",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=11, weight="bold"),
            text_color="#ef4444",
            width=50
        )
        self._conn_label.pack(side="left", padx=(0, 15))

        # Role indicator
        self.lbl_user_role = ctk.CTkLabel(
            right_frame, text="",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=11, weight="bold"),
            text_color="#94a3b8",
            fg_color=("#f1f5f9", "#2d3748"),
            width=80, height=24, corner_radius=12
        )
        self.lbl_user_role.pack(side="left")

        # Start polling connectivity status
        self._poll_connectivity()

        # Bottom divider
        ctk.CTkFrame(self.topbar, height=1,
                     fg_color=("#e2e8f0","#27272a")).place(relx=0, rely=1.0,
                                                             anchor="sw", relwidth=1)

    # ── Content Area ──────────────────────────────────────────────────────── #

    def _build_content_area(self):
        self.content = ctk.CTkFrame(self, corner_radius=0, fg_color=CONTENT_BG)
        self.content.grid(row=1, column=1, sticky="nsew")
        self.content.grid_propagate(False)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # Toast manager (overlaid on content)
        self.toast = ToastManager(self.content)

        # Sync toast (slide-in notifications)
        self.sync_toast = ToastNotification(self.content)

        # Global loader (overlaid on entire app window)
        self.loader = GlobalLoader(self)

    # ── Views ─────────────────────────────────────────────────────────────── #

    def _init_views(self):
        def refresh_all():
            for v in self._views.values():
                if hasattr(v, "refresh"):
                    v.refresh()
            self._update_reminder_badge()

        from views.advance_bookings import AdvanceBookingsView
        import traceback
        from tkinter import messagebox

        self._views = {}
        self._view_constructors = {
            "dashboard":      lambda: DashboardView(self.content, self.db, user_role=self.user_role),
            "add_student":    lambda: AddStudentView(self.content, self.db, on_success=refresh_all),
            "installment_mgmt": lambda: InstallmentManagerView(self.content, self.db),
            "student_directory": lambda: StudentDirectoryView(self.content, self.db),
            "academic_records":  lambda: AcademicRecordsView(self.content, self.db),
            "staff_management":  lambda: StaffManagementView(self.content, self.db),
            "advance_bookings": lambda: AdvanceBookingsView(self.content, self.db),
            "fee_records":    lambda: FeeRecordsView(self.content, self.db, toast=self.toast),
            "installment_status": lambda: InstallmentStatusView(self.content, self.db),
            "payment_records":    lambda: PaymentRecordsView(self.content, self.db),
            "inquiries":      lambda: InquiriesView(self.content, self.db),
            "reminders":      lambda: RemindersView(self.content, self.db, toast=self.toast),
            "defaulters":     lambda: DefaultersView(self.content, self.db),
            "invoice_generator": lambda: InvoiceGeneratorView(self.content, self.db),
            "invoice_records":   lambda: InvoiceRecordsView(self.content, self.db),
            "danger_zone":       lambda: DangerZoneView(self.content, self.db),
            "student_left":      lambda: StudentLeftView(self.content, self.db),
            "delete_history":    lambda: DeleteHistoryView(self.content, self.db),
            "sync_monitor":      lambda: SyncMonitorView(self.content, self.sync_worker) if self.sync_worker else ctk.CTkLabel(self.content, text="Sync Monitor unavailable (Local MySQL not connected)", font=ctk.CTkFont(size=16)),
        }
        # Views will be lazy-loaded in _navigate to prevent login lag

    # ── Navigation ────────────────────────────────────────────────────────── #

    def _navigate(self, nav_id: str, animated: bool = True):
        if nav_id == self._active_nav and animated:
            return

        # RBAC Guard
        if self.user_role == "staff" and nav_id in ("danger_zone", "delete_history"):
            self.toast.show("Access Denied: Admin role required.", "error")
            return

        # Update sidebar buttons
        for key, btn in self._nav_buttons.items():
            notch = self._nav_notches[key]
            if key == nav_id:
                btn.configure(fg_color=CONTENT_BG, text_color=ACCENT, hover_color=CONTENT_BG)
                notch.configure(fg_color=CONTENT_BG)
            else:
                btn.configure(fg_color="transparent", text_color="#9da0b5", hover_color="#454060")
                notch.configure(fg_color="transparent")

        # Update top bar title
        icon, title = PAGE_TITLES.get(nav_id, ("📄", nav_id.replace("_", " ").title()))
        self.lbl_page_title.configure(text=f"{icon}  {title}")

        self._active_nav = nav_id

        def show_view():
            # Lazy-load the view if it hasn't been instantiated yet (fallback if preloader missed it)
            if nav_id not in self._views and nav_id in self._view_constructors:
                import traceback
                from tkinter import messagebox
                try:
                    self._views[nav_id] = self._view_constructors[nav_id]()
                except Exception as e:
                    err_msg = f"Failed to load '{nav_id}':\n\n{traceback.format_exc()}"
                    print(err_msg)
                    messagebox.showerror("View Initialization Error", err_msg)
                    return

            # Fast tab switching using grid_remove() and grid() - NO RECREATION
            for v_id, view in self._views.items():
                if v_id == nav_id:
                    view.grid(row=0, column=0, sticky="nsew")
                    view.tkraise()
                else:
                    view.grid_remove()

        # Just switch instantly, then trigger an async refresh to update data quietly
        show_view()
        self._trigger_refresh(nav_id)

    def _trigger_refresh(self, nav_id: str):
        if nav_id in self._views:
            view = self._views[nav_id]
            if hasattr(view, "refresh"):
                # Defer by one event-loop tick so the tab frame is fully
                # painted/visible BEFORE any DB work starts.
                self.after(0, view.refresh)
            self._update_reminder_badge()

    # ── Reminder Badge ────────────────────────────────────────────────────── #

    def _update_reminder_badge(self):
        try:
            from views.reminders import RemindersView
            count = RemindersView.badge_count
            badge = self._reminder_badge.get("label")
            if badge:
                if count > 0:
                    badge.configure(text=str(count))
                    badge.place(relx=0.75, rely=0.5, anchor="center")
                else:
                    badge.place_forget()
        except Exception:
            pass

    def _check_startup_reminders(self):
        """Show toast notifications for overdue installments of the selected academic year."""
        try:
            from datetime import date
            today = date.today()

            # Parse selected academic year e.g. "2026-2027" → start=2026, end=2027
            yr_str = getattr(self, "_current_academic_year", f"{today.year}-{today.year+1}")
            try:
                start_yr, end_yr = int(yr_str.split("-")[0]), int(yr_str.split("-")[1])
            except Exception:
                start_yr, end_yr = today.year, today.year + 1

            yr_start = f"{start_yr}-04-01"  # Academic year typically Apr–Mar
            yr_end   = f"{end_yr}-03-31"

            conn_remind = self.db.pool.get_connection()
            cursor = conn_remind.cursor(dictionary=True)
            cursor.execute("""
                SELECT i.inst_no, i.due_date, i.amount_due, i.amount_paid,
                       s.name, s.id AS student_id
                FROM installment_schedules i
                JOIN students s ON i.student_id = s.id
                WHERE i.amount_paid < i.amount_due
                  AND i.due_date < %s
                  AND i.due_date >= %s
                  AND i.due_date <= %s
                ORDER BY i.due_date ASC
                LIMIT 10
            """, (today, yr_start, yr_end))
            overdue = cursor.fetchall()
            cursor.close()
            conn_remind.close()

            from views.reminders import RemindersView
            RemindersView.badge_count = len(overdue)
            self._update_reminder_badge()

            if not overdue:
                self.toast.show(f"✅ No overdue installments for {yr_str}!", "success")
                return

            # Show top 2 highest overdue
            top = sorted(overdue, key=lambda d: float(d["amount_due"]) - float(d["amount_paid"]), reverse=True)[:2]
            for i, d in enumerate(top):
                remaining = float(d["amount_due"]) - float(d["amount_paid"])
                self.after(
                    350 * (i + 1),
                    lambda name=d["name"], rem=remaining:
                        self.toast.show(
                            f"⚠ {name} — ₹{rem:,.0f} overdue ({yr_str})",
                            "warning"
                        )
                )
            if len(overdue) > 2:
                extra = len(overdue) - 2
                self.after(
                    350 * 3,
                    lambda n=extra: self.toast.show(
                        f"+ {n} more overdue installment{'s' if n > 1 else ''} in {yr_str}",
                        "warning"
                    )
                )
        except Exception as e:
            print(f"[Startup Reminders] {e}")

    # ── Academic Year Logic ── #
    
    def _on_academic_year_change(self, value):
        self._current_academic_year = value
        # Threaded save of new academic year
        import threading
        if value and value.strip():
            threading.Thread(target=lambda: self.db.add_academic_year(value.strip()), daemon=True).start()
        self._trigger_refresh(self._active_nav)

    # ── Connectivity Indicator ─────────────────────────────────────────────── #

    def _poll_connectivity(self):
        """Poll the SyncWorker's is_online flag and update the topbar indicator."""
        try:
            if self.sync_worker:
                if self.sync_worker.is_online:
                    self._conn_dot.configure(text_color="#22c55e")  # Green
                    self._conn_label.configure(text="Online", text_color="#22c55e")
                else:
                    self._conn_dot.configure(text_color="#ef4444")  # Red
                    self._conn_label.configure(text="Offline", text_color="#ef4444")
        except Exception:
            pass
        # Poll every 10 seconds
        self.after(10000, self._poll_connectivity)

    # ── Theme ──────────────────────────────────────────────────────────────── #

    def _toggle_theme(self):
        mode = self.theme_switch.get()
        ctk.set_appearance_mode(mode)
        self.theme_switch.configure(text=f"{'Dark' if mode == 'dark' else 'Light'} Mode")


# ──────────────────────────────────────────────────────────────────────────────
#  Entry Point & Splash Screen
# ──────────────────────────────────────────────────────────────────────────────
def main():
    app = App()
    app.protocol("WM_DELETE_WINDOW", lambda: (app.db.close() if app.db else None, app.destroy()))
    app.mainloop()

if __name__ == "__main__":
    main()
