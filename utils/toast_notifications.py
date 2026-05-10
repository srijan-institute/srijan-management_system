import customtkinter as ctk

class ToastNotification:
    def __init__(self, parent):
        self.parent = parent
        self.toast_frame = None

    def _create_toast(self, message, is_error=False):
        if self.toast_frame:
            self.toast_frame.destroy()

        bg_color = "#dc2626" if is_error else "#10b981"
        self.toast_frame = ctk.CTkFrame(
            self.parent,
            fg_color=bg_color,
            corner_radius=8,
            height=50
        )
        # Place it hidden at the bottom right
        self.toast_frame.place(relx=0.98, rely=1.1, anchor="se")

        lbl = ctk.CTkLabel(
            self.toast_frame,
            text=message,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="white"
        )
        lbl.pack(padx=20, pady=10)

        self._animate_in()

    def _animate_in(self, current_rely=1.1):
        if current_rely > 0.95:
            current_rely -= 0.02
            self.toast_frame.place(relx=0.98, rely=current_rely, anchor="se")
            self.parent.after(20, lambda: self._animate_in(current_rely))
        else:
            self.parent.after(3000, self._animate_out)

    def _animate_out(self, current_rely=0.95):
        if self.toast_frame and current_rely < 1.1:
            current_rely += 0.02
            self.toast_frame.place(relx=0.98, rely=current_rely, anchor="se")
            self.parent.after(20, lambda: self._animate_out(current_rely))
        elif self.toast_frame:
            self.toast_frame.destroy()
            self.toast_frame = None

    def show_success(self, message="🟢 Connected: Data Synced to Cloud"):
        self._create_toast(message, is_error=False)

    def show_error(self, message="🔴 Offline: Data Saved Locally"):
        self._create_toast(message, is_error=True)
