"""modules/assignment.py - Module 4: assign hardware to employees, record returns, keep history."""
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

from database.db_connection import get_connection, query
from utils import theme
from utils.lookup import make_map
from utils.validators import parse_date


# ------------------------------------------------------------- business logic
def assign_asset(asset_id, emp_id, assigned_date):
    """Assign an asset. Any open assignment is closed first, so history stays correct."""
    conn = get_connection()
    try:
        with conn:
            conn.execute("UPDATE asset_assignments SET return_date=? WHERE asset_id=? AND return_date IS NULL",
                         (assigned_date, asset_id))
            conn.execute("INSERT INTO asset_assignments (asset_id, emp_id, assigned_date) VALUES (?,?,?)",
                         (asset_id, emp_id, assigned_date))
            conn.execute("UPDATE assets SET emp_id=?, status='Active' WHERE asset_id=?", (emp_id, asset_id))
    finally:
        conn.close()


def release_asset(asset_id, return_date=None, new_status=None):
    """Close the open assignment and unlink the employee. Optionally set a new status."""
    return_date = return_date or date.today().isoformat()
    conn = get_connection()
    try:
        with conn:
            conn.execute("UPDATE asset_assignments SET return_date=? WHERE asset_id=? AND return_date IS NULL",
                         (return_date, asset_id))
            conn.execute("UPDATE assets SET emp_id=NULL WHERE asset_id=?", (asset_id,))
            if new_status:
                conn.execute("UPDATE assets SET status=? WHERE asset_id=? AND status='Active'", (new_status, asset_id))
    finally:
        conn.close()


# ----------------------------------------------------------------------- UI
class AssignmentPage(ttk.Frame):
    COLS = ("ID", "Asset Tag", "Category", "Model", "Employee", "Department", "Assigned", "Returned", "State")

    def __init__(self, parent):
        super().__init__(parent)
        self.asset_var, self.emp_var = tk.StringVar(), tk.StringVar()
        self.assign_date, self.return_date = tk.StringVar(), tk.StringVar()
        self.only_current = tk.BooleanVar(value=False)
        self.asset_map, self.emp_map = {}, {}

        theme.header(self, "Asset Assignment", "Assign hardware to employees and keep the full history").pack(
            anchor="w", padx=20, pady=(16, 8))
        form = theme.card(self)
        form.pack(fill="x", padx=20)
        form.columnconfigure((1, 3, 5), weight=1)
        ttk.Label(form, text="Asset", style="Card.TLabel").grid(row=0, column=0, padx=(14, 6), pady=10, sticky="w")
        self.asset_cb = ttk.Combobox(form, textvariable=self.asset_var, state="readonly", width=34)
        self.asset_cb.grid(row=0, column=1, sticky="ew", pady=10)
        ttk.Label(form, text="Employee", style="Card.TLabel").grid(row=0, column=2, padx=(14, 6), sticky="w")
        self.emp_cb = ttk.Combobox(form, textvariable=self.emp_var, state="readonly", width=30)
        self.emp_cb.grid(row=0, column=3, sticky="ew")
        ttk.Label(form, text="Assigned date", style="Card.TLabel").grid(row=0, column=4, padx=(14, 6), sticky="w")
        ttk.Entry(form, textvariable=self.assign_date, width=14).grid(row=0, column=5, sticky="w", padx=(0, 14))

        ttk.Label(form, text="Return date", style="Card.TLabel").grid(row=1, column=0, padx=(14, 6), pady=(0, 10), sticky="w")
        ttk.Entry(form, textvariable=self.return_date, width=14).grid(row=1, column=1, sticky="w", pady=(0, 10))
        btns = tk.Frame(form, bg=theme.CARD)
        btns.grid(row=1, column=2, columnspan=4, sticky="e", padx=14, pady=(0, 10))
        theme.button(btns, "Assign Asset", self.assign, theme.SUCCESS).pack(side="left", padx=4)
        theme.button(btns, "Return Selected", self.return_selected, theme.WARNING).pack(side="left", padx=4)
        theme.button(btns, "Refresh", self.refresh, theme.PRIMARY).pack(side="left", padx=4)
        ttk.Checkbutton(btns, text="Show current only", variable=self.only_current,
                        command=self.load_history).pack(side="left", padx=8)

        frame, self.tree = theme.make_tree(self, self.COLS, (60, 90, 110, 160, 150, 110, 95, 95, 90))
        frame.pack(fill="both", expand=True, padx=20, pady=14)
        self.refresh()

    def refresh(self):
        self.assign_date.set(date.today().isoformat())
        self.return_date.set(date.today().isoformat())
        self.asset_map = make_map("SELECT asset_id, asset_tag || ' | ' || model FROM assets "
                                  "WHERE status IN ('Available','Active') ORDER BY asset_tag")
        self.emp_map = make_map("SELECT emp_id, emp_id || ' - ' || name FROM employees ORDER BY name")
        self.asset_cb["values"] = list(self.asset_map)
        self.emp_cb["values"] = list(self.emp_map)
        self.asset_var.set("")
        self.emp_var.set("")
        self.load_history()

    def load_history(self):
        sql = ("SELECT aa.assignment_id, a.asset_tag, a.category, a.model, e.name, d.department_name, "
               "aa.assigned_date, aa.return_date, CASE WHEN aa.return_date IS NULL THEN 'Assigned' ELSE 'Returned' END "
               "FROM asset_assignments aa JOIN assets a ON a.asset_id=aa.asset_id "
               "JOIN employees e ON e.emp_id=aa.emp_id LEFT JOIN departments d ON d.department_id=e.department_id ")
        if self.only_current.get():
            sql += "WHERE aa.return_date IS NULL "
        sql += "ORDER BY aa.assignment_id DESC"
        theme.fill_tree(self.tree, query(sql), use_iid=True)

    def assign(self):
        if not self.asset_var.get() or not self.emp_var.get():
            messagebox.showwarning("Required", "Please select both an asset and an employee.")
            return
        d = self.assign_date.get().strip()
        if parse_date(d) is None:
            messagebox.showerror("Invalid date", "Assigned date must be in YYYY-MM-DD format.")
            return
        try:
            assign_asset(self.asset_map[self.asset_var.get()], self.emp_map[self.emp_var.get()], d)
        except Exception as exc:
            messagebox.showerror("Error", f"Could not assign asset:\n{exc}")
            return
        messagebox.showinfo("Assigned", "Asset assigned successfully.")
        self.refresh()

    def return_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Select an assignment row first.")
            return
        row = query("SELECT aa.asset_id, aa.return_date, aa.assigned_date FROM asset_assignments aa "
                    "WHERE assignment_id=?", (sel[0],))[0]
        if row["return_date"]:
            messagebox.showinfo("Already returned", "This asset has already been returned.")
            return
        d = self.return_date.get().strip()
        rd = parse_date(d)
        if rd is None:
            messagebox.showerror("Invalid date", "Return date must be in YYYY-MM-DD format.")
            return
        if rd < parse_date(row["assigned_date"]):
            messagebox.showerror("Invalid date", "Return date cannot be before the assigned date.")
            return
        release_asset(row["asset_id"], d, new_status="Available")
        messagebox.showinfo("Returned", "Asset returned and marked Available.")
        self.refresh()
