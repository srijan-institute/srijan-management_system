# -*- mode: python ; coding: utf-8 -*-
# ============================================================
# Srijan Student Management System — PyInstaller Spec File
# Run:  pyinstaller srijan.spec
# ============================================================

import sys
import os
from pathlib import Path

block_cipher = None

# ── All hidden imports ────────────────────────────────────────
hiddenimports = [
    # GUI
    'customtkinter',
    'tkinter',
    'tkinter.ttk',
    'tkinter.messagebox',
    'tkinter.filedialog',
    'tkinter.font',
    # PIL / Pillow
    'PIL',
    'PIL._tkinter_finder',
    'PIL.Image',
    'PIL.ImageTk',
    'PIL.ImageDraw',
    'PIL.ImageFont',
    # Database
    'mysql',
    'mysql.connector',
    'mysql.connector.pooling',
    'mysql.connector.errors',
    'psycopg2',
    'psycopg2.extras',
    'psycopg2.pool',
    'psycopg2._psycopg',
    # PDF
    'reportlab',
    'reportlab.pdfgen',
    'reportlab.pdfgen.canvas',
    'reportlab.lib',
    'reportlab.lib.pagesizes',
    'reportlab.lib.colors',
    'reportlab.lib.units',
    'reportlab.lib.styles',
    'reportlab.lib.enums',
    'reportlab.platypus',
    'reportlab.platypus.tables',
    # Calendar
    'tkcalendar',
    'babel',
    'babel.numbers',
    'babel.dates',
    'babel.core',
    # Standard lib
    'threading',
    'webbrowser',
    'subprocess',
    'hashlib',
    'csv',
    'os',
    'sys',
    'uuid',
    'datetime',
    'decimal',
    'json',
    'time',
    'traceback',
    'itertools',
    'collections',
    # App views
    'views.login',
    'views.dashboard',
    'views.add_student',
    'views.student_directory',
    'views.fee_records',
    'views.installment_status',
    'views.installment_manager',
    'views.invoice_generator',
    'views.invoice_records',
    'views.reminders',
    'views.defaulters',
    'views.danger_zone',
    'views.inquiries',
    'views.advance_bookings',
    'views.academic_records',
    'views.staff_management',
    'views.sync_monitor',
    # App utils
    'utils.canvas_charts',
    'utils.animator',
    'utils.loader',
    'utils.toast',
    'utils.toast_notifications',
    'utils.fee_calculator',
    'utils.invoice_pdf_generator',
    'utils.receipt_generator',
    'utils.report_card_generator',
    'utils.path_utils',
    'utils.exporter',
    'utils.importer',
    # Core modules
    'database_manager',
    'local_db_manager',
    'sync_worker',
]

# ── Data files to bundle ──────────────────────────────────────
datas = [
    ('assets',       'assets'),       # logo.png, logo.ico, qr.jpeg, bg
    ('utils',        'utils'),        # all util scripts
    ('views',        'views'),        # all view scripts
    ('invoices',     'invoices'),     # invoices folder (kept empty initially)
    ('staff_receipts', 'staff_receipts'),  # staff receipts folder
    ('report_cards', 'report_cards'),  # generated report card PDFs
    ('README.txt',   '.'),            # user guide alongside exe
]

# ── Analysis ──────────────────────────────────────────────────
a = Analysis(
    ['app.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'scipy',
        'pandas',
        'matplotlib',
        'numpy',
        'IPython',
        'jupyter',
        'notebook',
        'test',
        'unittest',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='Srijan',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,        # No black terminal window — GUI only
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/logo.ico',  # App icon (uses .ico for Windows)
)
