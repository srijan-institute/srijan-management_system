"""utils/exporter.py — CSV export utility."""

import csv, os
from datetime import datetime
from tkinter import filedialog, messagebox


def export_students_csv(students: list, parent=None) -> bool:
    """Export students list to a CSV file chosen by the user."""
    fpath = filedialog.asksaveasfilename(
        parent=parent,
        defaultextension=".csv",
        filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
        initialfile=f"students_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        title="Export Students to CSV",
    )
    if not fpath:
        return False

    if not students:
        messagebox.showinfo("Export", "No students to export.", parent=parent)
        return False
        
    fieldnames = list(students[0].keys())
    try:
        with open(fpath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for s in students:
                writer.writerow(s)
        messagebox.showinfo("Export Successful", f"Exported to:\n{fpath}", parent=parent)
        return True
    except Exception as e:
        messagebox.showerror("Export Failed", str(e), parent=parent)
        return False
