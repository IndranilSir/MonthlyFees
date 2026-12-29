# Payment Reminder of Ikon Computer Education & Training Institute

A Windows desktop fee-management project built with Python, Tkinter and SQLite.

## Features
- Add and update student name, optional phone number and monthly fee.
- Create a monthly fee record with fee month, due date and amount due.
- Record full or partial payments with payment date and amount.
- Payment methods include UPI and NEFT (also Cash / Other).
- Store UPI transaction ID / NEFT UTR reference and optional notes.
- Dashboard totals: active students, billed amount, received amount and outstanding dues.
- Outstanding and overdue fee list, with an in-app reminder popup when the application starts.
- Local SQLite database; no internet connection is needed for ordinary data entry.

## Important payment scope
This application **records** UPI and NEFT payments; it does not process payments or connect to a bank/payment gateway. The institute should verify the credit in its bank account before entering a payment as received. To accept live UPI payments, configure the institute's verified UPI ID/QR separately with its bank or payment provider. NEFT details can be shared with students outside the app.

## Run from source
1. Install Python 3.10 or later on Windows.
2. Open Command Prompt in this folder.
3. Run: `python payment_reminder.py`

The database `ikon_payments.db` is created automatically beside the app. Back it up regularly.

## Build the Windows .exe
1. On a Windows PC, install Python 3.10 or later.
2. Double-click `build_exe.bat` (or run it from Command Prompt).
3. The executable will be created at `dist\PaymentReminderIkon.exe`.
4. Copy the EXE and keep `ikon_payments.db` in the same folder after the first run. The app creates the database automatically if missing.

The EXE is built on Windows because PyInstaller does not reliably cross-compile Windows executables from Linux/macOS.

## Suggested deployment
- Keep the database in a backed-up, access-controlled folder.
- Use one computer at a time for this local SQLite version. For simultaneous use from multiple computers, a central server/database and user login system are recommended.
- Add your institute's official bank account name, account number, IFSC and verified UPI ID/QR only after confirming the details with the bank. These details are intentionally not fabricated or prefilled.
