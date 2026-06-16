"""Tkinter GUI for the Student Placement Management System.

Run:  python main.py
Default admin login -> username: admin   password: admin123
"""
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from database import Database
from models import (
    AuthService, StudentService, CompanyService, ApplicationService,
    AnalyticsService, ValidationError, STATUSES,
)


class PlacementApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Student Placement Management System")
        self.geometry("1100x680")
        self.db = Database()
        self.auth = AuthService(self.db)
        self.students = StudentService(self.db)
        self.companies = CompanyService(self.db)
        self.apps = ApplicationService(self.db, self.students, self.companies)
        self.analytics = AnalyticsService(self.db)
        self._show_login()

    # ---------- Login ----------
    def _show_login(self):
        for w in self.winfo_children():
            w.destroy()
        frame = ttk.Frame(self, padding=40)
        frame.place(relx=0.5, rely=0.5, anchor="center")
        ttk.Label(frame, text="Placement Officer Login", font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 20))
        ttk.Label(frame, text="Username").grid(row=1, column=0, sticky="e", padx=6, pady=6)
        ttk.Label(frame, text="Password").grid(row=2, column=0, sticky="e", padx=6, pady=6)
        u = ttk.Entry(frame, width=28); u.grid(row=1, column=1, pady=6)
        p = ttk.Entry(frame, show="*", width=28); p.grid(row=2, column=1, pady=6)
        u.insert(0, "admin")
        info = ttk.Label(frame, text="Default: admin / admin123", foreground="gray")
        info.grid(row=3, column=0, columnspan=2, pady=(4, 8))

        def attempt():
            if self.auth.login(u.get().strip(), p.get()):
                self._show_main()
            else:
                messagebox.showerror("Login failed", "Invalid credentials.")

        ttk.Button(frame, text="Login", command=attempt).grid(
            row=4, column=0, columnspan=2, pady=10, ipadx=20)
        self.bind("<Return>", lambda _e: attempt())

    # ---------- Main ----------
    def _show_main(self):
        for w in self.winfo_children():
            w.destroy()
        self.unbind("<Return>")
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=10, pady=10)
        nb.add(StudentsTab(nb, self), text="Students")
        nb.add(CompaniesTab(nb, self), text="Companies")
        nb.add(ApplicationsTab(nb, self), text="Placement Tracking")
        nb.add(ReportsTab(nb, self), text="Reports")
        bar = ttk.Frame(self); bar.pack(fill="x", padx=10, pady=(0, 10))
        ttk.Button(bar, text="Logout", command=self._show_login).pack(side="right")


# ---------- Students Tab ----------
class StudentsTab(ttk.Frame):
    COLS = ("student_id", "name", "department", "cgpa", "skills", "email", "phone")

    def __init__(self, master, app: PlacementApp):
        super().__init__(master, padding=10)
        self.app = app
        self._build()
        self.refresh()

    def _build(self):
        top = ttk.LabelFrame(self, text="Student details", padding=10)
        top.pack(fill="x")
        self.vars = {k: tk.StringVar() for k in self.COLS}
        labels = ["Student ID", "Name", "Department", "CGPA", "Skills (comma sep)", "Email", "Phone"]
        for i, (k, lbl) in enumerate(zip(self.COLS, labels)):
            ttk.Label(top, text=lbl).grid(row=i // 4, column=(i % 4) * 2, sticky="e", padx=4, pady=4)
            ttk.Entry(top, textvariable=self.vars[k], width=24).grid(
                row=i // 4, column=(i % 4) * 2 + 1, padx=4, pady=4, sticky="w")

        btns = ttk.Frame(self); btns.pack(fill="x", pady=8)
        ttk.Button(btns, text="Add", command=self.add).pack(side="left", padx=4)
        ttk.Button(btns, text="Update", command=self.update).pack(side="left", padx=4)
        ttk.Button(btns, text="Delete", command=self.delete).pack(side="left", padx=4)
        ttk.Button(btns, text="Clear", command=self.clear).pack(side="left", padx=4)

        search = ttk.Frame(self); search.pack(fill="x", pady=4)
        ttk.Label(search, text="Search").pack(side="left")
        self.q = ttk.Entry(search, width=30); self.q.pack(side="left", padx=4)
        self.field = ttk.Combobox(search, values=["name", "department", "skills"],
                                  state="readonly", width=15)
        self.field.current(0); self.field.pack(side="left", padx=4)
        ttk.Button(search, text="Search", command=self.search).pack(side="left", padx=4)
        ttk.Button(search, text="Show All", command=self.refresh).pack(side="left", padx=4)

        self.tree = ttk.Treeview(self, columns=self.COLS, show="headings", height=14)
        for c in self.COLS:
            self.tree.heading(c, text=c.replace("_", " ").title())
            self.tree.column(c, width=130, anchor="w")
        self.tree.pack(fill="both", expand=True, pady=8)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _row(self):
        return tuple(self.vars[k].get().strip() for k in self.COLS)

    def add(self):
        try:
            self.app.students.add(*self._row())
            messagebox.showinfo("Saved", "Student added.")
            self.refresh(); self.clear()
        except ValidationError as e:
            messagebox.showerror("Error", str(e))

    def update(self):
        try:
            self.app.students.update(*self._row())
            messagebox.showinfo("Saved", "Student updated.")
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Error", str(e))

    def delete(self):
        sid = self.vars["student_id"].get().strip()
        if not sid:
            return
        if not messagebox.askyesno("Confirm", f"Delete student {sid}?"):
            return
        try:
            self.app.students.delete(sid)
            self.refresh(); self.clear()
        except ValidationError as e:
            messagebox.showerror("Error", str(e))

    def clear(self):
        for v in self.vars.values():
            v.set("")

    def refresh(self):
        self._populate(self.app.students.list_all())

    def search(self):
        rows = self.app.students.search(self.q.get().strip(), self.field.get())
        self._populate(rows)

    def _populate(self, rows):
        self.tree.delete(*self.tree.get_children())
        for r in rows:
            self.tree.insert("", "end", values=tuple(r[c] for c in self.COLS))

    def _on_select(self, _e):
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0])["values"]
        for k, v in zip(self.COLS, vals):
            self.vars[k].set(str(v))


