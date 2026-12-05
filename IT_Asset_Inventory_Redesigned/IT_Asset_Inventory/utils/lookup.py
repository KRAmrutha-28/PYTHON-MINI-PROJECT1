"""utils/lookup.py - helpers for combobox data and a reusable 'manage a lookup table' panel."""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

from database.db_connection import query, execute
from utils import theme


def make_map(sql, params=(), fmt=None):
    """Run a query whose first column is an id; return {label: id}. Label = fmt(row) or column 2."""
    rows = query(sql, params)
    return {(fmt(r) if fmt else str(r[1])): r[0] for r in rows}


class LookupManager(ttk.Frame):
    """Add / rename / delete rows of a simple (id, name) table such as departments or brands."""

    def __init__(self, parent, table, id_col, name_col, label, on_change=None):
        super().__init__(parent)
        self.table, self.id_col, self.name_col, self.label = table, id_col, name_col, label
        self.on_change = on_change
        self.name_var = tk.StringVar()
        bar = theme.card(self)
        bar.pack(fill="x", pady=(0, 8))
        ttk.Label(bar, text=f"{label} name", style="Card.TLabel").pack(side="left", padx=(14, 8), pady=12)
        ttk.Entry(bar, textvariable=self.name_var, width=30).pack(side="left", pady=12)
        for text, cmd, color in (("Add", self.add, theme.SUCCESS), ("Rename", self.rename, theme.PRIMARY),
                                 ("Delete", self.delete, theme.DANGER)):
            theme.button(bar, text, cmd, color).pack(side="left", padx=(8, 0), pady=12)
        frame, self.tree = theme.make_tree(self, ("ID", label), (80, 300), height=10)
        frame.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)
        self.refresh()

    def refresh(self):
        rows = query(f"SELECT {self.id_col}, {self.name_col} FROM {self.table} ORDER BY {self.name_col}")
        theme.fill_tree(self.tree, rows, use_iid=True)

    def on_select(self, _e=None):
        sel = self.tree.selection()
        if sel:
            self.name_var.set(self.tree.item(sel[0], "values")[1])

    def _name(self):
        name = self.name_var.get().strip()
        if not name:
            messagebox.showwarning("Required", f"Please enter a {self.label.lower()} name.")
            return None
        return name

    def _done(self):
        self.name_var.set("")
        self.refresh()
        if self.on_change:
            self.on_change()

    def add(self):
        name = self._name()
        if not name:
            return
        try:
            execute(f"INSERT INTO {self.table} ({self.name_col}) VALUES (?)", (name,))
            self._done()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate", f"{self.label} '{name}' already exists.")

    def rename(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", f"Select a {self.label.lower()} in the table first.")
            return
        name = self._name()
        if not name:
            return
        try:
            execute(f"UPDATE {self.table} SET {self.name_col}=? WHERE {self.id_col}=?", (name, sel[0]))
            self._done()
        except sqlite3.IntegrityError:
            messagebox.showerror("Duplicate", f"{self.label} '{name}' already exists.")

    def delete(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showwarning("Select", f"Select a {self.label.lower()} in the table first.")
            return
        if not messagebox.askyesno("Confirm delete", f"Delete this {self.label.lower()}?"):
            return
        try:
            execute(f"DELETE FROM {self.table} WHERE {self.id_col}=?", (sel[0],))
            self._done()
        except sqlite3.IntegrityError:
            messagebox.showerror("In use", f"This {self.label.lower()} is in use and cannot be deleted.")
