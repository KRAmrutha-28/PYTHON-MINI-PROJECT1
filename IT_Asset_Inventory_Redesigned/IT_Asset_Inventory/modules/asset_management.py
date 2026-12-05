"""modules/asset_management.py - Module 2: add / update / delete / search assets, assign from here too."""
import sqlite3
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox

from database.db_connection import query, execute
from modules.assignment import assign_asset, release_asset
from utils import theme
from utils.lookup import make_map, LookupManager
from utils.validators import required_missing, parse_date, warranty_state

CATEGORIES = ["Laptop", "Desktop", "Monitor", "Keyboard", "Mouse", "Printer", "Scanner", "Router",
              "Docking Station", "Headset", "Tablet", "Server", "Other"]
STATUSES = ["Active", "In Repair", "Available", "Retired"]
SEARCH_FIELDS = {"Asset ID": "a.asset_id", "Asset Tag": "a.asset_tag", "Serial No": "a.serial_no"}
COLS = ("ID", "Asset Tag", "Category", "Brand", "Model", "Serial No", "Purchased", "Warranty Exp",
        "Status", "Assigned To", "Department")
BASE_SQL = ("SELECT a.asset_id, a.asset_tag, a.category, b.brand_name, a.model, a.serial_no, a.purchase_date, "
            "a.warranty_exp, a.status, e.name, d.department_name FROM assets a "
            "LEFT JOIN brands b ON b.brand_id=a.brand_id LEFT JOIN employees e ON e.emp_id=a.emp_id "
            "LEFT JOIN departments d ON d.department_id=e.department_id ")


