@echo off
echo ============================================================
echo   SRIJAN MANAGEMENT SYSTEM — EXE Builder
echo   A Unit of SRJN Education Pvt. Ltd.
echo ============================================================
echo.

:: Step 1: Check PyInstaller is installed
echo [1/4] Checking PyInstaller...
pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    pip install pyinstaller
)
echo     PyInstaller OK.
echo.

:: Step 2: Clean old build files
echo [2/4] Cleaning old build files...
if exist "build" rmdir /s /q "build"
if exist "dist\Srijan.exe" del /f /q "dist\Srijan.exe"
echo     Cleaned.
echo.

:: Step 3: Make sure invoices and staff_receipts folders exist
echo [3/4] Preparing folders...
if not exist "invoices" mkdir invoices
if not exist "staff_receipts" mkdir staff_receipts
echo     Folders ready.
echo.

:: Step 4: Build the EXE
echo [4/4] Building EXE (this takes 2-5 minutes)...
echo.
python -m PyInstaller srijan.spec --noconfirm --clean

echo.
if exist "dist\Srijan.exe" (
    echo ============================================================
    echo   SUCCESS! EXE created at:
    echo   dist\Srijan.exe
    echo ============================================================
    echo.
    echo   IMPORTANT: MySQL must be running on the target computer.
    echo   Copy the entire "dist" folder contents to deploy.
    echo ============================================================
) else (
    echo ============================================================
    echo   BUILD FAILED. Check the errors above.
    echo ============================================================
)

pause
