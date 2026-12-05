"""modules/reports.py - Module 7: reports with CSV and Excel export."""
import csv
import os
import tkinter as tk
from datetime import date
from tkinter import ttk, messagebox, filedialog

from database.db_connection import query, BASE_DIR
from utils import theme

REPORTS = {
    "Asset Inventory Report": (
        "SELECT a.asset_id, a.asset_tag, a.category, b.brand_name, a.model, a.serial_no, a.purchase_date, "
        "a.warranty_exp, a.status, e.name, d.department_name FROM assets a "
        "LEFT JOIN brands b ON b.brand_id=a.brand_id LEFT JOIN employees e ON e.emp_id=a.emp_id "
        "LEFT JOIN departments d ON d.department_id=e.department_id ORDER BY a.asset_id",
        ("ID", "Asset Tag", "Category", "Brand", "Model", "Serial No", "Purchased", "Warranty Exp", "Status",
         "Assigned To", "Department")),
    "Employee-wise Asset Report": (
        "SELECT e.name, d.department_name, a.asset_tag, a.category, a.model, a.serial_no, "
        "(SELECT MAX(x.assigned_date) FROM asset_assignments x WHERE x.asset_id=a.asset_id AND x.return_date IS NULL) "
        "FROM employees e LEFT JOIN departments d ON d.department_id=e.department_id "
        "LEFT JOIN assets a ON a.emp_id=e.emp_id ORDER BY e.name, a.asset_tag",
        ("Employee", "Department", "Asset Tag", "Category", "Model", "Serial No", "Assigned On")),
    "Department-wise Asset Report": (
        "SELECT d.department_name, COUNT(a.asset_id), SUM(CASE WHEN a.status='Active' THEN 1 ELSE 0 END), "
        "SUM(CASE WHEN a.status='Available' THEN 1 ELSE 0 END), SUM(CASE WHEN a.status='In Repair' THEN 1 ELSE 0 END), "
        "SUM(CASE WHEN a.status='Retired' THEN 1 ELSE 0 END) FROM departments d "
        "LEFT JOIN employees e ON e.department_id=d.department_id LEFT JOIN assets a ON a.emp_id=e.emp_id "
        "GROUP BY d.department_id ORDER BY d.department_name",
        ("Department", "Total Assets", "Active", "Available", "In Repair", "Retired")),
    "Maintenance Report": (
        "SELECT m.maintenance_id, a.asset_tag, a.category, a.model, m.issue_description, m.maintenance_date, "
        "m.repair_status, m.cost FROM maintenance m JOIN assets a ON a.asset_id=m.asset_id ORDER BY m.maintenance_date DESC",
        ("ID", "Asset Tag", "Category", "Model", "Issue", "Date", "Repair Status", "Cost")),
}


def export_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig so Excel opens it cleanly
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(["" if v is None else v for v in r] for r in rows)


def export_excel(path, headers, rows, title="Report"):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = title[:30]
    ws.append(list(headers))
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1E3A8A")
    for r in rows:
        ws.append(["" if v is None else v for v in r])
    for i, h in enumerate(headers, start=1):
        width = max([len(str(h))] + [len(str(r[i - 1])) for r in rows if r[i - 1] is not None]) + 3
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = min(width, 50)
    wb.save(path)


class ReportsPage(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.report_var = tk.StringVar(value=list(REPORTS)[0])
        self.headers, self.rows = (), []
        theme.header(self, "Reports", "Generate reports and export them to CSV or Excel").pack(
            anchor="w", padx=20, pady=(16, 8))
        bar = theme.card(self)
        bar.pack(fill="x", padx=20)
        ttk.Label(bar, text="Report", style="Card.TLabel").pack(side="left", padx=(14, 6), pady=10)
        ttk.Combobox(bar, textvariable=self.report_var, values=list(REPORTS), state="readonly", width=30).pack(side="left")
        theme.button(bar, "Generate Report", self.generate, theme.PRIMARY).pack(side="left", padx=10)
        theme.button(bar, "Export CSV", lambda: self.export("csv"), theme.SUCCESS).pack(side="left", padx=4)
        theme.button(bar, "Export Excel", lambda: self.export("xlsx"), theme.PURPLE).pack(side="left", padx=4)
        self.count = ttk.Label(bar, text="", style="Card.TLabel", font=theme.FONT_BOLD)
        self.count.pack(side="right", padx=14)
        frame, self.tree = theme.make_tree(self, ("",), (200,))
        frame.pack(fill="both", expand=True, padx=20, pady=14)
        self.generate()

    def refresh(self):
        self.generate()

    def generate(self):
        sql, headers = REPORTS[self.report_var.get()]
        self.headers = headers
        self.rows = [tuple(r) for r in query(sql)]
        theme.configure_columns(self.tree, headers, [130] * len(headers))
        theme.fill_tree(self.tree, self.rows)
        self.count.config(text=f"{len(self.rows)} rows")

    def export(self, kind):
        if not self.rows:
            messagebox.showwarning("Nothing to export", "Generate a report with data first.")
            return
        folder = os.path.join(BASE_DIR, "exports")
        os.makedirs(folder, exist_ok=True)
        name = self.report_var.get().lower().replace(" ", "_").replace("-", "_") + f"_{date.today():%Y%m%d}"
        ext = ".csv" if kind == "csv" else ".xlsx"
        path = filedialog.asksaveasfilename(initialdir=folder, initialfile=name + ext, defaultextension=ext,
                                            filetypes=[("CSV file" if kind == "csv" else "Excel file", "*" + ext)])
        if not path:
            return
        try:
            if kind == "csv":
                export_csv(path, self.headers, self.rows)
            else:
                export_excel(path, self.headers, self.rows, self.report_var.get())
        except OSError as exc:
            messagebox.showerror("Export failed", f"Could not save the file (is it open in Excel?)\n{exc}")
            return
        messagebox.showinfo("Exported", f"Report saved to:\n{path}")
