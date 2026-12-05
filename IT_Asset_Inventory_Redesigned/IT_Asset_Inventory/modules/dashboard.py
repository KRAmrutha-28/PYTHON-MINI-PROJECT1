"""modules/dashboard.py - Module 1: KPI cards and Matplotlib charts."""
import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from database.db_connection import query
from utils import theme

KPIS = [
    ("total", "Total Assets", "SELECT COUNT(*) FROM assets", theme.PRIMARY),
    ("active", "Active Assets", "SELECT COUNT(*) FROM assets WHERE status='Active'", theme.SUCCESS),
    ("avail", "Available Assets", "SELECT COUNT(*) FROM assets WHERE status='Available'", theme.INFO),
    ("repair", "Under Repair", "SELECT COUNT(*) FROM assets WHERE status='In Repair'", theme.WARNING),
    ("expired", "Expired Warranty",
     "SELECT COUNT(*) FROM assets WHERE warranty_exp < date('now','localtime') AND status<>'Retired'", theme.DANGER),
    ("soon", "Expiring in 30 Days",
     "SELECT COUNT(*) FROM assets WHERE warranty_exp BETWEEN date('now','localtime') AND "
     "date('now','localtime','+30 days') AND status<>'Retired'", theme.PURPLE),
]
STATUS_COLORS = {"Active": "#10B981", "Available": "#06B6D4", "In Repair": "#F59E0B", "Retired": "#A1A8C1"}
KPI_ICONS = {"total": "🖥", "active": "✅", "avail": "📦", "repair": "🛠", "expired": "⛔", "soon": "⏳"}
# (accent start, accent end) for the top strip, icon chip and number of each KPI card
KPI_GRADIENTS = {"total": ("#6366F1", "#A78BFA"), "active": ("#10B981", "#6EE7B7"), "avail": ("#06B6D4", "#67E8F9"),
                 "repair": ("#F59E0B", "#FCD34D"), "expired": ("#F43F5E", "#FDA4AF"), "soon": ("#8B5CF6", "#E879F9")}
KPI_NOTES = {"total": "all registered hardware", "active": "assigned & in use", "avail": "ready to assign",
             "repair": "in the workshop", "expired": "need attention", "soon": "renew soon"}
PALETTE = ["#6366F1", "#EC4899", "#10B981", "#F59E0B", "#06B6D4", "#8B5CF6", "#F97316", "#3B82F6"]


class DashboardPage(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        theme.header(self, "Dashboard", "Live overview of your IT hardware inventory").pack(
            anchor="w", padx=22, pady=(18, 10))
        row = ttk.Frame(self)
        row.pack(fill="x", padx=22)
        self.value_labels = {}
        for i, (key, title, _sql, color) in enumerate(KPIS):
            row.columnconfigure(i, weight=1, uniform="k")
            c1, c2 = KPI_GRADIENTS[key]
            c = tk.Canvas(row, height=112, highlightthickness=1, highlightbackground=theme.BORDER, bd=0, bg="white")
            c.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 10, 0))
            c.bind("<Configure>", lambda e, cv=c, a=c1, b=c2: (
                theme.draw_gradient(cv, a, b, e.width, 6, tag="strip"),
                cv.coords("chip", e.width - 58, 22, e.width - 16, 64),
                cv.coords("icon", e.width - 37, 43)))
            c.create_oval(0, 0, 0, 0, fill=theme.lighten(c1, 0.86), outline="", tags="chip")
            c.create_text(0, 0, text=KPI_ICONS[key], font=("Segoe UI Emoji", 16), fill=c1, tags="icon")
            c.create_text(18, 52, text="0", font=("Segoe UI", 30, "bold"), fill=theme.darken(c1, 0.12), anchor="w",
                          tags="val")
            c.create_text(18, 84, text=title, font=theme.FONT_BOLD, fill=theme.TEXT, anchor="w")
            c.create_text(18, 100, text=KPI_NOTES[key], font=("Segoe UI", 8), fill=theme.MUTED, anchor="w")
            self.value_labels[key] = c
        self.chart_holder = theme.card(self)
        self.chart_holder.pack(fill="both", expand=True, padx=22, pady=18)
        self.canvas = None
        self.refresh()

    def refresh(self):
        for key, _t, sql, _c in KPIS:
            self.value_labels[key].itemconfigure("val", text=str(query(sql)[0][0] or 0))
        self.draw_charts()

    def draw_charts(self):
        dept = query("SELECT COALESCE(d.department_name,'Unassigned'), COUNT(*) FROM assets a "
                     "LEFT JOIN employees e ON e.emp_id=a.emp_id LEFT JOIN departments d ON d.department_id=e.department_id "
                     "GROUP BY 1 ORDER BY 2 DESC")
        status = query("SELECT status, COUNT(*) FROM assets GROUP BY status")
        cat = query("SELECT category, COUNT(*) FROM assets GROUP BY category ORDER BY 2 DESC LIMIT 8")

        fig = Figure(figsize=(11, 3.9), dpi=100, facecolor="white")
        ax1, ax2, ax3 = fig.add_subplot(131), fig.add_subplot(132), fig.add_subplot(133)

        if dept:
            bars = ax1.bar([r[0] for r in dept], [r[1] for r in dept],
                           color=[PALETTE[i % len(PALETTE)] for i in range(len(dept))], width=0.62)
            ax1.bar_label(bars, fontsize=8, fontweight="bold", color="#1E1B4B", padding=3)
        ax1.set_title("Assets by Department", fontsize=11, fontweight="bold", color="#2E2A7A", pad=12, loc="left")
        ax1.tick_params(axis="x", labelrotation=35, labelsize=8)
        if status:
            ax2.pie([r[1] for r in status], labels=[r[0] for r in status], autopct="%1.0f%%", startangle=90,
                    colors=[STATUS_COLORS.get(r[0], "#64748B") for r in status], pctdistance=0.78,
                    textprops={"fontsize": 8},
                    wedgeprops={"width": 0.45, "edgecolor": "white", "linewidth": 2})
            ax2.text(0, 0, str(sum(r[1] for r in status)), ha="center", va="center", fontsize=18,
                     fontweight="bold", color="#2E2A7A")
        ax2.set_title("Assets by Status", fontsize=11, fontweight="bold", color="#2E2A7A", pad=12, loc="left")
        if cat:
            names, vals = [r[0] for r in cat][::-1], [r[1] for r in cat][::-1]
            hb = ax3.barh(names, vals, color=[PALETTE[(len(cat) - 1 - i) % len(PALETTE)] for i in range(len(cat))],
                          height=0.65)
            ax3.bar_label(hb, fontsize=8, fontweight="bold", color="#1E1B4B", padding=3)
        ax3.set_title("Assets by Device Type", fontsize=11, fontweight="bold", color="#2E2A7A", pad=12, loc="left")
        ax3.tick_params(labelsize=8)
        for ax in (ax1, ax3):
            ax.spines[["top", "right"]].set_visible(False)
            ax.spines[["left", "bottom"]].set_color("#E3E6FA")
            ax.set_facecolor("white")
            ax.tick_params(colors="#6B7280", length=0)
            ax.grid(axis="y" if ax is ax1 else "x", color="#EEF0FD", linewidth=0.9)
            ax.set_axisbelow(True)
        fig.tight_layout(pad=2)

        if self.canvas:
            self.canvas.get_tk_widget().destroy()
        self.canvas = FigureCanvasTkAgg(fig, master=self.chart_holder)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)
