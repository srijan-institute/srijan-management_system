"""
utils/animator.py
-----------------
Smooth view-transition animations using a top progress bar sweep.
Works entirely with CustomTkinter's after() scheduler — no threads.
"""

import customtkinter as ctk
import math
from utils.path_utils import resource_path

def cubic_bezier_ease_in_out(t: float) -> float:
    """
    Approximation of CSS cubic-bezier(0.4, 0.0, 0.2, 1) for an Apple-like smooth feel.
    """
    if t < 0.5:
        return 4 * t * t * t
    else:
        return 1 - math.pow(-2 * t + 2, 3) / 2

class TransitionBar:
    """
    Loading splash screen that masks data-fetching delays.
    Displays the Srijan logo and an indeterminate progress bar.
    """
    def __init__(self, parent: ctk.CTkFrame):
        self.parent = parent
        self.curtain = ctk.CTkFrame(parent, fg_color="#0f172a", corner_radius=0)
        
        # Center content
        center = ctk.CTkFrame(self.curtain, fg_color="transparent")
        center.place(relx=0.5, rely=0.5, anchor="center")
        
        try:
            from PIL import Image
            import os
            logo_path = resource_path("assets/logo.png")
            logo_img = ctk.CTkImage(
                light_image=Image.open(logo_path),
                dark_image=Image.open(logo_path),
                size=(120, 85)
            )
            ctk.CTkLabel(center, image=logo_img, text="").pack(pady=(0, 15))
        except Exception:
            ctk.CTkLabel(center, text="\uE835", font=ctk.CTkFont(family="Segoe Fluent Icons", size=48), text_color="white").pack(pady=(0, 15))
            
        ctk.CTkLabel(center, text="Srijan Institute", font=ctk.CTkFont(family="Segoe UI Variable Display", size=20, weight="bold"), text_color="white").pack()
        ctk.CTkLabel(center, text="Loading data...", font=ctk.CTkFont(family="Segoe UI Variable Display", size=12), text_color="#94a3b8").pack(pady=5)
        
        self.pb = ctk.CTkProgressBar(center, width=200, height=4, progress_color="#c2410c", fg_color="#1e293b")
        self.pb.pack(pady=15)
        self.pb.configure(mode="indeterminate")
        
        self._running = False

    def animate(self, on_midpoint=None, on_finish=None):
        if self._running:
            return
        self._running = True
        
        # Show curtain fully
        self.curtain.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.curtain.lift()
        self.pb.start()
        
        # Force UI update to show the loading screen
        self.parent.update()
        
        def _do_work():
            # Swap frames
            if on_midpoint:
                try: on_midpoint()
                except: pass
            
            # The refresh happens here which might block the thread slightly
            # We wrap it in another after to ensure midpoint UI is drawn if needed
            def _finish_work():
                if on_finish:
                    try: on_finish()
                    except: pass
                
                # Minimum artificial delay so the user sees the animation
                self.parent.after(200, self._hide)
                
            self.parent.after(50, _finish_work)
            
        self.parent.after(50, _do_work)

    def _hide(self):
        self.pb.stop()
        self.curtain.place_forget()
        self._running = False
