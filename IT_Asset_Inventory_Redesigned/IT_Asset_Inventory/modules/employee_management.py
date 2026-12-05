"""modules/employee_management.py - Module 3: employees and departments."""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from database.db_connection import query, execute
from utils import theme
from utils.lookup import make_map, LookupManager
from utils.validators import required_missing, is_valid_email


class EmployeePage(ttk.Frame):
    COLS = ("ID", "Name", "Email", "Department", "Assets Held")

    def __init__(self, parent):
        super().__init__(parent)
        self.selected_id = None
        self.dept_map = {}
        self.name_var, self.email_var, self.dept_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        theme.header(self, "Employee Management", "Manage employees and departments").pack(
            anchor="w", padx=20, pady=(16, 8))
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        emp_tab = ttk.Frame(nb)
        nb.add(emp_tab, text="  Employees  ")
        form = theme.card(emp_tab)
        form.pack(fill="x", pady=(10, 8))
        ttk.Label(form, text="Name *", style="Card.TLabel").grid(row=0, column=0, padx=(14, 6), pady=10)
        ttk.Entry(form, textvariable=self.name_var, width=24).grid(row=0, column=1)
        ttk.Label(form, text="Email *", style="Card.TLabel").grid(row=0, column=2, padx=(14, 6))
        ttk.Entry(form, textvariable=self.email_var, width=28).grid(row=0, column=3)
        ttk.Label(form, text="Department *", style="Card.TLabel").grid(row=0, column=4, padx=(14, 6))
        self.dept_cb = ttk.Combobox(form, textvariable=self.dept_var, state="readonly", width=18)
        self.dept_cb.grid(row=0, column=5, padx=(0, 14))
        btns = tk.Frame(form, bg=theme.CARD)
        btns.grid(row=1, column=0, columnspan=6, sticky="w", padx=14, pady=(0, 10))
        for t, c, col in (("Add Employee", self.add, theme.SUCCESS), ("Update Employee", self.update, theme.PRIMARY),
                          ("Delete Employee", self.delete, theme.DANGER), ("View Details", self.details, theme.INFO),
                          ("Clear", self.clear, theme.MUTED)):
            theme.button(btns, t, c, col).pack(side="left", padx=(0, 8))
        frame, self.tree = theme.make_tree(emp_tab, self.COLS, (60, 200, 260, 160, 100))
        frame.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        dept_tab = ttk.Frame(nb)
        nb.add(dept_tab, text="  Departments  ")
        self.dept_manager = LookupManager(dept_tab, "departments", "department_id", "department_name",
                                          "Department", on_change=self.refresh)
        self.dept_manager.pack(fill="both", expand=True, pady=10)
        self.refresh()

    def refresh(self):
        self.dept_map = make_map("SELECT department_id, department_name FROM departments ORDER BY department_name")
        self.dept_cb["values"] = list(self.dept_map)
        self.dept_manager.refresh()
        rows = query("SELECT e.emp_id, e.name, e.email, d.department_name, COUNT(a.asset_id) FROM employees e "
                     "LEFT JOIN departments d ON d.department_id=e.department_id "
                     "LEFT JOIN assets a ON a.emp_id=e.emp_id GROUP BY e.emp_id ORDER BY e.emp_id")
        theme.fill_tree(self.tree, rows, use_iid=True)

    def on_select(self, _e=None):
        sel = self.tree.selection()
        if sel:
            v = self.tree.item(sel[0], "values")
            self.selected_id = int(v[0])
            self.name_var.set(v[1])
            self.email_var.set(v[2])
            self.dept_var.set(v[3])

    def clear(self):
        self.selected_id = None
        for var in (self.name_var, self.email_var, self.dept_var):
            var.set("")
        self.tree.selection_remove(self.tree.selection())

    def validate(self):
        name, email, dept = self.name_var.get().strip(), self.email_var.get().strip().lower(), self.dept_var.get()
        missing = required_missing({"Name": name, "Email": email, "Department": dept})
        if missing:
            messagebox.showwarning("Required fields", "Please fill in: " + ", ".join(missing))
            return None
        if not is_valid_email(email):
            messagebox.showerror("Invalid email", "Please enter a valid email address.")
            return None
        own = self.selected_id or -1
        if query("SELECT 1 FROM employees WHERE email=? AND emp_id<>?", (email, own)):
            messagebox.showerror("Duplicate", f"An employee with email '{email}' already exists.")
            return None
        return name, email, self.dept_map[dept]

    def add(self):
        self.selected_id = None
        data = self.validate()
        if data:
            try:
                execute("INSERT INTO employees (name, email, department_id) VALUES (?,?,?)", data)
            except sqlite3.Error as exc:
                messagebox.showerror("Database error", str(exc))
                return
            self.clear()
            self.refresh()

    def update(self):
        if not self.selected_id:
            messagebox.showwarning("Select", "Select an employee to update.")
            return
        data = self.validate()
        if data:
            execute("UPDATE employees SET name=?, email=?, department_id=? WHERE emp_id=?", data + (self.selected_id,))
            messagebox.showinfo("Updated", "Employee updated.")
            self.refresh()

    def delete(self):
        if not self.selected_id:
            messagebox.showwarning("Select", "Select an employee to delete.")
            return
        if query("SELECT 1 FROM assets WHERE emp_id=?", (self.selected_id,)):
            messagebox.showerror("Cannot delete", "This employee still holds assets. Return them first.")
            return
        if not messagebox.askyesno("Confirm delete", f"Delete employee {self.name_var.get()}?"):
            return
        try:
            execute("DELETE FROM employees WHERE emp_id=?", (self.selected_id,))
        except sqlite3.IntegrityError:
            messagebox.showerror("Cannot delete", "This employee has assignment history and cannot be deleted.")
            return
        self.clear()
        self.refresh()

    def details(self):
        if not self.selected_id:
            messagebox.showwarning("Select", "Select an employee first.")
            return
        e = query("SELECT e.name, e.email, d.department_name FROM employees e "
                  "LEFT JOIN departments d ON d.department_id=e.department_id WHERE e.emp_id=?", (self.selected_id,))[0]
        assets = query("SELECT asset_tag, category, model FROM assets WHERE emp_id=? ORDER BY asset_tag",
                       (self.selected_id,))
        lines = "\n".join(f"  - {a[0]}  {a[1]}  {a[2]}" for a in assets) or "  (none)"
        messagebox.showinfo("Employee Details", f"Name: {e[0]}\nEmail: {e[1]}\nDepartment: {e[2]}\n\n"
                                                f"Assets currently held:\n{lines}")