class AssetPage(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.selected_id = None
        self.brand_map = {}
        self.v = {k: tk.StringVar() for k in ("tag", "serial", "category", "brand", "model", "purchase",
                                              "warranty", "status")}
        self.search_text = tk.StringVar()
        self.search_by = tk.StringVar(value="Asset Tag")
        self.dept_filter = tk.StringVar(value="All")
        self.status_filter = tk.StringVar(value="All")
        self.build()
        self.refresh()

    # ------------------------------------------------------------------ layout
    def build(self):
        theme.header(self, "Asset Management", "Register, update, search and assign hardware assets").pack(
            anchor="w", padx=20, pady=(16, 8))

        bar = theme.card(self)
        bar.pack(fill="x", padx=20)
        ttk.Label(bar, text="Search by", style="Card.TLabel").pack(side="left", padx=(14, 6), pady=10)
        ttk.Combobox(bar, textvariable=self.search_by, values=list(SEARCH_FIELDS), state="readonly",
                     width=10).pack(side="left")
        e = ttk.Entry(bar, textvariable=self.search_text, width=15)
        e.pack(side="left", padx=8)
        e.bind("<Return>", lambda _e: self.search())
        ttk.Label(bar, text="Department", style="Card.TLabel").pack(side="left", padx=(10, 6))
        self.dept_cb = ttk.Combobox(bar, textvariable=self.dept_filter, state="readonly", width=11)
        self.dept_cb.pack(side="left")
        ttk.Label(bar, text="Status", style="Card.TLabel").pack(side="left", padx=(10, 6))
        ttk.Combobox(bar, textvariable=self.status_filter, values=["All"] + STATUSES, state="readonly",
                     width=9).pack(side="left")
        theme.button(bar, "Search Asset", self.search, theme.PRIMARY).pack(side="left", padx=(8, 3))
        theme.button(bar, "View All Assets", self.view_all, theme.INFO).pack(side="left", padx=3)

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True, padx=20, pady=12)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        form = theme.card(body)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        form.columnconfigure(1, weight=1)
        ttk.Label(form, text="Asset Details", style="Card.TLabel", font=theme.FONT_BOLD).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=14, pady=(12, 4))
        self.brand_cb = ttk.Combobox(form, textvariable=self.v["brand"], state="readonly", width=19)
        fields = [
            ("Asset Tag *", ttk.Entry(form, textvariable=self.v["tag"], width=20)),
            ("Serial Number *", ttk.Entry(form, textvariable=self.v["serial"], width=20)),
            ("Device Type *", ttk.Combobox(form, textvariable=self.v["category"], values=CATEGORIES,
                                           state="readonly", width=19)),
            ("Brand *", self.brand_cb),
            ("Model *", ttk.Entry(form, textvariable=self.v["model"], width=20)),
            ("Purchase Date *", ttk.Entry(form, textvariable=self.v["purchase"], width=20)),
            ("Warranty Expiry *", ttk.Entry(form, textvariable=self.v["warranty"], width=20)),
            ("Asset Status *", ttk.Combobox(form, textvariable=self.v["status"], values=STATUSES,
                                            state="readonly", width=19)),
        ]
        for i, (label, w) in enumerate(fields, start=1):
            theme.labeled_row(form, i, label, w)
        ttk.Label(form, text="Dates: YYYY-MM-DD", style="Card.TLabel", foreground=theme.MUTED).grid(
            row=9, column=0, columnspan=2, sticky="w", padx=14)

        btns = tk.Frame(form, bg=theme.CARD)
        btns.grid(row=10, column=0, columnspan=2, padx=14, pady=12, sticky="ew")
        btns.columnconfigure((0, 1), weight=1)
        specs = [("Add Asset", self.add, theme.SUCCESS), ("Update Asset", self.update, theme.PRIMARY),
                 ("Delete Asset", self.delete, theme.DANGER), ("Clear Fields", self.clear, theme.MUTED),
                 ("Assign Asset", self.assign_dialog, theme.PURPLE), ("Manage Brands", self.brands_dialog, theme.INFO)]
        for i, (t, c, col) in enumerate(specs):
            theme.button(btns, t, c, col).grid(row=i // 2, column=i % 2, sticky="ew", padx=3, pady=3)

        frame, self.tree = theme.make_tree(body, COLS, (50, 85, 100, 80, 130, 120, 90, 95, 80, 120, 100))
        frame.grid(row=0, column=1, sticky="nsew")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        ttk.Label(body, text="Red row = warranty expired  |  Yellow row = expires within 30 days",
                  style="Muted.TLabel").grid(row=1, column=1, sticky="w", pady=(4, 0))

    # -------------------------------------------------------------------- data
    def refresh(self):
        self.brand_map = make_map("SELECT brand_id, brand_name FROM brands ORDER BY brand_name")
        self.brand_cb["values"] = list(self.brand_map)
        depts = [r[0] for r in query("SELECT department_name FROM departments ORDER BY department_name")]
        self.dept_cb["values"] = ["All"] + depts
        self.load_assets()

    def load_assets(self):
        where, params = [], []
        text = self.search_text.get().strip()
        if text:
            col = SEARCH_FIELDS[self.search_by.get()]
            if col == "a.asset_id":
                if not text.isdigit():
                    messagebox.showwarning("Search", "Asset ID must be a number.")
                    return
                where.append("a.asset_id = ?")
                params.append(int(text))
            else:
                where.append(f"{col} LIKE ?")
                params.append(f"%{text}%")
        if self.dept_filter.get() != "All":
            where.append("d.department_name = ?")
            params.append(self.dept_filter.get())
        if self.status_filter.get() != "All":
            where.append("a.status = ?")
            params.append(self.status_filter.get())
        sql = BASE_SQL + ("WHERE " + " AND ".join(where) + " " if where else "") + "ORDER BY a.asset_id"
        rows = query(sql, params)
        theme.fill_tree(self.tree, rows, tag_fn=lambda v: warranty_state(v[7]) if v[7] and v[8] != "Retired" else "",
                        use_iid=True)

    def search(self):
        self.load_assets()

    def view_all(self):
        self.search_text.set("")
        self.dept_filter.set("All")
        self.status_filter.set("All")
        self.load_assets()

    # ------------------------------------------------------------------- forms
    def on_select(self, _e=None):
        sel = self.tree.selection()
        if not sel:
            return
        vals = self.tree.item(sel[0], "values")
        self.selected_id = int(vals[0])
        for key, idx in (("tag", 1), ("category", 2), ("brand", 3), ("model", 4), ("serial", 5),
                         ("purchase", 6), ("warranty", 7), ("status", 8)):
            self.v[key].set(vals[idx])

    def clear(self):
        for var in self.v.values():
            var.set("")
        self.selected_id = None
        self.tree.selection_remove(self.tree.selection())

    def collect_and_validate(self):
        d = {k: v.get().strip() for k, v in self.v.items()}
        d["tag"], d["serial"] = d["tag"].upper(), d["serial"].upper()
        missing = required_missing({"Asset Tag": d["tag"], "Serial Number": d["serial"], "Device Type": d["category"],
                                    "Brand": d["brand"], "Model": d["model"], "Purchase Date": d["purchase"],
                                    "Warranty Expiry": d["warranty"], "Asset Status": d["status"]})
        if missing:
            messagebox.showwarning("Required fields", "Please fill in: " + ", ".join(missing))
            return None
        pd, wd = parse_date(d["purchase"]), parse_date(d["warranty"])
        if pd is None or wd is None:
            messagebox.showerror("Invalid date", "Dates must be valid and in YYYY-MM-DD format (e.g. 2026-03-15).")
            return None
        if wd < pd:
            messagebox.showerror("Invalid date", "Warranty expiry cannot be before the purchase date.")
            return None
        if d["brand"] not in self.brand_map:
            messagebox.showerror("Brand", "Please choose a brand from the list (use Manage Brands to add one).")
            return None
        own = self.selected_id if self.selected_id else -1
        if query("SELECT 1 FROM assets WHERE asset_tag=? AND asset_id<>?", (d["tag"], own)):
            messagebox.showerror("Duplicate", f"Asset Tag '{d['tag']}' already exists.")
            return None
        if query("SELECT 1 FROM assets WHERE serial_no=? AND asset_id<>?", (d["serial"], own)):
            messagebox.showerror("Duplicate", f"Serial Number '{d['serial']}' already exists.")
            return None
        return d

    def add(self):
        self.selected_id = None
        d = self.collect_and_validate()
        if not d:
            return
        try:
            execute("INSERT INTO assets (asset_tag, category, model, serial_no, purchase_date, warranty_exp, status, "
                    "brand_id) VALUES (?,?,?,?,?,?,?,?)",
                    (d["tag"], d["category"], d["model"], d["serial"], d["purchase"], d["warranty"], d["status"],
                     self.brand_map[d["brand"]]))
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", str(exc))
            return
        messagebox.showinfo("Saved", "Asset added successfully.")
        self.clear()
        self.load_assets()

    def update(self):
        if not self.selected_id:
            messagebox.showwarning("Select", "Select an asset in the table to update.")
            return
        d = self.collect_and_validate()
        if not d:
            return
        try:
            execute("UPDATE assets SET asset_tag=?, category=?, model=?, serial_no=?, purchase_date=?, "
                    "warranty_exp=?, status=?, brand_id=? WHERE asset_id=?",
                    (d["tag"], d["category"], d["model"], d["serial"], d["purchase"], d["warranty"], d["status"],
                     self.brand_map[d["brand"]], self.selected_id))
            if d["status"] in ("Available", "Retired"):
                release_asset(self.selected_id)  # an unassigned/retired asset can't stay with an employee
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", str(exc))
            return
        messagebox.showinfo("Updated", "Asset updated successfully.")
        self.load_assets()

    def delete(self):
        if not self.selected_id:
            messagebox.showwarning("Select", "Select an asset in the table to delete.")
            return
        if not messagebox.askyesno("Confirm delete", f"Delete asset {self.v['tag'].get()}?\n"
                                   "Its assignment and maintenance history will also be deleted."):
            return
        try:
            execute("DELETE FROM assets WHERE asset_id=?", (self.selected_id,))
        except sqlite3.Error as exc:
            messagebox.showerror("Database error", str(exc))
            return
        self.clear()
        self.load_assets()

    # ----------------------------------------------------------------- dialogs
    def assign_dialog(self):
        if not self.selected_id:
            messagebox.showwarning("Select", "Select an asset in the table first.")
            return
        status = self.tree.item(str(self.selected_id), "values")[8]
        if status in ("In Repair", "Retired"):
            messagebox.showwarning("Not allowed", f"A '{status}' asset cannot be assigned.")
            return
        emp_map = make_map("SELECT emp_id, emp_id || ' - ' || name FROM employees ORDER BY name")
        if not emp_map:
            messagebox.showwarning("No employees", "Add an employee first (Employees page).")
            return
        win = tk.Toplevel(self)
        win.title("Assign Asset")
        win.configure(bg=theme.CARD)
        win.resizable(False, False)
        win.transient(self.winfo_toplevel())
        emp_var, date_var = tk.StringVar(), tk.StringVar(value=date.today().isoformat())
        tk.Label(win, text=f"Assign {self.v['tag'].get()}", font=theme.FONT_BOLD, bg=theme.CARD).grid(
            row=0, column=0, columnspan=2, padx=16, pady=(14, 8))
        tk.Label(win, text="Employee", bg=theme.CARD).grid(row=1, column=0, padx=16, pady=6, sticky="w")
        ttk.Combobox(win, textvariable=emp_var, values=list(emp_map), state="readonly", width=30).grid(
            row=1, column=1, padx=(0, 16))
        tk.Label(win, text="Assigned date", bg=theme.CARD).grid(row=2, column=0, padx=16, pady=6, sticky="w")
        ttk.Entry(win, textvariable=date_var, width=32).grid(row=2, column=1, padx=(0, 16))

        def do_assign():
            if not emp_var.get():
                messagebox.showwarning("Required", "Select an employee.", parent=win)
                return
            if parse_date(date_var.get()) is None:
                messagebox.showerror("Invalid date", "Use YYYY-MM-DD.", parent=win)
                return
            assign_asset(self.selected_id, emp_map[emp_var.get()], date_var.get().strip())
            win.destroy()
            self.load_assets()
            messagebox.showinfo("Assigned", "Asset assigned successfully.")

        theme.button(win, "Assign", do_assign, theme.SUCCESS).grid(row=3, column=0, columnspan=2, pady=14)
        win.grab_set()

    def brands_dialog(self):
        win = tk.Toplevel(self)
        win.title("Manage Brands")
        win.geometry("520x420")
        win.configure(bg=theme.BG)
        LookupManager(win, "brands", "brand_id", "brand_name", "Brand", on_change=self.refresh).pack(
            fill="both", expand=True, padx=14, pady=14)
        win.grab_set()
