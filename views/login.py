"""
views/login.py
--------------
Secure authentication screen for Srijan Institute.
"""

import customtkinter as ctk
from PIL import Image
from utils.path_utils import resource_path

class LoginView(ctk.CTkFrame):
    def __init__(self, parent, db, on_success, **kwargs):
        super().__init__(parent, fg_color=("#0f172a", "#020617"), **kwargs)
        self.db = db
        self.on_success = on_success
        self._build_ui()

    def _build_ui(self):
        # Split screen layout
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=2) # Left branding panel (compact, content-fitted)
        self.grid_columnconfigure(1, weight=5) # Right login panel

        # ── Left Branding Panel ─────────────────────────────────────────
        left_panel = ctk.CTkFrame(self, fg_color=("#1e293b", "#0f172a"), corner_radius=0)
        left_panel.grid(row=0, column=0, sticky="nsew")
        left_panel.grid_rowconfigure((0, 2), weight=1)
        left_panel.grid_columnconfigure(0, weight=1)
        
        brand_frame = ctk.CTkFrame(left_panel, fg_color="transparent")
        brand_frame.grid(row=1, column=0)
        
        try:
            logo_img = ctk.CTkImage(
                light_image=Image.open(resource_path("assets/logo.png")),
                dark_image=Image.open(resource_path("assets/logo.png")),
                size=(280, 188)  # Enlarged further for prominence
            )
            ctk.CTkLabel(brand_frame, image=logo_img, text="").pack(pady=(0, 20))
        except Exception:
            ctk.CTkLabel(
                brand_frame, text="\uE835",
                font=ctk.CTkFont(family="Segoe Fluent Icons", size=72),
                text_color="#f97316"
            ).pack(pady=(0, 20))
            
        ctk.CTkLabel(
            brand_frame, text="SRIJAN",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=46, weight="bold"),
            text_color="white"
        ).pack()
        ctk.CTkLabel(
            brand_frame, text="MANAGEMENT SYSTEM",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=26, weight="bold"),
            text_color="#f97316"
        ).pack(pady=(4, 0))

        # ── Right Login Panel ───────────────────────────────────────────
        import os, tkinter as tk
        from PIL import Image as PilImage
        from tkinter import filedialog

        right_panel = ctk.CTkFrame(self, fg_color="#020617", corner_radius=0)
        right_panel.grid(row=0, column=1, sticky="nsew")

        # Background image label — fills entire right panel
        self._bg_label = ctk.CTkLabel(right_panel, text="")
        self._bg_label.place(x=0, y=0, relwidth=1, relheight=1)

        self._bg_raw = None

        def _draw_bg(event=None):
            w = right_panel.winfo_width()
            h = right_panel.winfo_height()
            if w < 10 or h < 10:
                return
            try:
                if self._bg_raw is None:
                    self._bg_raw = PilImage.open(resource_path("assets/srijanbg.jpeg.png"))

                from PIL import ImageEnhance, ImageFilter
                # Resize to fill panel (cover mode)
                iw, ih = self._bg_raw.size
                scale = max(w / iw, h / ih)
                nw, nh = int(iw * scale), int(ih * scale)
                resized = self._bg_raw.resize((nw, nh), PilImage.LANCZOS).convert("RGBA")
                x0 = (nw - w) // 2
                y0 = (nh - h) // 2
                cropped = resized.crop((x0, y0, x0 + w, y0 + h))

                # Add a dark blue glass overlay (dimming the background)
                overlay = PilImage.new("RGBA", (w, h), (4, 10, 30, 200))
                composited = PilImage.alpha_composite(cropped, overlay)

                # Frosted glass blur effect
                composited = composited.filter(ImageFilter.GaussianBlur(radius=3))

                img = ctk.CTkImage(light_image=composited, dark_image=composited, size=(w, h))
                self._bg_label.configure(image=img)
                self._bg_label._image = img          # keep reference
            except Exception as ex:
                print(f"[Login BG] {ex}")

        def _change_background():
            """Open a file dialog to let admin pick a new background image."""
            path = filedialog.askopenfilename(
                title="Select Background Image",
                filetypes=[
                    ("Image Files", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"),
                    ("All Files", "*.*")
                ]
            )
            if path:
                try:
                    self._bg_raw = PilImage.open(path)
                    _draw_bg()
                except Exception as ex:
                    print(f"[Login BG Change] {ex}")

        # Change Background button (top-right corner of right panel, above card)
        self._btn_chbg = ctk.CTkButton(
            right_panel,
            text="🖼  Change Background",
            width=175, height=30,
            corner_radius=8,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#1e293b", "#1e293b"),
            text_color="#94a3b8",
            hover_color=("#334155", "#334155"),
            command=_change_background,
        )
        self._btn_chbg.place(relx=1.0, rely=0.0, x=-12, y=12, anchor="ne")

        right_panel.bind("<Configure>", lambda e: _draw_bg())
        self.after(200, _draw_bg)

        card = ctk.CTkFrame(
            right_panel, corner_radius=20,
            fg_color=("#ffffff", "#0f1f3d"),
            border_width=1,
            border_color=("#4a90d9", "#2563eb"),
        )
        right_panel.grid_rowconfigure((0, 2), weight=1)
        right_panel.grid_columnconfigure(0, weight=1)
        card.grid(row=1, column=0, padx=40, pady=20)

        
        # Title
        ctk.CTkLabel(
            card, text="Welcome Back",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=28, weight="bold"),
            text_color=("#0f172a", "white")
        ).pack(pady=(40, 5))
        
        ctk.CTkLabel(
            card, text="Please enter your secure credentials to continue",
            font=ctk.CTkFont(size=13), text_color="#64748b"
        ).pack(pady=(0, 30))

        # Username Input
        ctk.CTkLabel(
            card, text="USERNAME", 
            font=ctk.CTkFont(size=11, weight="bold"), text_color=("#64748b", "#94a3b8")
        ).pack(anchor="w", padx=45)
        
        self.ent_user = ctk.CTkEntry(
            card, placeholder_text="admin", width=340, height=48,
            corner_radius=8, border_width=1, border_color=("#cbd5e1", "#475569"),
            fg_color=("#f8fafc", "#0f172a"), text_color=("#0f172a", "white"),
            font=ctk.CTkFont(size=14)
        )
        self.ent_user.pack(pady=(5, 20), padx=45)
        
        # Password Input
        ctk.CTkLabel(
            card, text="PASSWORD", 
            font=ctk.CTkFont(size=11, weight="bold"), text_color=("#64748b", "#94a3b8")
        ).pack(anchor="w", padx=45)
        
        self.ent_pass = ctk.CTkEntry(
            card, placeholder_text="••••••••", width=340, height=48, show="•",
            corner_radius=8, border_width=1, border_color=("#cbd5e1", "#475569"),
            fg_color=("#f8fafc", "#0f172a"), text_color=("#0f172a", "white"),
            font=ctk.CTkFont(size=14)
        )
        self.ent_pass.pack(pady=(5, 10), padx=45)
        
        # Error text
        self.lbl_error = ctk.CTkLabel(card, text="", text_color="#ef4444", font=ctk.CTkFont(size=12))
        self.lbl_error.pack(pady=(0, 10))

        # Forgot Password link
        ctk.CTkButton(
            card, text="Forgot Password?",
            width=340, height=28,
            fg_color="transparent",
            text_color=("#64748b", "#94a3b8"),
            hover_color=("#f1f5f9", "#1e293b"),
            font=ctk.CTkFont(size=12),
            command=self._show_forgot_password
        ).pack(pady=(0, 4), padx=45)

        # Submit Button
        self.btn_login = ctk.CTkButton(
            card, text="Sign In \u2192", width=340, height=50, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=15, weight="bold"),
            fg_color="#f97316", hover_color="#ea580c",
            command=self._do_login
        )
        self.btn_login.pack(pady=(10, 45), padx=45)
        
        self.ent_pass.bind("<Return>", lambda e: self._do_login())
        self.ent_user.bind("<Return>", lambda e: self.ent_pass.focus())

    def _do_login(self):
        user = self.ent_user.get().strip()
        pwd = self.ent_pass.get().strip()
        
        if not user or not pwd:
            self.lbl_error.configure(text="Please enter credentials")
            return
            
        self.lbl_error.configure(text="Authenticating...", text_color="#3b82f6")
        self.btn_login.configure(state="disabled")
        
        try:
            user_data = self.db.authenticate(user, pwd)
            if user_data:
                self.on_success(user_data)
            else:
                self.lbl_error.configure(text="Invalid credentials", text_color="#ef4444")
                self.btn_login.configure(state="normal")
        except Exception as e:
            self.lbl_error.configure(text=f"Error: {e}", text_color="#ef4444")
            self.btn_login.configure(state="normal")

    def _show_forgot_password(self):
        """Open a modal to reset password via security questions."""
        modal = ctk.CTkToplevel(self)
        modal.title("Reset Password")
        modal.geometry("480x680")
        modal.resizable(False, True)
        modal.transient(self.winfo_toplevel())
        modal.grab_set()
        modal.configure(fg_color=("#f8fafc", "#0f172a"))
        modal.lift()

        # Scrollable container so nothing gets clipped
        scroll = ctk.CTkScrollableFrame(modal, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=0, pady=0)

        # Header
        ctk.CTkLabel(
            scroll, text="🔒  Reset Password",
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=22, weight="bold"),
            text_color="#f97316"
        ).pack(pady=(30, 4))
        ctk.CTkLabel(
            scroll, text="Select the account and answer security questions to reset.",
            font=ctk.CTkFont(size=12), text_color="#64748b"
        ).pack(pady=(0, 16))

        # ── Account Selector ──────────────────────────────────────────────
        acct_frame = ctk.CTkFrame(scroll, fg_color=("#f1f5f9", "#1e293b"), corner_radius=12,
                                   border_width=1, border_color=("#e2e8f0", "#334155"))
        acct_frame.pack(fill="x", padx=30, pady=(0, 14))

        ctk.CTkLabel(acct_frame, text="SELECT ACCOUNT TO RESET",
            font=ctk.CTkFont(size=11, weight="bold"), text_color=("#64748b", "#94a3b8")
        ).pack(anchor="w", padx=20, pady=(14, 6))

        var_acct = ctk.StringVar(value="Admin")
        seg = ctk.CTkSegmentedButton(
            acct_frame,
            values=["Admin", "Office (srijan123)"],
            variable=var_acct,
            selected_color="#f97316",
            selected_hover_color="#ea580c",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        seg.pack(fill="x", padx=20, pady=(0, 10))

        # Live label showing which username will be changed
        lbl_acct_info = ctk.CTkLabel(
            acct_frame,
            text="→ Will change password for:  admin",
            font=ctk.CTkFont(size=11, weight="bold"), text_color="#f97316"
        )
        lbl_acct_info.pack(anchor="w", padx=20, pady=(0, 12))

        def _on_acct_change(*_):
            uname = "admin" if var_acct.get() == "Admin" else "srijan123"
            lbl_acct_info.configure(text=f"→ Will change password for:  {uname}")
        var_acct.trace_add("write", _on_acct_change)

        # Card frame
        card = ctk.CTkFrame(
            scroll,
            fg_color=("#ffffff", "#1e293b"),
            corner_radius=14,
            border_width=1, border_color=("#e2e8f0", "#334155")
        )
        card.pack(fill="x", padx=30, pady=0)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=24, pady=20)

        # New password
        ctk.CTkLabel(inner, text="NEW PASSWORD",
            font=ctk.CTkFont(size=11, weight="bold"), text_color=("#64748b", "#94a3b8"),
            anchor="w"
        ).pack(fill="x")
        ent_new_pw = ctk.CTkEntry(
            inner, placeholder_text="Enter new password", height=42, show="•",
            corner_radius=8, border_width=1, border_color=("#cbd5e1", "#475569"),
            font=ctk.CTkFont(size=13)
        )
        ent_new_pw.pack(fill="x", pady=(4, 14))

        ctk.CTkLabel(inner, text="CONFIRM NEW PASSWORD",
            font=ctk.CTkFont(size=11, weight="bold"), text_color=("#64748b", "#94a3b8"),
            anchor="w"
        ).pack(fill="x")
        ent_confirm_pw = ctk.CTkEntry(
            inner, placeholder_text="Re-enter new password", height=42, show="•",
            corner_radius=8, border_width=1, border_color=("#cbd5e1", "#475569"),
            font=ctk.CTkFont(size=13)
        )
        ent_confirm_pw.pack(fill="x", pady=(4, 18))

        # Divider
        ctk.CTkFrame(inner, height=1, fg_color=("#e2e8f0", "#334155")).pack(fill="x", pady=(0, 14))

        # Security Q1
        ctk.CTkLabel(inner, text="SECURITY QUESTION 1",
            font=ctk.CTkFont(size=11, weight="bold"), text_color="#c2410c",
            anchor="w"
        ).pack(fill="x")
        ctk.CTkLabel(inner, text="What is the institution opening date? (DD/MM/YYYY)",
            font=ctk.CTkFont(size=12), text_color=("#334155", "#cbd5e1"),
            anchor="w"
        ).pack(fill="x", pady=(2, 4))
        ent_q1 = ctk.CTkEntry(
            inner, placeholder_text="DD/MM/YYYY", height=42,
            corner_radius=8, border_width=1, border_color=("#cbd5e1", "#475569"),
            font=ctk.CTkFont(size=13)
        )
        ent_q1.pack(fill="x", pady=(0, 14))

        # Security Q2
        ctk.CTkLabel(inner, text="SECURITY QUESTION 2",
            font=ctk.CTkFont(size=11, weight="bold"), text_color="#c2410c",
            anchor="w"
        ).pack(fill="x")
        ctk.CTkLabel(inner, text="What is the bank code of Srijan Institution?",
            font=ctk.CTkFont(size=12), text_color=("#334155", "#cbd5e1"),
            anchor="w"
        ).pack(fill="x", pady=(2, 4))
        ent_q2 = ctk.CTkEntry(
            inner, placeholder_text="Bank code", height=42,
            corner_radius=8, border_width=1, border_color=("#cbd5e1", "#475569"),
            font=ctk.CTkFont(size=13)
        )
        ent_q2.pack(fill="x", pady=(0, 4))

        # Status label
        lbl_status = ctk.CTkLabel(inner, text="",
            font=ctk.CTkFont(size=12), anchor="w"
        )
        lbl_status.pack(fill="x", pady=(10, 0))

        # Submit button
        def _do_reset():
            new_pw  = ent_new_pw.get().strip()
            confirm = ent_confirm_pw.get().strip()
            ans1    = ent_q1.get().strip().replace(" ", "")
            ans2    = ent_q2.get().strip()

            # Resolve which username to change
            target_username = "admin" if var_acct.get() == "Admin" else "srijan123"

            # Validation
            if not new_pw or not confirm:
                lbl_status.configure(text="⚠  Please enter the new password.", text_color="#f97316")
                return
            if new_pw != confirm:
                lbl_status.configure(text="✖  Passwords do not match.", text_color="#ef4444")
                return
            if len(new_pw) < 6:
                lbl_status.configure(text="⚠  Password must be at least 6 characters.", text_color="#f97316")
                return

            # Verify security answers
            correct_q1 = "20/03/2020"
            correct_q2 = "0425"
            if ans1 != correct_q1:
                lbl_status.configure(text="✖  Incorrect answer for Question 1.", text_color="#ef4444")
                return
            if ans2 != correct_q2:
                lbl_status.configure(text="✖  Incorrect answer for Question 2.", text_color="#ef4444")
                return

            # Change the password in the DB for the selected user
            try:
                success = self.db.change_password(target_username, new_pw)
                if success:
                    lbl_status.configure(
                        text=f"✔  Password for '{target_username}' changed successfully!",
                        text_color="#10b981"
                    )
                    modal.after(1800, modal.destroy)
                else:
                    lbl_status.configure(
                        text=f"✖  Account '{target_username}' not found.",
                        text_color="#ef4444"
                    )
            except Exception as e:
                lbl_status.configure(text=f"✖  Error: {e}", text_color="#ef4444")

        ctk.CTkButton(
            card, text="🔒  Reset Password",
            height=46, corner_radius=8,
            font=ctk.CTkFont(family="Segoe UI Variable Display", size=14, weight="bold"),
            fg_color="#f97316", hover_color="#ea580c",
            command=_do_reset
        ).pack(fill="x", padx=24, pady=(10, 24))

        ctk.CTkButton(
            scroll, text="Cancel",
            height=34, width=120, corner_radius=8,
            fg_color="transparent", border_width=1,
            border_color=("#cbd5e1", "#334155"),
            text_color="#64748b",
            font=ctk.CTkFont(size=12),
            command=modal.destroy
        ).pack(pady=(12, 20))
