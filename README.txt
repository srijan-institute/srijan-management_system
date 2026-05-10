================================================================================
        SRIJAN MANAGEMENT SYSTEM — COMPLETE USER GUIDE
        A Unit of SRJN Education Pvt. Ltd.
        Director: Navin Rajput
================================================================================

TABLE OF CONTENTS
-----------------
  1.  System Overview
  2.  How to Start the App
  3.  Login Credentials
  4.  Change Password Guide
  5.  Dashboard & Navigation
  6.  Admission (Adding a Student)
  7.  Student Directory
  8.  Advance Bookings
  9.  Fee Records & Installments
  10. Installment Status
  11. Invoice Generator
  12. Invoice Records
  13. Academic Records & Marks
  14. Inquiries Management
  15. Reminders & Defaulters
  16. Staff & Payroll
  17. Sync Monitor (Cloud Backup)
  18. Danger Zone
  19. ALL PASSWORDS & CREDENTIALS (Quick Reference)
  20. Troubleshooting
  21. Multi-Device Usage

================================================================================
1. SYSTEM OVERVIEW
================================================================================

The Srijan Management System is a complete student fee and records management
software built for SRJN Education Pvt. Ltd.

KEY FEATURES:
  - Student admissions and fee management
  - Installment scheduling and payment tracking
  - Invoice generation (PDF)
  - Academic marks recording
  - Staff and payroll management
  - Offline-First: works without internet
  - Auto Cloud Sync: data automatically backs up to cloud (Supabase)
  - Defaulter tracking and reminders
  - Dark mode support

HOW DATA WORKS:
  You add data
       |
       v
  Saved INSTANTLY in local MySQL (your computer)
       |
       v
  Background sync every 15-30 seconds
       |
       v
  Data pushed to Supabase cloud (internet backup)
       |
       v
  Other devices can download it too

No internet? No problem! The app works fully offline.
When internet comes back, it automatically syncs everything.

================================================================================
2. HOW TO START THE APP
================================================================================

REQUIREMENTS (must be installed):
  - Python 3.10 or above
  - MySQL Server running on your computer
  - Required Python packages

TO INSTALL PACKAGES (run once in terminal):
  pip install customtkinter mysql-connector-python psycopg2-binary tkcalendar reportlab pillow

TO START THE APP:
  1. Open a terminal / command prompt
  2. Go to the app folder
  3. Run:    python app.py
  4. The login screen will appear

================================================================================
3. LOGIN CREDENTIALS
================================================================================

  Username  :  srijan123
  Password  :  Srijan@2003

This is the main login to open the application.

================================================================================
4. CHANGE PASSWORD GUIDE
================================================================================

METHOD 1 — Change via "Forgot Password" on Login Screen:
  1. On the Login Screen, click "Forgot Password?" link
  2. A Security Question will appear:

       Question : What is the institute's full name?
       Answer   : SRJN Education

  3. After entering correct answer, type your new password
  4. Click Save — your password is updated immediately

  IMPORTANT: Write your new password somewhere safe.
             If you forget both password AND the answer,
             use Method 2 below.

