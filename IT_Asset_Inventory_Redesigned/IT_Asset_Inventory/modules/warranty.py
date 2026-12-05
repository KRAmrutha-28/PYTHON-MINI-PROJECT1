"""modules/warranty.py - Module 6: warranty expiry tracking."""
import tkinter as tk
from tkinter import ttk

from database.db_connection import query
from utils import theme

DAYS = "CAST(julianday(a.warranty_exp) - julianday(date('now','localtime')) AS INTEGER)"
SQL = (f"SELECT a.asset_id, a.asset_tag, a.category, a.model, b.brand_name, a.warranty_exp, {DAYS}, a.status "
       "FROM assets a LEFT JOIN brands b ON b.brand_id=a.brand_id ")
FILTERS = {
    "All assets": "",
    "Expired": f"WHERE {DAYS} < 0 ",
    "Expiring within 30 days": f"WHERE {DAYS} BETWEEN 0 AND 30 ",
    "Valid (more than 30 days)": f"WHERE {DAYS} > 30 ",
}


def _tag(values):
    days = values[6]
    if days == "" or values[7] == "Retired":
        return ""
    return "expired" if int(days) < 0 else ("soon" if int(days) <= 30 else "")


class WarrantyPage(ttk.Frame):
    COLS = ("ID", "Asset Tag", "Category", "Model", "Brand", "Warranty Expiry", "Days Left", "Status")

    def __init__(self, parent):
        super().__init__(parent)
        self.filter_var = tk.StringVar(value="All assets")
        theme.header(self, "Warranty Management", "Expired warranties are red; expiring within 30 days are yellow").pack(
            anchor="w", padx=20, pady=(16, 8))
        bar = theme.card(self)
        bar.pack(fill="x", padx=20)
        ttk.Label(bar, text="Show", style="Card.TLabel").pack(side="left", padx=(14, 6), pady=10)
        cb = ttk.Combobox(bar, textvariable=self.filter_var, values=list(FILTERS), state="readonly", width=26)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda _e: self.load())
        theme.button(bar, "Refresh", self.refresh, theme.PRIMARY).pack(side="left", padx=10)
        self.summary = ttk.Label(bar, text="", style="Card.TLabel", font=theme.FONT_BOLD)
        self.summary.pack(side="right", padx=14)
        frame, self.tree = theme.make_tree(self, self.COLS, (50, 100, 120, 170, 110, 120, 90, 100))
        frame.pack(fill="both", expand=True, padx=20, pady=14)
        self.refresh()

    def refresh(self):
        counts = query(f"SELECT SUM({DAYS} < 0), SUM({DAYS} BETWEEN 0 AND 30), COUNT(*) FROM assets a")[0]
        self.summary.config(text=f"Expired: {counts[0] or 0}   |   Expiring in 30 days: {counts[1] or 0}   |   "
                                 f"Total: {counts[2]}")
        self.load()

    def load(self):
        rows = query(SQL + FILTERS[self.filter_var.get()] + "ORDER BY a.warranty_exp")
        theme.fill_tree(self.tree, rows, tag_fn=_tag, use_iid=True)