# ---------- Companies Tab ----------
class CompaniesTab(ttk.Frame):
    COLS = ("id", "name", "role", "min_cgpa", "required_skills", "package", "drive_date")

    def __init__(self, master, app: PlacementApp):
        super().__init__(master, padding=10)
        self.app = app
        self._build()
        self.refresh()

    def _build(self):
        top = ttk.LabelFrame(self, text="Company details", padding=10)
        top.pack(fill="x")
        self.vars = {k: tk.StringVar() for k in self.COLS}
        labels = ["ID (auto)", "Name", "Role", "Min CGPA", "Required Skills (csv)",
                  "Package (LPA)", "Drive Date (YYYY-MM-DD)"]
        for i, (k, lbl) in enumerate(zip(self.COLS, labels)):
            ttk.Label(top, text=lbl).grid(row=i // 4, column=(i % 4) * 2, sticky="e", padx=4, pady=4)
            e = ttk.Entry(top, textvariable=self.vars[k], width=24)
            if k == "id":
                e.configure(state="readonly")
            e.grid(row=i // 4, column=(i % 4) * 2 + 1, padx=4, pady=4, sticky="w")

        btns = ttk.Frame(self); btns.pack(fill="x", pady=8)
        ttk.Button(btns, text="Add", command=self.add).pack(side="left", padx=4)
        ttk.Button(btns, text="Update", command=self.update).pack(side="left", padx=4)
        ttk.Button(btns, text="Delete", command=self.delete).pack(side="left", padx=4)
        ttk.Button(btns, text="Clear", command=self.clear).pack(side="left", padx=4)

        search = ttk.Frame(self); search.pack(fill="x", pady=4)
        ttk.Label(search, text="Search").pack(side="left")
        self.q = ttk.Entry(search, width=24); self.q.pack(side="left", padx=4)
        self.field = ttk.Combobox(search, values=["name", "role", "required_skills"],
                                  state="readonly", width=18)
        self.field.current(1); self.field.pack(side="left", padx=4)
        ttk.Button(search, text="Search", command=self.search).pack(side="left", padx=4)
        ttk.Label(search, text="Min pkg").pack(side="left", padx=(12, 2))
        self.minp = ttk.Entry(search, width=8); self.minp.pack(side="left", padx=4)
        ttk.Button(search, text="By Package", command=self.search_pkg).pack(side="left", padx=4)
        ttk.Button(search, text="Show All", command=self.refresh).pack(side="left", padx=4)

        self.tree = ttk.Treeview(self, columns=self.COLS, show="headings", height=14)
        for c in self.COLS:
            self.tree.heading(c, text=c.replace("_", " ").title())
            self.tree.column(c, width=130, anchor="w")
        self.tree.pack(fill="both", expand=True, pady=8)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _payload(self):
        return (self.vars["name"].get().strip(), self.vars["role"].get().strip(),
                self.vars["min_cgpa"].get().strip(), self.vars["required_skills"].get().strip(),
                self.vars["package"].get().strip(), self.vars["drive_date"].get().strip())

    def add(self):
        try:
            self.app.companies.add(*self._payload())
            self.refresh(); self.clear()
        except ValidationError as e:
            messagebox.showerror("Error", str(e))

    def update(self):
        cid = self.vars["id"].get().strip()
        if not cid:
            messagebox.showerror("Error", "Select a company row first."); return
        try:
            self.app.companies.update(int(cid), *self._payload())
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Error", str(e))

    def delete(self):
        cid = self.vars["id"].get().strip()
        if not cid: return
        if not messagebox.askyesno("Confirm", f"Delete company {cid}?"): return
        try:
            self.app.companies.delete(int(cid))
            self.refresh(); self.clear()
        except ValidationError as e:
            messagebox.showerror("Error", str(e))

    def clear(self):
        for v in self.vars.values(): v.set("")

    def refresh(self):
        self._populate(self.app.companies.list_all())

    def search(self):
        self._populate(self.app.companies.search(self.q.get().strip(), self.field.get()))

    def search_pkg(self):
        try:
            self._populate(self.app.companies.search_by_package(float(self.minp.get() or 0)))
        except ValueError:
            messagebox.showerror("Error", "Package must be numeric.")

    def _populate(self, rows):
        self.tree.delete(*self.tree.get_children())
        for r in rows:
            self.tree.insert("", "end", values=tuple(r[c] for c in self.COLS))

    def _on_select(self, _e):
        sel = self.tree.selection()
        if not sel: return
        vals = self.tree.item(sel[0])["values"]
        for k, v in zip(self.COLS, vals):
            self.vars[k].set(str(v))


# ---------- Applications Tab ----------
class ApplicationsTab(ttk.Frame):
    COLS = ("id", "student_id", "student_name", "department",
            "company_id", "company_name", "role", "package", "status")

    def __init__(self, master, app: PlacementApp):
        super().__init__(master, padding=10)
        self.app = app
        self._build()
        self.refresh()

    def _build(self):
        reg = ttk.LabelFrame(self, text="Register a student for a placement drive", padding=10)
        reg.pack(fill="x")
        ttk.Label(reg, text="Student ID").grid(row=0, column=0, padx=4, pady=4)
        self.sid = ttk.Entry(reg, width=20); self.sid.grid(row=0, column=1, padx=4)
        ttk.Label(reg, text="Company ID").grid(row=0, column=2, padx=4)
        self.cid = ttk.Entry(reg, width=10); self.cid.grid(row=0, column=3, padx=4)
        ttk.Button(reg, text="Check Eligibility", command=self.check).grid(row=0, column=4, padx=6)
        ttk.Button(reg, text="Register", command=self.register).grid(row=0, column=5, padx=6)

        bar = ttk.Frame(self); bar.pack(fill="x", pady=6)
        ttk.Button(bar, text="Refresh", command=self.refresh).pack(side="left", padx=4)
        ttk.Button(bar, text="Change Status of selected…", command=self.change_status).pack(side="left", padx=4)

        self.tree = ttk.Treeview(self, columns=self.COLS, show="headings", height=18)
        for c in self.COLS:
            self.tree.heading(c, text=c.replace("_", " ").title())
            self.tree.column(c, width=110, anchor="w")
        self.tree.pack(fill="both", expand=True, pady=8)

    def check(self):
        s = self.app.students.get(self.sid.get().strip())
        c = self.app.companies.get(int(self.cid.get() or 0)) if self.cid.get().strip().isdigit() else None
        if not s or not c:
            messagebox.showerror("Error", "Student or company not found."); return
        ok, reason = self.app.apps.is_eligible(s, c)
        messagebox.showinfo("Eligibility", f"{'ELIGIBLE' if ok else 'NOT ELIGIBLE'}\n{reason}")

    def register(self):
        try:
            self.app.apps.register(self.sid.get().strip(), int(self.cid.get()))
            self.refresh()
            messagebox.showinfo("Registered", "Application created with status 'Applied'.")
        except (ValidationError, ValueError) as e:
            messagebox.showerror("Error", str(e))

    def change_status(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select", "Pick an application row first."); return
        app_id = self.tree.item(sel[0])["values"][0]
        status = simpledialog.askstring(
            "Status",
            f"Enter new status. Allowed:\n{', '.join(STATUSES)}",
            parent=self,
        )
        if not status:
            return
        try:
            self.app.apps.set_status(int(app_id), status.strip())
            self.refresh()
        except ValidationError as e:
            messagebox.showerror("Error", str(e))

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for r in self.app.apps.list_all():
            self.tree.insert("", "end", values=tuple(r[c] for c in self.COLS))


# ---------- Reports Tab ----------
class ReportsTab(ttk.Frame):
    def __init__(self, master, app: PlacementApp):
        super().__init__(master, padding=10)
        self.app = app
        ttk.Button(self, text="Generate Report", command=self.run).pack(anchor="w")
        self.text = tk.Text(self, height=30, wrap="word", font=("Consolas", 11))
        self.text.pack(fill="both", expand=True, pady=10)

    def run(self):
        r = self.app.analytics.report()
        lines = [
            "=== PLACEMENT REPORT ===",
            f"Total students registered : {r['total_students']}",
            f"Students placed (Selected): {r['placed_count']}",
            f"Highest package           : {r['highest_package']:.2f} LPA",
            f"Average package           : {r['average_package']:.2f} LPA",
            "",
            "Department-wise placement %:",
        ]
        if not r["dept_percentage"]:
            lines.append("  (no data)")
        for d, pct in sorted(r["dept_percentage"].items()):
            lines.append(f"  {d:<20} {pct:6.2f}%")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", "\n".join(lines))


if __name__ == "__main__":
    PlacementApp().mainloop()
