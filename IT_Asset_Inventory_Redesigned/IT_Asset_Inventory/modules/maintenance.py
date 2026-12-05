"""modules/maintenance.py - Module 5: repair requests, status updates, history and costs."""
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

from database.db_connection import get_connection, query
from utils import theme
from utils.lookup import make_map
from utils.validators import required_missing, parse_date, to_cost

REPAIR_STATUSES = ["Pending", "In Progress", "Completed"]


def sync_asset_status(conn, asset_id):
    """Keep assets.status consistent with its repair records."""
    open_jobs = conn.execute("SELECT COUNT(*) FROM maintenance WHERE asset_id=? AND repair_status<>'Completed'",
                             (asset_id,)).fetchone()[0]
    row = conn.execute("SELECT status, emp_id FROM assets WHERE asset_id=?", (asset_id,)).fetchone()
    if row is None or row["status"] == "Retired":
        return
    if open_jobs:
        conn.execute("UPDATE assets SET status='In Repair' WHERE asset_id=?", (asset_id,))
    elif row["status"] == "In Repair":
        conn.execute("UPDATE assets SET status=? WHERE asset_id=?",
                     ("Active" if row["emp_id"] else "Available", asset_id))


class MaintenancePage(ttk.Frame):
    COLS = ("ID", "Asset Tag", "Model", "Issue", "Date", "Repair Status", "Cost")

    def __init__(self, parent):
        super().__init__(parent)
        self.selected_id = None
        self.asset_map = {}
        self.asset_var, self.issue_var = tk.StringVar(), tk.StringVar()
        self.date_var, self.cost_var, self.status_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        theme.header(self, "Maintenance Management", "Register repair requests and track repair history").pack(
            anchor="w", padx=20, pady=(16, 8))
        form = theme.card(self)
        form.pack(fill="x", padx=20)
        form.columnconfigure((1, 3), weight=1)
        ttk.Label(form, text="Asset *", style="Card.TLabel").grid(row=0, column=0, padx=(14, 6), pady=8, sticky="w")
        self.asset_cb = ttk.Combobox(form, textvariable=self.asset_var, state="readonly", width=34)
        self.asset_cb.grid(row=0, column=1, sticky="ew")
        ttk.Label(form, text="Issue *", style="Card.TLabel").grid(row=0, column=2, padx=(14, 6), sticky="w")
        ttk.Entry(form, textvariable=self.issue_var, width=40).grid(row=0, column=3, sticky="ew", padx=(0, 14))
        ttk.Label(form, text="Date *", style="Card.TLabel").grid(row=1, column=0, padx=(14, 6), pady=8, sticky="w")
        ttk.Entry(form, textvariable=self.date_var, width=16).grid(row=1, column=1, sticky="w")
        ttk.Label(form, text="Cost", style="Card.TLabel").grid(row=1, column=2, padx=(14, 6), sticky="w")
        ttk.Entry(form, textvariable=self.cost_var, width=16).grid(row=1, column=3, sticky="w")
        ttk.Label(form, text="Repair Status", style="Card.TLabel").grid(row=2, column=0, padx=(14, 6), pady=(0, 10), sticky="w")
        ttk.Combobox(form, textvariable=self.status_var, values=REPAIR_STATUSES, state="readonly", width=16).grid(
            row=2, column=1, sticky="w", pady=(0, 10))
        btns = tk.Frame(form, bg=theme.CARD)
        btns.grid(row=2, column=2, columnspan=2, sticky="e", padx=14, pady=(0, 10))
        for t, c, col in (("Register Request", self.register, theme.SUCCESS), ("Update Selected", self.update, theme.PRIMARY),
                          ("Clear", self.clear, theme.MUTED)):
            theme.button(btns, t, c, col).pack(side="left", padx=4)
        frame, self.tree = theme.make_tree(self, self.COLS, (50, 90, 150, 300, 95, 110, 90))
        frame.pack(fill="both", expand=True, padx=20, pady=14)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.refresh()

    def refresh(self):
        self.asset_map = make_map("SELECT asset_id, asset_tag || ' | ' || model FROM assets "
                                  "WHERE status<>'Retired' ORDER BY asset_tag")
        self.asset_cb["values"] = list(self.asset_map)
        self.clear()
        rows = query("SELECT m.maintenance_id, a.asset_tag, a.model, m.issue_description, m.maintenance_date, "
                     "m.repair_status, m.cost FROM maintenance m JOIN assets a ON a.asset_id=m.asset_id "
                     "ORDER BY m.maintenance_id DESC")
        theme.fill_tree(self.tree, rows, use_iid=True)

    def clear(self):
        self.selected_id = None
        self.asset_var.set("")
        self.issue_var.set("")
        self.cost_var.set("0")
        self.status_var.set("Pending")
        self.date_var.set(date.today().isoformat())
        self.tree.selection_remove(self.tree.selection())

    def on_select(self, _e=None):
        sel = self.tree.selection()
        if not sel:
            return
        self.selected_id = int(sel[0])
        r = query("SELECT m.asset_id, a.asset_tag || ' | ' || a.model, m.issue_description, m.maintenance_date, "
                  "m.repair_status, m.cost FROM maintenance m JOIN assets a ON a.asset_id=m.asset_id "
                  "WHERE m.maintenance_id=?", (self.selected_id,))[0]
        self.asset_var.set(r[1] if r[1] in self.asset_map else r[1])
        self.issue_var.set(r[2])
        self.date_var.set(r[3])
        self.status_var.set(r[4])
        self.cost_var.set(str(r[5]))

    def _validate(self, need_asset=True):
        missing = required_missing({"Asset": self.asset_var.get(), "Issue": self.issue_var.get(),
                                    "Date": self.date_var.get(), "Repair Status": self.status_var.get()})
        if missing:
            messagebox.showwarning("Required fields", "Please fill in: " + ", ".join(missing))
            return None
        if parse_date(self.date_var.get()) is None:
            messagebox.showerror("Invalid date", "Date must be in YYYY-MM-DD format.")
            return None
        cost = to_cost(self.cost_var.get())
        if cost is None:
            messagebox.showerror("Invalid cost", "Cost must be a number that is zero or more.")
            return None
        return cost

    def register(self):
        self.selected_id = None
        cost = self._validate()
        if cost is None:
            return
        asset_id = self.asset_map.get(self.asset_var.get())
        if not asset_id:
            messagebox.showwarning("Asset", "Choose an asset from the list.")
            return
        conn = get_connection()
        try:
            with conn:
                conn.execute("INSERT INTO maintenance (asset_id, issue_description, maintenance_date, repair_status, "
                             "cost) VALUES (?,?,?,?,?)", (asset_id, self.issue_var.get().strip(),
                                                          self.date_var.get().strip(), self.status_var.get(), cost))
                sync_asset_status(conn, asset_id)
        finally:
            conn.close()
        messagebox.showinfo("Saved", "Repair request registered.")
        self.refresh()

    def update(self):
        if not self.selected_id:
            messagebox.showwarning("Select", "Select a maintenance record to update.")
            return
        cost = self._validate()
        if cost is None:
            return
        conn = get_connection()
        try:
            with conn:
                asset_id = conn.execute("SELECT asset_id FROM maintenance WHERE maintenance_id=?",
                                        (self.selected_id,)).fetchone()[0]
                conn.execute("UPDATE maintenance SET issue_description=?, maintenance_date=?, repair_status=?, cost=? "
                             "WHERE maintenance_id=?", (self.issue_var.get().strip(), self.date_var.get().strip(),
                                                        self.status_var.get(), cost, self.selected_id))
                sync_asset_status(conn, asset_id)
        finally:
            conn.close()
        messagebox.showinfo("Updated", "Maintenance record updated.")
        self.refresh()