METHOD 2 — Emergency Reset via Terminal:
  If you are completely locked out, run this command in terminal:

      python -c "
      import mysql.connector, hashlib
      conn = mysql.connector.connect(host='localhost', user='root', password='1123', database='srijan_db')
      cur = conn.cursor()
      new_pw = hashlib.sha256('Srijan@2003'.encode()).hexdigest()
      cur.execute(\"UPDATE users SET password_hash = %s WHERE username = 'srijan123'\", (new_pw,))
      conn.commit()
      print('Password reset to: Srijan@2003')
      cur.close(); conn.close()
      "

  This resets your login password back to:  Srijan@2003

================================================================================
5. DASHBOARD & NAVIGATION
================================================================================

After login, you will see the sidebar on the left with these sections:

  Admission          -> Add a new student to the system
  Student Directory  -> View all students, their fees and balance
  Advance Bookings   -> Students booked for future batches
  Fee Records        -> Manage student installments and payments
  Installment Status -> See all installments: Paid, Due, Overdue
  Invoice Generator  -> Create a professional PDF invoice
  Invoice Records    -> View all past invoices
  Academic Records   -> Record exam marks for students
  Inquiries          -> Track leads and potential students
  Reminders          -> See upcoming dues
  Defaulters         -> List of students who have not paid
  Staff & Payroll    -> Manage staff members and their salaries
  Sync Monitor       -> Check cloud backup status
  Danger Zone        -> Delete all data (use with extreme caution)

TOP BAR:
  - Academic Year Dropdown (top right) — switch between years like 2026-2027
  - Notifications — shows pending reminders
  - Dark Mode Toggle — switch between light and dark theme (sidebar bottom)

================================================================================
6. ADMISSION (ADDING A STUDENT)
================================================================================

HOW TO ADD A NEW STUDENT:
  1. Click "Admission" in the sidebar
  2. Fill in all required fields:
       - Student Name         (required)
       - Father's Name        (required)
       - Date of Birth        (use calendar picker)
       - Phone Number
       - Address
       - Course               (select: 10th, 12th, NEET, JEE, etc.)
       - Subjects             (comma-separated e.g. Math, Physics, Chemistry)
       - Gender & Category
       - Academic Year        (e.g. 2026-2027)
       - Course Type          (Annual, Monthly, etc.)
       - Total Course Fee     (in Rupees)
       - Discount             (flat amount)
       - Number of Installments (1 to 8)
       - Admission Date
  3. Installment schedule is auto-calculated
  4. Click "Register Student"

WHAT HAPPENS AUTOMATICALLY:
  - A unique Member ID is assigned (e.g., SRJN2610001)
  - Installment schedule is created
  - Data is saved locally and synced to cloud in background

ADVANCE BOOKING:
  - Check the "Advance Booking" toggle if student is booking a future seat
  - These students appear in Advance Bookings section
  - Later click "Admit Now" to convert them to regular students

JOIN FROM INQUIRY:
  - If student was added as Inquiry before, click "Join Inquiry" button
  - Search by name — details auto-fill in the form
  - Complete remaining details and register

================================================================================
7. STUDENT DIRECTORY
================================================================================

Main list of all admitted students.

FEATURES:
  - Search by name, Member ID, phone
  - Filter by Course (10th, NEET, JEE, etc.)
  - Sort by Name, ID, Balance, Admission Date
  - Double-click any student to see full details
  - Delete a student (permanent — removes all payments too)
  - Export to CSV — download student list
  - Import from CSV — bulk upload students

STUDENT DETAILS POPUP (double-click):
  - Personal information
  - Financial summary: Total Fee, Amount Paid, Balance
  - Full payment history

================================================================================
8. ADVANCE BOOKINGS
================================================================================

Students who booked a future seat (not yet fully admitted).

HOW TO USE:
  1. During admission, check "Advance Booking" toggle
  2. Student appears in Advance Bookings list
  3. When ready to join, click "Admit Now"
  4. Enter actual course fee and installment plan
  5. Advance payment is automatically adjusted in balance

================================================================================
9. FEE RECORDS & INSTALLMENTS
================================================================================

HOW TO RECORD A PAYMENT:
  1. Click "Fee Records" in sidebar
  2. Find the student from the list
  3. Click "Manage Installments" button
  4. Click "Pay" next to any installment
  5. Payment dialog opens — choose:
       Full Payment   -> pays the whole installment
       Partial        -> enter a custom amount
       Delay          -> push due date to a later date
  6. Click "Confirm Payment"

WHAT GETS UPDATED:
  - Installment marked as PAID or PARTIAL
  - Payment record created
  - Student's total paid amount updated
  - Auto-synced to cloud

================================================================================
10. INSTALLMENT STATUS
================================================================================

Full overview of all installments across ALL students.

COLOR CODING:
  RED (OVERDUE)   -> Due date passed, not yet paid
  YELLOW (DUE SOON) -> Due within next 3 days
  BLUE (UPCOMING) -> Future installment, not yet due
  GREEN (PAID)    -> Fully paid
  ORANGE (PARTIAL)-> Partially paid

HOW TO PAY FROM HERE:
  1. Click on any row to select it
  2. Click "Pay Selected" button
  3. Payment dialog opens

DOUBLE-CLICK any row -> Opens full installment history for that student

================================================================================
11. INVOICE GENERATOR
================================================================================

STEPS TO CREATE INVOICE:
  1. Click "Invoice Generator" in sidebar
  2. Type student name in search box -> suggestions appear
  3. Click the student from dropdown
  4. Fill in:
       - Invoice Number (auto-filled, editable)
       - Invoice Date and Due Date
       - Payment Mode (Online, Cash, UPI, etc.)
       - Base Amount, Discount, GST percentage
  5. Student details are auto-filled (editable)
  6. Click "Generate & Download Invoice"
  7. PDF is saved and opens automatically

SEND TO WHATSAPP:
  - Click "Send to WhatsApp" button
  - Opens WhatsApp Web with student's phone number pre-filled

================================================================================
12. INVOICE RECORDS
================================================================================

View all past invoices.
  - See invoice number, student name, amount, date
  - Reprint or Download any past invoice as PDF

================================================================================
13. ACADEMIC RECORDS & MARKS
================================================================================

RECORD MARKS (Tab 1 — Individual):
  1. Click "Academic Records" in sidebar
  2. Type student name in search box -> suggestions appear
  3. Click the student from the list
  4. Their subjects auto-load based on their course
  5. Enter marks obtained and total marks for each subject
  6. Select Exam Type (Mock Test 1, Class Test, Final Exam, etc.)
  7. Select Exam Date
  8. Click "Save Marks"

BULK MARKS ENTRY (Tab 2 — Whole Class):
  1. Select a Course to load all students of that course
  2. Select Subject and Total Marks
  3. Enter marks for each student
  4. Click "Save All Marks"

STUDENT PERFORMANCE (Tab 3):
  - View full academic history of any student
  - Filter by exam type and date
  - See subject-wise marks and percentages

================================================================================
14. INQUIRIES MANAGEMENT
================================================================================

HOW TO ADD AN INQUIRY:
  1. Click "Inquiries" in sidebar
  2. Click "Add Inquiry"
  3. Enter name, phone, interested course, notes
  4. Status is set to "Pending" by default

INQUIRY STATUSES:
  Pending        -> Not yet contacted
  Interested     -> Showed interest
  Enrolled       -> Admitted as student
  Not Interested -> Dropped

CONVERTING TO STUDENT:
  - In Admission, click "Join Inquiry"
  - Search by name — inquiry details auto-fill
  - Complete admission form and register

================================================================================
15. REMINDERS & DEFAULTERS
================================================================================

REMINDERS:
  - Shows students whose payment is due in next 7 days
  - See: name, phone, amount due, due date
  - Use this to call students before their due date

DEFAULTERS:
  - Shows students with overdue payments
  - Highlighted in red
  - Use this to follow up on pending fees

================================================================================
16. STAFF & PAYROLL
================================================================================

ADD STAFF MEMBER:
  1. Click "Staff & Payroll" in sidebar
  2. Click "Add Staff Member"
  3. Fill in: Name, Staff ID, Phone, Work Type, Base Salary, Join Date

RECORD SALARY PAYMENT:
  1. Select a staff member
  2. Click "Record Payment"
  3. Enter: Days Worked, Incentive, Bonus, Remarks
  4. Total is calculated automatically
  5. Click "Save Payroll"

VIEW HISTORY:
  - See full salary payment history for each staff member

================================================================================
17. SYNC MONITOR (CLOUD BACKUP)
================================================================================

Shows real-time sync status between your computer and cloud.

WHAT YOU SEE:
  Supabase Status -> ONLINE / OFFLINE (is cloud connected?)
  Local Records   -> Total records in your local database
  Cloud Records   -> Total records in Supabase cloud
  Pending Sync    -> Records not yet pushed to cloud

BUTTONS:
  Refresh Stats   -> Manually check current counts
  Force Sync Now  -> Immediately push all pending records to cloud

RECENT SYNC ACTIVITY LOG:
  - Shows timestamp, table name, action, status, details
  - Helps you track what was synced and when

HOW SYNCING WORKS:
  - Every 15-30 seconds, app checks for unsynced records
  - When internet reconnects after being offline, auto-syncs everything
  - When you login on a new device, it pulls all cloud data to local

================================================================================
18. DANGER ZONE
================================================================================

*** USE WITH EXTREME CAUTION — ACTIONS CANNOT BE UNDONE ***

TAB 1 — WIPE ALL DATA:
  Deletes EVERYTHING:
    - All students
    - All installments and payments
    - All invoices
    - All academic marks
    - All staff and payroll records
    - All inquiries

  What is KEPT SAFE: Login credentials (you can still log in after)

  HOW TO USE:
    Step 1: Enter Username  ->  srijan123
    Step 2: Enter Password  ->  Navin@2612
             (NOTE: This is a SPECIAL password, different from login!)
    Step 3: Type exactly    ->  CONFIRM DELETE
    Step 4: Click "ERASE ALL STUDENT DATA"
    Step 5: Final confirmation popup -> Click Yes

  Data is deleted from BOTH local MySQL AND Supabase cloud.

TAB 2 — WIPE SPECIFIC YEAR:
  Deletes student data for ONE academic year only.

  HOW TO USE:
    Step 1: Select year from dropdown (e.g. 2025-2026)
    Step 2: Enter Username  ->  srijan123
    Step 3: Enter Password  ->  Navin@2612
    Step 4: Type exactly    ->  CLEAR YEAR
    Step 5: Click "ERASE SELECTED YEAR DATA"

================================================================================
19. ALL PASSWORDS & CREDENTIALS — QUICK REFERENCE
================================================================================

------------------------------------------------------------------------
  PURPOSE               USERNAME      PASSWORD        NOTES
------------------------------------------------------------------------
  App Login             srijan123     Srijan@2003     Main login
  Danger Zone           srijan123     Navin@2612      Delete data only
------------------------------------------------------------------------

FORGOT PASSWORD — SECURITY QUESTION:
  Question : What is the institute's full name?
  Answer   : SRJN Education

MYSQL DATABASE (Technical access):
  Host     : localhost
  User     : root
  Password : 1123
  Database : srijan_db

SUPABASE CLOUD (Technical access):
  Project  : smhtlscdhbzplzvqdsog
  Server   : aws-1-ap-south-1.pooler.supabase.com
  User     : postgres.smhtlscdhbzplzvqdsog
  Password : Kryto@Naveen

------------------------------------------------------------------------
*** KEEP ALL PASSWORDS CONFIDENTIAL ***
*** DANGER ZONE PASSWORD SHOULD ONLY BE KNOWN TO THE DIRECTOR ***
------------------------------------------------------------------------

================================================================================
20. TROUBLESHOOTING
================================================================================

PROBLEM: App shows "Database Connection Error"
  FIX: MySQL server is not running.
       -> Open Windows Services
       -> Find "MySQL" and click Start

PROBLEM: "Pool Exhausted" error appears
  FIX: Restart the app.
       Close app -> Wait 5 seconds -> Run: python app.py

PROBLEM: Sync Monitor shows "OFFLINE"
  FIX: Check internet connection.
       App still works offline. Sync happens when internet returns.

PROBLEM: Student not showing after admission
  FIX: Click "Student Directory" in sidebar again to refresh.

PROBLEM: Force Sync not working
  FIX: 1. Check internet connection
       2. Open Sync Monitor
       3. Click "Refresh Stats" first
       4. Then click "Force Sync Now"
       5. Wait 30 seconds

PROBLEM: Forgot Danger Zone password
  FIX: The Danger Zone password is: Navin@2612
       It cannot be changed through the app UI.
       Contact the developer if it needs to be changed.

PROBLEM: App won't start at all
  FIX: Run python app.py and read the error message.
       Common causes:
         - MySQL not running      -> Start MySQL service
         - Missing Python package -> pip install <package-name>
         - Wrong Python version   -> Use Python 3.10 or above

PROBLEM: Search not showing student suggestions
  FIX: Restart the app. The search uses the local database.
       Make sure MySQL is running.

PROBLEM: Invoice PDF not opening
  FIX: Check if a PDF reader (like Adobe or Foxit) is installed.
       The file is saved in the /invoices/ folder inside the app directory.

================================================================================
21. MULTI-DEVICE USAGE
================================================================================

The system supports multiple computers.

HOW TO USE ON A SECOND COMPUTER:
  1. Install the app on the second computer (same setup steps)
  2. Make sure MySQL is running on that computer
  3. Start the app
  4. It will automatically pull all cloud data on first startup
  5. Both computers stay in sync every 15-30 seconds

IMPORTANT RULE:
  Avoid making changes on TWO different computers at the same time
  while BOTH are offline (no internet).

  When they reconnect, there may be ID conflicts.

  BEST PRACTICE: Keep internet ON while working on multiple devices.

================================================================================
  System Version : 1.0
  Database       : MySQL (Local) + Supabase (Cloud)
  Platform       : Windows 10 / 11
  Language       : Python 3.10+

  (c) 2026 SRJN Education Pvt. Ltd. — All Rights Reserved
================================================================================
