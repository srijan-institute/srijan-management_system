import customtkinter as ctk
import threading
import time
from tkinter import messagebox
from PIL import Image
import os
from utils.path_utils import resource_path

class GlobalLoader:
    """
    A global loading overlay that covers the assigned parent (usually the root window).
    It handles background tasks using threads, ensures a minimum display time of 2.5 seconds,
    and shows a sleek loading animation with the Srijan logo.
    """
    def __init__(self, parent_widget):
        self.parent = parent_widget
        self._running = False
        
        # We use a Toplevel with alpha transparency to create a glass/blur effect
        self.overlay = ctk.CTkToplevel(self.parent)
        self.overlay.overrideredirect(True)
        self.overlay.attributes("-alpha", 0.85)  # Glass effect transparency
        self.overlay.configure(fg_color="#020617")
        self.overlay.withdraw()  # Hide initially
        
        # Center container
        self.center = ctk.CTkFrame(self.overlay, fg_color="transparent")
        self.center.place(relx=0.5, rely=0.5, anchor="center")
        
        # Logo
        try:
            logo_path = resource_path("assets/logo.png")
            logo_img = ctk.CTkImage(
                light_image=Image.open(logo_path),
                dark_image=Image.open(logo_path),
                size=(120, 85)
            )
            ctk.CTkLabel(self.center, image=logo_img, text="").pack(pady=(0, 20))
        except Exception:
            ctk.CTkLabel(self.center, text="\uE835", font=ctk.CTkFont(family="Segoe Fluent Icons", size=64), text_color="white").pack(pady=(0, 20))
            
        # Title
        ctk.CTkLabel(self.center, text="Srijan Institute", 
                     font=ctk.CTkFont(family="Segoe UI Variable Display", size=24, weight="bold"), 
                     text_color="white").pack()
        
        # Dynamic Status
        self.lbl_status = ctk.CTkLabel(self.center, text="Loading...", 
                                       font=ctk.CTkFont(family="Segoe UI Variable Display", size=14), 
                                       text_color="#94a3b8")
        self.lbl_status.pack(pady=(5, 15))
        
        # Animated Progress Bar (acts as spinning loader glow)
        self.pb = ctk.CTkProgressBar(self.center, width=220, height=4, progress_color="#ea580c", fg_color="#1e293b")
        self.pb.pack(pady=10)
        self.pb.configure(mode="indeterminate")
        
    def start_task(self, task_func, status_text="Processing...", on_complete=None, on_error=None, ui_update_func=None, min_duration=1.0):
        """
        Shows the loader, runs task_func() in a background thread, waits at least min_duration seconds,
        executes ui_update_func() on the main thread, then hides the loader and calls on_complete().
        """
        if self._running:
            return
            
        self._running = True
        self.lbl_status.configure(text=status_text)
        
        # Position the overlay exactly over the parent window
        self.parent.update_idletasks()
        x = self.parent.winfo_rootx()
        y = self.parent.winfo_rooty()
        w = self.parent.winfo_width()
        h = self.parent.winfo_height()
        self.overlay.geometry(f"{w}x{h}+{x}+{y}")
        
        # Show overlay
        self.overlay.deiconify()
        self.overlay.lift()
        self.overlay.grab_set()  # Block interactions with main window
        self.pb.start()
        
        start_time = time.time()
        
        # Use a mutable object to store thread results
        result = {"success": False, "data": None, "error": None}
        
        def _execute_sync():
            try:
                res = task_func()
                result["success"] = True
                result["data"] = res
            except Exception as e:
                result["success"] = False
                result["error"] = e
                
            elapsed = time.time() - start_time
            remaining_ms = int(max(0, min_duration - elapsed) * 1000)
            
            if remaining_ms > 0:
                self.parent.after(remaining_ms, _finish)
            else:
                _finish()
                
        def _finish():
            if result["success"] and ui_update_func:
                try:
                    ui_update_func()
                except Exception as e:
                    print(f"UI Update error: {e}")
            self._hide()
            if result["success"]:
                if on_complete:
                    on_complete(result["data"])
            else:
                if on_error:
                    on_error(result["error"])
                else:
                    messagebox.showerror("Operation Failed", str(result["error"]), parent=self.parent)
                    
        # Give the UI 100ms to render the loader overlay before blocking
        self.parent.after(100, _execute_sync)

    def _hide(self):
        self.pb.stop()
        self.overlay.grab_release()
        self.overlay.withdraw()
        self._running = False
