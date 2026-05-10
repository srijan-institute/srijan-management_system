# Srijan Management System — Setup Guide

## What the other device needs BEFORE running the app

---

### Step 1 — Install Python

Download and install **Python 3.11 or newer** from:
👉 https://www.python.org/downloads/

> ⚠️ During installation, **check "Add Python to PATH"** before clicking Install.

---

### Step 2 — Install MySQL Server

Download and install **MySQL Community Server** from:
👉 https://dev.mysql.com/downloads/installer/

During setup:
- Choose **"Developer Default"** or **"Server only"**
- Set the **root password to: `1123`**
  - *(If you use a different password, edit `MYSQL_PASSWORD` at the top of `SETUP.py` before running it)*
- Let it install and start the MySQL service automatically

---

### Step 3 — Run the Setup Script (ONE TIME ONLY)

Open a Command Prompt / Terminal in the project folder and run:

```
python SETUP.py
```

This script will automatically:
- Fix any file naming issues
- Install all required Python packages
- Create the `srijan_db` database in MySQL
- Create all tables
- Add the default admin user

---

### Step 4 — Launch the App

```
python app.py
```

---

## Default Login Credentials

| Field    | Value         |
|----------|---------------|
| Username | `srijan123`   |
| Password | `Srijan@2003` |

---

## Troubleshooting

### ❌ "Access Denied" error during SETUP.py
Your MySQL root password is not `1123`.
- Open `SETUP.py` and change `MYSQL_PASSWORD = "1123"` at the top to your actual password.
- Also update the password in `database_manager.py` and `local_db_manager.py` (search for `"password": "1123"`).

### ❌ "Can't connect to MySQL server" error
- Make sure MySQL is installed and running.
- Open **Services** (Windows key → search "Services") → find **MySQL80** → right-click → Start.

### ❌ "ModuleNotFoundError" when running app.py
Run `SETUP.py` again — a package may have failed to install.

### ❌ App opens but shows a database error popup
The MySQL service may not be running. Start it from Windows Services (MySQL80).

---

## Files Checklist Before Sharing

Make sure these files are present in the project folder:

- `app.py`
- `database_manager.py`
- `local_db_manager.py`
- `sync_worker.py`
- `SETUP.py`  ← this setup script
- `requirements.txt`
- `utils/` folder
- `views/` folder
- `assets/` folder (contains logo.png)
