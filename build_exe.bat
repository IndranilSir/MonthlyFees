@echo off
setlocal
python -m pip install --upgrade pip
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PaymentReminderIkon payment_reminder.py
echo.
echo Build complete. Find the EXE in the dist folder.
pause
