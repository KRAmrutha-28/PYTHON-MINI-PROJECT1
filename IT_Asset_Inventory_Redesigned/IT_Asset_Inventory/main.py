"""
main.py - entry point.   Run with:  python main.py
Login screen -> main window (sidebar + pages). All pages share one SQLite database.
"""
import tkinter as tk
from tkinter import messagebox

from authentication.login import LoginFrame
from database.db_connection import initialize_database
from modules.asset_management import AssetPage
from modules.assignment import AssignmentPage
from modules.dashboard import DashboardPage
from modules.employee_management import EmployeePage
from modules.maintenance import MaintenancePage
from modules.reports import ReportsPage
from modules.warranty import WarrantyPage
from utils import theme

NAV = [("Dashboard", "📊", DashboardPage), ("Assets", "💻", AssetPage), ("Employees", "👥", EmployeePage),
       ("Assignments", "🔗", AssignmentPage), ("Maintenance", "🛠", MaintenancePage),
       ("Warranty", "🛡", WarrantyPage), ("Reports", "📄", ReportsPage)]


class MainWindow(tk.Frame):
    def __init__(self, parent, user_name, on_logout):
        super().__init__(parent, bg=theme.BG)
        side = tk.Frame(self, bg=theme.SIDEBAR_BG, width=250)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        # gradient logo block
        logo = tk.Canvas(side, height=104, highlightthickness=0, bd=0, bg=theme.SIDEBAR_BG)
        logo.pack(fill="x")
        logo.bind("<Configure>", lambda e: (theme.draw_gradient(logo, "#4338CA", "#DB2777", e.width, e.height),
                                            logo.tag_raise("txt")))
        logo.create_text(20, 40, text="🖥  IT Asset Inventory", anchor="w", fill="white",
                         font=("Segoe UI", 15, "bold"), tags="txt")
        logo.create_text(22, 72, text=f"👤  {user_name}", anchor="w", fill="#FCE7F3",
                         font=("Segoe UI", 10), tags="txt")
        tk.Label(side, text="NAVIGATION", font=("Segoe UI", 8, "bold"), bg=theme.SIDEBAR_BG, fg="#8B93F5",
                 anchor="w").pack(fill="x", padx=22, pady=(20, 8))

        content = tk.Frame(self, bg=theme.BG)
        content.pack(side="left", fill="both", expand=True)
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        self.pages, self.buttons, self.accents = {}, {}, {}
        self.active_btn = None
        for name, icon, cls in NAV:
            page = cls(content)
            page.grid(row=0, column=0, sticky="nsew")
            self.pages[name] = page
            accent = theme.NAV_COLORS.get(name, theme.PRIMARY)
            row = tk.Frame(side, bg=theme.SIDEBAR_BG, cursor="hand2")
            row.pack(fill="x", pady=2, padx=(0, 12))
            bar = tk.Frame(row, bg=theme.SIDEBAR_BG, width=4)
            bar.pack(side="left", fill="y")
            b = tk.Label(row, text=f"  {icon}   {name}", font=("Segoe UI", 11), bg=theme.SIDEBAR_BG,
                         fg="#C7CCFF", anchor="w", padx=14, pady=12, cursor="hand2")
            b.pack(side="left", fill="x", expand=True)
            self.buttons[name] = b
            self.accents[name] = (row, bar, accent)
            for w in (row, bar, b):
                w.bind("<Button-1>", lambda _e, n=name: self.show(n))
                w.bind("<Enter>", lambda _e, n=name: self._hover(n, True))
                w.bind("<Leave>", lambda _e, n=name: self._hover(n, False))
        logout = tk.Label(side, text="  ⏻   Logout", font=("Segoe UI", 11, "bold"), bg="#9F1239", fg="white",
                          anchor="w", padx=16, pady=11, cursor="hand2")
        logout.pack(side="bottom", fill="x", padx=16, pady=16)
        logout.bind("<Button-1>", lambda _e: on_logout() if messagebox.askyesno("Logout", "Sign out now?") else None)
        logout.bind("<Enter>", lambda _e: logout.config(bg="#E11D48"))
        logout.bind("<Leave>", lambda _e: logout.config(bg="#9F1239"))
        self.active_btn = None
        self.show("Dashboard")

    def _paint(self, name, bg, fg, bar_color):
        row, bar, _accent = self.accents[name]
        row.config(bg=bg)
        bar.config(bg=bar_color)
        self.buttons[name].config(bg=bg, fg=fg, font=("Segoe UI", 11, "bold" if bg == "#2F2B86" else "normal"))

    def _hover(self, name, inside):
        if self.buttons[name] is self.active_btn:
            return
        if inside:
            self._paint(name, theme.SIDEBAR_HOVER, "white", self.accents[name][2])
        else:
            self._paint(name, theme.SIDEBAR_BG, "#C7CCFF", theme.SIDEBAR_BG)

    def show(self, name):
        if self.active_btn:
            for n, b in self.buttons.items():
                if b is self.active_btn:
                    self._paint(n, theme.SIDEBAR_BG, "#C7CCFF", theme.SIDEBAR_BG)
        self.active_btn = self.buttons[name]
        self._paint(name, "#2F2B86", "white", self.accents[name][2])
        page = self.pages[name]
        page.tkraise()
        page.refresh() if hasattr(page, "refresh") else None


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("IT Asset & Computer Peripheral Inventory System")
        self.root.geometry("1400x800")
        self.root.minsize(1150, 680)
        theme.apply_theme(self.root)
        self.show_login()

    def _clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    def show_login(self):
        self._clear()
        LoginFrame(self.root, self.show_main).pack(fill="both", expand=True)

    def show_main(self, user_name):
        self._clear()
        MainWindow(self.root, user_name, self.show_login).pack(fill="both", expand=True)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    try:
        initialize_database()
    except Exception as exc:
        r = tk.Tk()
        r.withdraw()
        messagebox.showerror("Startup error", f"Could not prepare the database:\n{exc}")
        raise SystemExit(1)
    App().run()
