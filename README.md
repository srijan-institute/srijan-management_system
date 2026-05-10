# 📚 SRIJAN MANAGEMENT SYSTEM — Complete User Guide

> **A Unit of SRJN Education Pvt. Ltd.**
> Director: Navin Rajput

---

## 📋 TABLE OF CONTENTS

1. [System Overview](#system-overview)
2. [How to Start the App](#how-to-start-the-app)
3. [Login Credentials](#login-credentials)
4. [Change Password Guide](#change-password-guide)
5. [Dashboard & Navigation](#dashboard--navigation)
6. [Admission (Adding a Student)](#admission-adding-a-student)
7. [Student Directory](#student-directory)
8. [Advance Bookings](#advance-bookings)
9. [Fee Records & Installments](#fee-records--installments)
10. [Installment Status](#installment-status)
11. [Invoice Generator](#invoice-generator)
12. [Invoice Records](#invoice-records)
13. [Academic Records & Marks](#academic-records--marks)
14. [Inquiries Management](#inquiries-management)
15. [Reminders & Defaulters](#reminders--defaulters)
16. [Staff & Payroll](#staff--payroll)
17. [Sync Monitor (Cloud Backup)](#sync-monitor-cloud-backup)
18. [Danger Zone](#danger-zone)
19. [All Passwords & Credentials](#all-passwords--credentials)
20. [Troubleshooting](#troubleshooting)

---

## 🖥️ System Overview

The **Srijan Management System** is a complete student fee and records management software built for SRJN Education Pvt. Ltd.

### Key Features:
- ✅ Student admissions and fee management
- ✅ Installment scheduling and payment tracking
- ✅ Invoice generation (PDF)
- ✅ Academic marks recording
- ✅ Staff and payroll management
- ✅ **Offline-First** — works without internet
- ✅ **Auto Cloud Sync** — data automatically backs up to cloud (Supabase)
- ✅ Defaulter tracking and reminders
- ✅ Dark mode support

### How Data Works:
```
You add data → Saved INSTANTLY in local MySQL database
                        ↓
              Background sync every 15-30 seconds
                        ↓
              Data pushed to Supabase cloud
                        ↓
              Other devices can download it too
```

**No internet? No problem!** The app works fully offline. When internet comes back, it automatically syncs everything.

---

## 🚀 How to Start the App

### Requirements (must be installed):
- Python 3.10 or above
- MySQL Server running on your computer
- Required Python packages (see below)

### To install packages (run once):
```
pip install customtkinter mysql-connector-python psycopg2-binary tkcalendar reportlab pillow
```

### To start the app:
1. Open a terminal / command prompt
2. Navigate to the app folder
3. Run:
```
python app.py
```

The login screen will appear.

---

## 🔐 Login Credentials

### App Login Screen

| Field    | Value          |
|----------|----------------|
| Username | `srijan123`    |
| Password | `Srijan@2003`  |

> **Note:** This is the main login to open the application.

---

## 🔑 Change Password Guide

### Method 1 — Change App Login Password

If you want to change your login password:

1. Open the app
2. On the **Login Screen**, click **"Forgot Password?"** link
3. You will be asked a **Security Question**:

   > **Question:** "What is the institute's full name?"
   > **Answer:** `SRJN Education`

4. After entering the correct answer, you can set a **new password**
5. Your new password will be saved immediately

> ⚠️ **Important:** After changing, write your new password down somewhere safe. If you forget both the password AND the answer, you will need to reset manually in the database.

---

### Method 2 — Emergency Password Reset (Manual)

If you are completely locked out, run this in your terminal:

```python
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
```

This resets your password back to `Srijan@2003`.

---

## 🧭 Dashboard & Navigation

After login, you will see the **main navigation sidebar** on the left with these sections:

| Menu Item          | What it does                                      |
|--------------------|---------------------------------------------------|
| Admission           | Add a new student to the system                  |
| Student Directory   | View all students, their fees and balance        |
| Advance Bookings    | Students booked for future batches               |
| Fee Records         | Manage student installments and payments         |
| Installment Status  | See all installments — Paid, Due, Overdue        |
| Invoice Generator   | Create a professional PDF invoice                |
| Invoice Records     | View all past invoices                           |
| Academic Records    | Record exam marks for students                   |
| Inquiries           | Track leads and potential students               |
| Reminders           | See upcoming dues                                |
| Defaulters          | List of students who haven't paid                |
| Staff & Payroll     | Manage staff members and their salaries          |
| Sync Monitor        | Check cloud backup status                        |
| Danger Zone         | ⚠️ Delete all data (use with caution)            |

### Top Bar:
- **Academic Year Dropdown** (top right) — switch between years like 2026-2027
- **Notifications** — shows pending reminders
- **Dark Mode Toggle** — switch between light and dark theme (bottom of sidebar)

---

## 👨‍🎓 Admission (Adding a Student)

### How to add a new student:

1. Click **"Admission"** in the sidebar
2. Fill in all required fields:
   - **Student Name** *(required)*
   - **Father's Name** *(required)*
   - **Date of Birth** — use the calendar picker
   - **Phone Number**
   - **Address**
   - **Course** — select from dropdown (10th, 12th, NEET, JEE, etc.)
   - **Subjects** — comma-separated e.g. `Math, Physics, Chemistry`
   - **Gender & Category**
   - **Academic Year** — e.g. `2026-2027`
   - **Course Type** — Annual, Monthly, etc.
   - **Total Course Fee** (₹)
   - **Discount** — enter percentage or flat amount
   - **Number of Installments** — 1 to 8
   - **Admission Date**
3. The installment schedule is **auto-calculated** based on fee and duration
4. Click **"Register Student"**

### What happens automatically:
- A unique **Member ID** is assigned (e.g., `SRJN2610001`)
- Installment schedule is created
- Data is saved locally and synced to cloud in the background

### Advance Booking:
- Check the **"Advance Booking"** toggle if the student is booking a future seat
- These students appear in **Advance Bookings** section
- Later you can **"Admit Now"** to convert them to regular students

### Join from Inquiry:
- If a student was previously added as an **Inquiry**, click **"Join Inquiry"** button
- Search for their name — details will auto-fill in the form

---

## 📋 Student Directory

This is the main list of all admitted students.

### Features:
- **Search** by name, Member ID, phone
- **Filter by Course** — 10th, NEET, JEE, etc.
- **Sort by** — Name, ID, Balance, Admission Date, etc.
- **Double-click** any student to see full details
- **Delete** a student (permanent — also removes all payments)
- **Export to CSV** — download student list as Excel-compatible file
- **Import from CSV** — bulk upload students

### Student Details Popup:
When you double-click a student, you see:
- Personal information
- Financial summary (Total Fee, Paid, Balance)
- Payment history

---

## 📅 Advance Bookings

Students who booked a future seat (not yet fully admitted).

### How to use:
1. During admission, check **"Advance Booking"** toggle
2. Student appears here with their booking amount
3. When they are ready to join, select the student and click **"Admit Now"**
4. Enter the actual course fee and installment plan
5. The advance payment is automatically adjusted in the balance

---

## 💰 Fee Records & Installments

This section lets you **manage installments** for each student.

### To record a payment:

1. Click **"Fee Records"** in sidebar
2. Find the student from the list
3. Click **"Manage Installments"** button
4. You will see their installment schedule
5. Click **"Pay"** next to any installment
6. A payment dialog opens:
   - **Pay Full Amount Now** — pays the whole installment
   - **Partial Payment** — enter a custom amount
   - **Delay** — push the due date to a later date
7. Click **"Confirm Payment"**

### What gets updated:
- Installment marked as PAID / PARTIAL
- Payment record created
- Student's total paid amount updated
- Auto-synced to cloud

---

## 📊 Installment Status

A **full overview of all installments** across all students.

### Color coding:
| Color  | Status   | Meaning                              |
|--------|----------|--------------------------------------|
| 🔴 Red  | OVERDUE  | Due date passed, not yet paid        |
| 🟡 Yellow | DUE SOON | Due within next 3 days             |
| 🔵 Blue | UPCOMING | Future installment not yet due       |
| 🟢 Green | PAID    | Fully paid                           |
| 🟠 Orange | PARTIAL | Partially paid                      |

### How to pay from here:
1. Click on any row to select it
2. Click **"Pay Selected"** button
3. Payment dialog opens — follow same steps as above

### Double-click any row:
- Opens a **full installment history** for that student

---

## 🧾 Invoice Generator

Create a professional PDF invoice for any student.

### Steps:
1. Click **"Invoice Generator"** in sidebar
2. **Search and select a student** by typing their name
3. Fill in:
   - **Invoice Number** (auto-filled, you can change)
   - **Invoice Date** and **Due Date**
   - **Payment Mode** (Online, Cash, UPI, etc.)
   - **Base Amount, Discount, GST %**
4. Student's details are auto-filled — you can edit if needed
5. Click **"Generate & Download Invoice"**
6. PDF is saved and opens automatically

### Send to WhatsApp:
- Click **"Send to WhatsApp"** button
- Opens WhatsApp Web with student's phone number pre-filled

---

## 📁 Invoice Records

View all past invoices.

- See invoice number, student name, amount, date
- **Reprint/Download** any past invoice as PDF

---

## 🎓 Academic Records & Marks

Record exam results for students.

### Record Marks (Tab 1):
1. Click **"Academic Records"** in sidebar
2. In **"Record Marks"** tab:
3. **Type the student name** in the search box — suggestions will appear
4. **Click the student** from dropdown
5. Their subjects are automatically loaded based on their course
6. Enter **marks obtained** and **total marks** for each subject
7. Select **Exam Type** (Mock Test 1, Class Test, Final Exam, etc.)
8. Select **Exam Date**
9. Click **"Save Marks"**

### Bulk Marks Entry (Tab 2):
- Select a **Course** to load all students of that course
- Select **Subject** and **Total Marks**
- Enter marks for each student in the list
- Click **"Save All Marks"**

### Student Performance (Tab 3):
- View full academic history of any student
- Filter by exam type and date
- See subject-wise marks and percentages

---

## 📞 Inquiries Management

Track potential students / leads.

### How to add an inquiry:
1. Click **"Inquiries"** in sidebar
2. Click **"Add Inquiry"**
3. Enter name, phone, interested course, notes
4. Status is set to **"Pending"** by default

### Inquiry Statuses:
- **Pending** — not yet contacted
- **Interested** — showed interest
- **Enrolled** — admitted as student (link from Admission)
- **Not Interested** — dropped

### Converting to Student:
- In **Admission**, click **"Join Inquiry"**
- Search by name — all inquiry details auto-fill
- Complete admission form and register

---

## ⏰ Reminders & Defaulters

### Reminders:
- Shows students whose payment is **due in the next 7 days**
- See student name, phone, amount due, and due date
- Use this to call students before their due date

### Defaulters:
- Shows students who have **overdue payments**
- Red highlighted — payment is past due
- Use this to follow up on pending fees

---

## 👔 Staff & Payroll

Manage teaching and non-teaching staff.

### Add Staff:
1. Click **"Staff & Payroll"** in sidebar
2. Click **"Add Staff Member"**
3. Fill in: Name, Staff ID, Phone, Work Type, Base Salary, Join Date

### Record Salary Payment:
1. Select a staff member
2. Click **"Record Payment"**
3. Enter: Days Worked, Incentive, Bonus, Remarks
4. Total is calculated automatically
5. Click **"Save Payroll"**

### View History:
- See full salary payment history for each staff member

---

## ☁️ Sync Monitor (Cloud Backup)

This shows the **real-time sync status** between your computer and the cloud.

### What you see:
| Field          | Meaning                                        |
|----------------|------------------------------------------------|
| Supabase Status | ONLINE / OFFLINE — is cloud connected?       |
| Local Records   | Total records in your local database          |
| Cloud Records   | Total records in Supabase cloud               |
| Pending Sync    | Records not yet pushed to cloud               |

### Buttons:
- **Refresh Stats** — manually check current counts
- **Force Sync Now** — immediately push all pending records to cloud

### Recent Sync Activity:
- Shows a log of recent PUSH and PULL operations
- Each row shows: Timestamp, Table, Action, Status, Details

### How syncing works:
- Every **15-30 seconds**, the app automatically checks for unsynced records
- When internet reconnects after being offline, it auto-syncs everything
- When you login on a **new device**, it pulls all cloud data to local

---

## ⚠️ Danger Zone

> **Use this with extreme caution. These actions CANNOT be undone.**

### Tab 1 — Wipe All Data:
Deletes **everything** — all students, fees, payments, invoices, marks, staff, payroll, inquiries.

**What is kept safe:** Login credentials (users table)

**How to use:**
1. Enter Username: `srijan123`
2. Enter Password: `Navin@2612` ← **Special Danger Zone password (different from login)**
3. Type exactly: `CONFIRM DELETE`
4. Click **"ERASE ALL STUDENT DATA"**
5. A final confirmation popup appears — click Yes to proceed

Data is deleted from **both local MySQL and Supabase cloud**.

---

### Tab 2 — Wipe Specific Year:
Deletes student data for **one academic year only**.

**How to use:**
1. Select the year from dropdown (e.g., `2025-2026`)
2. Enter Username: `srijan123`
3. Enter Password: `Navin@2612`
4. Type exactly: `CLEAR YEAR`
5. Click **"ERASE SELECTED YEAR DATA"**

---

## 🗝️ All Passwords & Credentials

### 1. App Login Password
| Field              | Value          |
|--------------------|----------------|
| Username           | `srijan123`    |
| Password           | `Srijan@2003`  |
| Purpose            | Open the app   |

---

### 2. Forgot Password — Security Question
| Field              | Value              |
|--------------------|--------------------|
| Question           | What is the institute's full name? |
| Answer             | `SRJN Education`   |
| Purpose            | Reset login password |

---

### 3. Danger Zone Password
| Field              | Value          |
|--------------------|----------------|
| Username           | `srijan123`    |
| Password           | `Navin@2612`   |
| Purpose            | Delete all data (Danger Zone only) |

> ⚠️ **This password is DIFFERENT from the login password.**
> Keep it very safe. Only the director should know this.

---

### 4. MySQL Database (Technical)
| Field     | Value        |
|-----------|--------------|
| Host      | `localhost`  |
| User      | `root`       |
| Password  | `1123`       |
| Database  | `srijan_db`  |

> Only needed if directly accessing MySQL via MySQL Workbench or terminal.

---

### 5. Supabase Cloud (Technical)
| Field     | Value                                          |
|-----------|------------------------------------------------|
| Project   | smhtlscdhbzplzvqdsog                           |
| URL       | aws-1-ap-south-1.pooler.supabase.com           |
| User      | postgres.smhtlscdhbzplzvqdsog                  |
| Password  | `Kryto@Naveen`                                 |

> Only needed for direct cloud database access. The app handles this automatically.

---

## 🔧 Troubleshooting

### Problem: App shows "Database Connection Error"
**Fix:** Make sure MySQL server is running.
- Open **Services** on Windows
- Find **MySQL** and click **Start**

---

### Problem: "Pool Exhausted" error appears
**Fix:** Restart the app. This happens if too many tabs were open simultaneously.
```
Close the app → Wait 5 seconds → python app.py
```

---

### Problem: Sync Monitor shows "OFFLINE"
**Fix:** Check your internet connection. The app still works offline — data will sync when internet returns.

---

### Problem: Student not showing after admission
**Fix:** The student directory may need a refresh.
- Click on **Student Directory** in sidebar again
- Or press the **Refresh** button if available

---

### Problem: Force Sync not working
**Fix:**
1. Check internet connection
2. Open Sync Monitor
3. Click **Refresh Stats** first
4. Then click **Force Sync Now**
5. Wait 30 seconds

---

### Problem: Forgot Danger Zone password
**Fix:** The Danger Zone password is `Navin@2612`. It is hardcoded and cannot be changed through the UI. If it needs to be changed, contact the developer.

---

### Problem: App won't start at all
**Fix:** Run this to check for errors:
```
python app.py
```
Read the error message. Common issues:
- MySQL not running → Start MySQL service
- Missing package → `pip install <package-name>`
- Wrong Python version → Use Python 3.10+

---

## 📱 Multi-Device Usage

The system supports being used on multiple computers.

### How to use on a second computer:

1. Install the app on the second computer (same steps)
2. Make sure MySQL is running
3. Start the app — it will automatically **pull all data from cloud** on first login
4. Both computers will stay in sync every 15-30 seconds

### Important rule:
> Try to avoid making changes on **two different computers at the same time** while both are offline. When they reconnect, there may be ID conflicts.
> 
> Best practice: Keep internet on while working on multiple devices.

---

## 📞 Support

For technical issues, contact the developer who set up this system.

**System Version:** 1.0  
**Database:** MySQL (Local) + Supabase (Cloud)  
**Platform:** Windows 10 / 11  
**Language:** Python 3.10+

---

*© 2026 SRJN Education Pvt. Ltd. — All Rights Reserved*
# srijan-could
#   s r i j a n - c o u l d  
 #   s r i j a n - m a n a g e m e n t _ s y s t e m  
 #   s r i j a n - c o u l d  
 #   s r i j a n - c o u l d  
 