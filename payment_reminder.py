"""
Payment Reminder of Ikon Computer Education & Training Institute
A local desktop fee-management application using Tkinter + SQLite.

Notes:
- Stores data locally in ikon_payments.db beside the application.
- Supports NEFT and UPI payment records; it does not process or collect payments.
- Reminders are shown inside the app for unpaid/part-paid monthly fees.
"""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime
from pathlib import Path

APP_TITLE = "Payment Reminder of Ikon Computer Education & Training Institute"
DB_PATH = Path(__file__).resolve().with_name("ikon_payments.db")
PAYMENT_METHODS = ("UPI", "NEFT", "Cash", "Other")


def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT DEFAULT '',
            monthly_fee REAL NOT NULL DEFAULT 0,
            active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS fees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
            fee_month TEXT NOT NULL,
            due_date TEXT NOT NULL,
            amount_due REAL NOT NULL,
            UNIQUE(student_id, fee_month)
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fee_id INTEGER NOT NULL REFERENCES fees(id) ON DELETE CASCADE,
            payment_date TEXT NOT NULL,
            amount REAL NOT NULL,
            method TEXT NOT NULL,
            transaction_ref TEXT DEFAULT '',
            notes TEXT DEFAULT ''
        );
        """)


def money(value):
    return f"₹{float(value or 0):,.2f}"


class PaymentApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1180x760")
        self.minsize(1000, 650)
        self.configure(bg="#101b35")
        self.selected_student_id = None
        self.selected_fee_id = None
        self._style()
        self._build()
        self.refresh_all()
        self.after(600, self.show_reminders)

    def _style(self):
        # Premium navy, champagne-gold and ivory visual theme.
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        ivory = "#f7f5ef"
        navy = "#14213d"
        gold = "#c8a45d"
        teal = "#147d78"
        style.configure("TFrame", background=ivory)
        style.configure("TLabel", background=ivory, foreground="#26334a", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background=navy, font=("Segoe UI", 17, "bold"), foreground="#f5dfaa")
        style.configure("Sub.TLabel", background=ivory, foreground="#667085", font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI Semibold", 10), padding=(10, 7),
                        background=navy, foreground="#ffffff", borderwidth=0)
        style.map("TButton", background=[("active", teal), ("pressed", gold)],
                  foreground=[("active", "#ffffff")])
        style.configure("TNotebook", background=ivory, borderwidth=0, tabmargins=(4, 6, 4, 0))
        style.configure("TNotebook.Tab", background="#e8e2d4", foreground=navy,
                        padding=(17, 10), font=("Segoe UI Semibold", 9))
        style.map("TNotebook.Tab", background=[("selected", gold), ("active", "#eee1c4")],
                  foreground=[("selected", navy)])
        style.configure("TLabelframe", background="#fffdf8", bordercolor="#ded4bf", relief="solid")
        style.configure("TLabelframe.Label", background=ivory, font=("Segoe UI Semibold", 10), foreground=navy)
        style.configure("TEntry", fieldbackground="#ffffff", foreground="#26334a", padding=6)
        style.configure("TCombobox", fieldbackground="#ffffff", foreground="#26334a", padding=6)
        style.configure("Treeview", background="#fffdf8", fieldbackground="#fffdf8",
                        foreground="#26334a", font=("Segoe UI", 9), rowheight=30, borderwidth=0)
        style.configure("Treeview.Heading", background=navy, foreground="#f5dfaa",
                        font=("Segoe UI Semibold", 9), padding=8, relief="flat")
        style.map("Treeview", background=[("selected", "#dcebe8")], foreground=[("selected", navy)])

    def _build(self):
        # Dark luxury header with a slim gold accent rule.
        header = tk.Frame(self, bg="#14213d", padx=22, pady=16, highlightthickness=0)
        header.pack(fill="x", padx=10, pady=(10, 0))
        tk.Frame(header, bg="#c8a45d", height=3).pack(fill="x", side="bottom", pady=(12, 0))
        tk.Label(header, text="IKON  |  STUDENT FEE MANAGEMENT", bg="#14213d", fg="#c8a45d",
                 font=("Segoe UI Semibold", 9)).pack(anchor="w")
        ttk.Label(header, text=APP_TITLE, style="Title.TLabel").pack(anchor="w", pady=(4, 0))
        tk.Label(header, text="Student fees   •   Monthly dues   •   NEFT / UPI records   •   Smart reminders",
                 bg="#14213d", fg="#d7deeb", font=("Segoe UI", 9)).pack(anchor="w", pady=(5, 0))

        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=18, pady=(10, 16))
        self.dashboard_tab = ttk.Frame(self.tabs, padding=12)
        self.students_tab = ttk.Frame(self.tabs, padding=12)
        self.fees_tab = ttk.Frame(self.tabs, padding=12)
        self.payment_tab = ttk.Frame(self.tabs, padding=12)
        self.tabs.add(self.dashboard_tab, text="Dashboard & Reminders")
        self.tabs.add(self.students_tab, text="Students")
        self.tabs.add(self.fees_tab, text="Monthly Fees")
        self.tabs.add(self.payment_tab, text="Record Payment")
        self._dashboard_ui()
        self._students_ui()
        self._fees_ui()
        self._payment_ui()

    def _dashboard_ui(self):
        cards = ttk.Frame(self.dashboard_tab)
        cards.pack(fill="x", pady=(0, 12))
        self.stat_vars = {}
        for key, label in [("students", "Active students"), ("billed", "Total billed"),
                           ("received", "Total received"), ("dues", "Outstanding dues")]:
            box = ttk.LabelFrame(cards, text=label, padding=14)
            box.pack(side="left", fill="x", expand=True, padx=(0, 8))
            var = tk.StringVar(value="—")
            self.stat_vars[key] = var
            ttk.Label(box, textvariable=var, font=("Segoe UI", 15, "bold"),
                      foreground="#147d78").pack(anchor="w")

        bar = ttk.Frame(self.dashboard_tab)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text="Monthly outstanding / overdue fees", font=("Segoe UI", 11, "bold")).pack(side="left")
        ttk.Button(bar, text="Refresh", command=self.refresh_all).pack(side="right")
        cols = ("student", "month", "due_date", "billed", "paid", "balance", "status")
        self.reminder_tree = ttk.Treeview(self.dashboard_tab, columns=cols, show="headings", height=15)
        headings = {"student":"Student", "month":"Fee month", "due_date":"Due date",
                    "billed":"Amount due", "paid":"Paid", "balance":"Balance", "status":"Status"}
        widths = {"student":220, "month":100, "due_date":110, "billed":120, "paid":120, "balance":120, "status":120}
        for c in cols:
            self.reminder_tree.heading(c, text=headings[c])
            self.reminder_tree.column(c, width=widths[c], anchor="w" if c=="student" else "center")
        self.reminder_tree.pack(fill="both", expand=True)
        self.reminder_tree.tag_configure("overdue", foreground="#b42318")
        self.reminder_tree.tag_configure("due", foreground="#9a6700")

        info = ttk.Label(self.dashboard_tab,
            text="Reminder behaviour: unpaid or part-paid fees appear here. Overdue items are highlighted. "
                 "A reminder pop-up appears when the application starts. Keep the application running or open it daily.",
            wraplength=1050, style="Sub.TLabel")
        info.pack(anchor="w", pady=(10, 0))

    def _students_ui(self):
        form = ttk.LabelFrame(self.students_tab, text="Add / update student", padding=12)
        form.pack(fill="x")
        self.st_name = tk.StringVar()
        self.st_phone = tk.StringVar()
        self.st_fee = tk.StringVar()
        for i, (label, var, width) in enumerate([
            ("Student name", self.st_name, 30), ("Phone (optional)", self.st_phone, 18),
            ("Monthly fee (₹)", self.st_fee, 15)]):
            ttk.Label(form, text=label).grid(row=0, column=i, sticky="w", padx=5, pady=(0, 4))
            ttk.Entry(form, textvariable=var, width=width).grid(row=1, column=i, sticky="w", padx=5)
        ttk.Button(form, text="Save student", command=self.save_student).grid(row=1, column=3, padx=8)
        ttk.Button(form, text="Clear", command=self.clear_student_form).grid(row=1, column=4, padx=4)

        cols = ("id", "name", "phone", "fee", "active")
        self.student_tree = ttk.Treeview(self.students_tab, columns=cols, show="headings", height=17)
        for c, h, w in [("id","ID",55),("name","Student name",360),("phone","Phone",180),
                        ("fee","Monthly fee",160),("active","Status",100)]:
            self.student_tree.heading(c, text=h); self.student_tree.column(c, width=w, anchor="center" if c!="name" else "w")
        self.student_tree.pack(fill="both", expand=True, pady=12)
        self.student_tree.bind("<<TreeviewSelect>>", self.select_student)
        actions = ttk.Frame(self.students_tab); actions.pack(fill="x")
        ttk.Button(actions, text="Deactivate selected", command=self.deactivate_student).pack(side="left")
        ttk.Button(actions, text="Refresh", command=self.refresh_all).pack(side="left", padx=8)

    def _fees_ui(self):
        form = ttk.LabelFrame(self.fees_tab, text="Create monthly fee record", padding=12)
        form.pack(fill="x")
        self.fee_student = tk.StringVar()
        self.fee_month = tk.StringVar(value=date.today().strftime("%Y-%m"))
        self.fee_due = tk.StringVar(value=date.today().replace(day=10).isoformat())
        self.fee_amount = tk.StringVar()
        ttk.Label(form, text="Student").grid(row=0, column=0, sticky="w", padx=5)
        self.fee_student_combo = ttk.Combobox(form, textvariable=self.fee_student, width=32, state="readonly")
        self.fee_student_combo.grid(row=1, column=0, padx=5, pady=4)
        ttk.Label(form, text="Fee month (YYYY-MM)").grid(row=0, column=1, sticky="w", padx=5)
        ttk.Entry(form, textvariable=self.fee_month, width=16).grid(row=1, column=1, padx=5)
        ttk.Label(form, text="Due date (YYYY-MM-DD)").grid(row=0, column=2, sticky="w", padx=5)
        ttk.Entry(form, textvariable=self.fee_due, width=18).grid(row=1, column=2, padx=5)
        ttk.Label(form, text="Amount due (₹)").grid(row=0, column=3, sticky="w", padx=5)
        ttk.Entry(form, textvariable=self.fee_amount, width=15).grid(row=1, column=3, padx=5)
        ttk.Button(form, text="Create fee record", command=self.create_fee).grid(row=1, column=4, padx=8)

        cols = ("id","student","month","due","amount","paid","balance","status")
        self.fee_tree = ttk.Treeview(self.fees_tab, columns=cols, show="headings", height=17)
        for c,h,w in [("id","Fee ID",60),("student","Student",220),("month","Month",100),("due","Due date",110),
                      ("amount","Amount due",120),("paid","Paid",120),("balance","Balance",120),("status","Status",110)]:
            self.fee_tree.heading(c,text=h); self.fee_tree.column(c,width=w,anchor="w" if c=="student" else "center")
        self.fee_tree.pack(fill="both", expand=True, pady=12)
        self.fee_tree.bind("<<TreeviewSelect>>", self.select_fee)
        ttk.Button(self.fees_tab, text="Refresh", command=self.refresh_all).pack(anchor="w")

    def _payment_ui(self):
        form = ttk.LabelFrame(self.payment_tab, text="Record a student payment", padding=12)
        form.pack(fill="x")
        self.pay_fee = tk.StringVar()
        self.pay_date = tk.StringVar(value=date.today().isoformat())
        self.pay_amount = tk.StringVar()
        self.pay_method = tk.StringVar(value="UPI")
        self.pay_ref = tk.StringVar()
        self.pay_notes = tk.StringVar()
        ttk.Label(form, text="Outstanding fee record").grid(row=0,column=0,sticky="w",padx=5)
        self.pay_fee_combo = ttk.Combobox(form,textvariable=self.pay_fee,width=46,state="readonly")
        self.pay_fee_combo.grid(row=1,column=0,padx=5,pady=4)
        ttk.Label(form,text="Payment date (YYYY-MM-DD)").grid(row=0,column=1,sticky="w",padx=5)
        ttk.Entry(form,textvariable=self.pay_date,width=20).grid(row=1,column=1,padx=5)
        ttk.Label(form,text="Amount paid (₹)").grid(row=0,column=2,sticky="w",padx=5)
        ttk.Entry(form,textvariable=self.pay_amount,width=15).grid(row=1,column=2,padx=5)
        ttk.Label(form,text="Method").grid(row=0,column=3,sticky="w",padx=5)
        ttk.Combobox(form,textvariable=self.pay_method,values=PAYMENT_METHODS,state="readonly",width=12).grid(row=1,column=3,padx=5)
        ttk.Label(form,text="UPI UTR / NEFT reference").grid(row=2,column=0,sticky="w",padx=5,pady=(8,0))
        ttk.Entry(form,textvariable=self.pay_ref,width=48).grid(row=3,column=0,padx=5)
        ttk.Label(form,text="Notes (optional)").grid(row=2,column=1,sticky="w",padx=5,pady=(8,0))
        ttk.Entry(form,textvariable=self.pay_notes,width=45).grid(row=3,column=1,columnspan=2,padx=5,sticky="w")
        ttk.Button(form,text="Save payment",command=self.save_payment).grid(row=3,column=3,padx=8)

        ttk.Label(self.payment_tab,text="Payment history",font=("Segoe UI",11,"bold")).pack(anchor="w",pady=(14,6))
        cols=("date","student","month","amount","method","ref")
        self.payment_tree=ttk.Treeview(self.payment_tab,columns=cols,show="headings",height=13)
        for c,h,w in [("date","Payment date",120),("student","Student",220),("month","Fee month",100),
                      ("amount","Amount",120),("method","Method",100),("ref","Transaction reference",280)]:
            self.payment_tree.heading(c,text=h); self.payment_tree.column(c,width=w,anchor="w" if c in ("student","ref") else "center")
        self.payment_tree.pack(fill="both",expand=True)

        payment_note = ttk.Label(self.payment_tab,
            text="UPI / NEFT scope: record the payment method and transaction reference (UTR / UPI transaction ID). "
                 "The app does not connect to a bank, verify transactions, generate UPI collect requests, or transfer money. "
                 "Verify the credit in the institute's bank account before recording it as paid.",
            wraplength=1050,style="Sub.TLabel")
        payment_note.pack(anchor="w",pady=(8,0))

    def save_student(self):
        name=self.st_name.get().strip()
        if not name:
            messagebox.showerror("Validation","Enter the student's name."); return
        try:
            fee=float(self.st_fee.get())
            if fee<0: raise ValueError()
        except ValueError:
            messagebox.showerror("Validation","Enter a valid non-negative monthly fee."); return
        with connect() as con:
            if self.selected_student_id:
                con.execute("UPDATE students SET name=?,phone=?,monthly_fee=? WHERE id=?",
                            (name,self.st_phone.get().strip(),fee,self.selected_student_id))
            else:
                con.execute("INSERT INTO students(name,phone,monthly_fee) VALUES(?,?,?)",
                            (name,self.st_phone.get().strip(),fee))
        self.clear_student_form(); self.refresh_all()
        messagebox.showinfo("Saved","Student details saved.")

    def clear_student_form(self):
        self.selected_student_id=None
        self.st_name.set(""); self.st_phone.set(""); self.st_fee.set("")
        self.student_tree.selection_remove(self.student_tree.selection())

    def select_student(self,_=None):
        sel=self.student_tree.selection()
        if not sel:return
        vals=self.student_tree.item(sel[0],"values")
        self.selected_student_id=int(vals[0])
        with connect() as con:
            r=con.execute("SELECT * FROM students WHERE id=?",(self.selected_student_id,)).fetchone()
        if r:
            self.st_name.set(r["name"]);self.st_phone.set(r["phone"]);self.st_fee.set(str(r["monthly_fee"]))

    def deactivate_student(self):
        sel=self.student_tree.selection()
        if not sel:
            messagebox.showwarning("Select student","Select a student first.");return
        sid=int(self.student_tree.item(sel[0],"values")[0])
        if messagebox.askyesno("Confirm","Deactivate this student? Existing fee and payment history will remain."):
            with connect() as con: con.execute("UPDATE students SET active=0 WHERE id=?",(sid,))
            self.refresh_all()

    def create_fee(self):
        label=self.fee_student.get()
        if not label:
            messagebox.showerror("Validation","Add/select a student first.");return
        try:
            sid=int(label.split(" | ",1)[0])
            month=self.fee_month.get().strip()
            datetime.strptime(month,"%Y-%m")
            due=datetime.strptime(self.fee_due.get().strip(),"%Y-%m-%d").date()
            amount=float(self.fee_amount.get())
            if amount<=0:raise ValueError()
        except Exception:
            messagebox.showerror("Validation","Check student, month (YYYY-MM), due date (YYYY-MM-DD), and positive amount.");return
        try:
            with connect() as con:
                con.execute("INSERT INTO fees(student_id,fee_month,due_date,amount_due) VALUES(?,?,?,?)",
                            (sid,month,due.isoformat(),amount))
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate","A fee record already exists for this student and month.");return
        self.refresh_all();messagebox.showinfo("Created","Monthly fee record created.")

    def select_fee(self,_=None):
        sel=self.fee_tree.selection()
        if sel:
            self.selected_fee_id=int(self.fee_tree.item(sel[0],"values")[0])
            for item in self.pay_fee_combo["values"]:
                if item.startswith(f"{self.selected_fee_id} | "):
                    self.pay_fee.set(item);break
            self.tabs.select(self.payment_tab)

    def save_payment(self):
        label=self.pay_fee.get()
        if not label:
            messagebox.showerror("Validation","Select an outstanding fee record.");return
        try:
            fid=int(label.split(" | ",1)[0])
            pdate=datetime.strptime(self.pay_date.get().strip(),"%Y-%m-%d").date().isoformat()
            amount=float(self.pay_amount.get())
            if amount<=0:raise ValueError()
        except Exception:
            messagebox.showerror("Validation","Enter a valid date and a positive payment amount.");return
        with connect() as con:
            fee=con.execute("SELECT amount_due FROM fees WHERE id=?",(fid,)).fetchone()
            paid=con.execute("SELECT COALESCE(SUM(amount),0) AS total FROM payments WHERE fee_id=?",(fid,)).fetchone()["total"]
            balance=float(fee["amount_due"])-float(paid)
            if amount>balance+0.00001:
                messagebox.showerror("Amount exceeds balance",f"Outstanding balance is {money(balance)}.");return
            con.execute("""INSERT INTO payments(fee_id,payment_date,amount,method,transaction_ref,notes)
                           VALUES(?,?,?,?,?,?)""",
                        (fid,pdate,amount,self.pay_method.get(),self.pay_ref.get().strip(),self.pay_notes.get().strip()))
        self.pay_amount.set("");self.pay_ref.set("");self.pay_notes.set("")
        self.refresh_all();messagebox.showinfo("Payment saved","Payment entry recorded successfully.")

    def refresh_all(self):
        with connect() as con:
            students=con.execute("SELECT * FROM students ORDER BY name").fetchall()
            fee_rows=con.execute("""
                SELECT f.id,f.student_id,s.name,f.fee_month,f.due_date,f.amount_due,
                       COALESCE(SUM(p.amount),0) paid
                FROM fees f JOIN students s ON s.id=f.student_id
                LEFT JOIN payments p ON p.fee_id=f.id
                GROUP BY f.id ORDER BY f.due_date DESC,s.name
            """).fetchall()
            payments=con.execute("""
                SELECT p.payment_date,s.name,f.fee_month,p.amount,p.method,p.transaction_ref
                FROM payments p JOIN fees f ON f.id=p.fee_id JOIN students s ON s.id=f.student_id
                ORDER BY p.payment_date DESC,p.id DESC
            """).fetchall()
            totals=con.execute("""
                SELECT COALESCE(SUM(f.amount_due),0) billed,
                       COALESCE(SUM(x.paid),0) received,
                       COALESCE(SUM(f.amount_due-x.paid),0) dues
                FROM fees f JOIN (SELECT fee_id,SUM(amount) paid FROM payments GROUP BY fee_id) x
                ON x.fee_id=f.id
            """).fetchone()
            # Include fee records with no payments in dashboard totals.
            totals2=con.execute("""
                SELECT COALESCE(SUM(f.amount_due),0) billed,
                       COALESCE(SUM(COALESCE(p.paid,0)),0) received,
                       COALESCE(SUM(f.amount_due-COALESCE(p.paid,0)),0) dues
                FROM fees f LEFT JOIN (SELECT fee_id,SUM(amount) paid FROM payments GROUP BY fee_id) p
                ON p.fee_id=f.id
            """).fetchone()
        for tree in (self.student_tree,self.fee_tree,self.reminder_tree,self.payment_tree):
            for item in tree.get_children():tree.delete(item)
        for s in students:
            self.student_tree.insert("","end",values=(s["id"],s["name"],s["phone"],money(s["monthly_fee"]),
                                                       "Active" if s["active"] else "Inactive"))
        active=[s for s in students if s["active"]]
        self.fee_student_combo["values"]=[f'{s["id"]} | {s["name"]}' for s in active]
        self.pay_fee_combo["values"]=[]
        outstanding=[]
        for r in fee_rows:
            balance=float(r["amount_due"])-float(r["paid"])
            status="Paid" if balance<=0.009 else ("Overdue" if r["due_date"]<date.today().isoformat() else "Due")
            vals=(r["id"],r["name"],r["fee_month"],r["due_date"],money(r["amount_due"]),money(r["paid"]),money(balance),status)
            self.fee_tree.insert("","end",values=vals)
            if balance>0.009:
                outstanding.append(f'{r["id"]} | {r["name"]} | {r["fee_month"]} | Balance {money(balance)}')
                tag="overdue" if status=="Overdue" else "due"
                self.reminder_tree.insert("","end",values=(r["name"],r["fee_month"],r["due_date"],
                    money(r["amount_due"]),money(r["paid"]),money(balance),status),tags=(tag,))
        self.pay_fee_combo["values"]=outstanding
        for p in payments:
            self.payment_tree.insert("","end",values=(p["payment_date"],p["name"],p["fee_month"],money(p["amount"]),
                                                       p["method"],p["transaction_ref"]))
        self.stat_vars["students"].set(str(len(active)))
        self.stat_vars["billed"].set(money(totals2["billed"]))
        self.stat_vars["received"].set(money(totals2["received"]))
        self.stat_vars["dues"].set(money(totals2["dues"]))

    def show_reminders(self):
        with connect() as con:
            rows=con.execute("""
                SELECT s.name,f.fee_month,f.due_date,f.amount_due,COALESCE(SUM(p.amount),0) paid
                FROM fees f JOIN students s ON s.id=f.student_id
                LEFT JOIN payments p ON p.fee_id=f.id
                GROUP BY f.id
                HAVING f.amount_due-COALESCE(SUM(p.amount),0)>0.009
                ORDER BY f.due_date
            """).fetchall()
        if rows:
            overdue=[r for r in rows if r["due_date"]<date.today().isoformat()]
            today_due=[r for r in rows if r["due_date"]>=date.today().isoformat()]
            lines=[]
            for r in rows[:12]:
                bal=float(r["amount_due"])-float(r["paid"])
                status="OVERDUE" if r["due_date"]<date.today().isoformat() else "DUE"
                lines.append(f'{r["name"]} — {r["fee_month"]}: {money(bal)} ({status}; due {r["due_date"]})')
            suffix=f"\n…and {len(rows)-12} more." if len(rows)>12 else ""
            messagebox.showwarning("Fee payment reminders",
                f"{len(rows)} fee record(s) have an outstanding balance.\n\n"+"\n".join(lines)+suffix+
                "\n\nReview the Dashboard & Reminders tab.")
        self.after(24*60*60*1000,self.show_reminders)


if __name__ == "__main__":
    init_db()
    app=PaymentApp()
    app.mainloop()
