"""utils/theme.py - colors, fonts, ttk styles and small widget helpers shared by every screen."""
import tkinter as tk
from tkinter import ttk

# ---- palette -------------------------------------------------------------------------------------------
SIDEBAR_BG = "#14123A"      # midnight indigo
SIDEBAR_HOVER = "#262266"
PRIMARY = "#6366F1"         # soft indigo
BG = "#F5F6FF"              # airy lavender-white
CARD = "#FFFFFF"
BORDER = "#E3E6FA"
TEXT = "#1E1B4B"
MUTED = "#6B7280"
SUCCESS = "#10B981"
WARNING = "#F59E0B"
DANGER = "#F43F5E"
INFO = "#06B6D4"
PURPLE = "#8B5CF6"
PINK = "#EC4899"
ORANGE = "#F97316"
NAVY = "#2E2A7A"

# Gradient (start, end) + emoji for each page banner / sidebar item
PAGE_STYLE = {
    "Dashboard":              ("#4338CA", "#06B6D4", "📊"),
    "Asset Management":       ("#4F46E5", "#A78BFA", "💻"),
    "Employee Management":    ("#DB2777", "#8B5CF6", "👥"),
    "Asset Assignment":       ("#0284C7", "#14B8A6", "🔗"),
    "Maintenance Management": ("#EA580C", "#F43F5E", "🛠"),
    "Warranty Management":    ("#059669", "#06B6D4", "🛡"),
    "Reports":                ("#7C3AED", "#EC4899", "📄"),
}
NAV_COLORS = {
    "Dashboard": "#06B6D4", "Assets": "#60A5FA", "Employees": "#F472B6", "Assignments": "#34D399",
    "Maintenance": "#FB923C", "Warranty": "#2DD4BF", "Reports": "#A78BFA",
}

FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_TITLE = ("Segoe UI", 18, "bold")


# ---- colour helpers ------------------------------------------------------------------------------------
def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def blend(c1, c2, t):
    """Colour between c1 and c2 (t = 0..1)."""
    a, b = _rgb(c1), _rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lighten(color, amount=0.85):
    return blend(color, "#FFFFFF", amount)


def darken(color, amount=0.15):
    return blend(color, "#000000", amount)


def draw_gradient(canvas, c1, c2, width, height, tag="grad", vertical=False):
    canvas.delete(tag)
    steps = max(2, (height if vertical else width) // 3)
    for i in range(steps):
        col = blend(c1, c2, i / (steps - 1))
        if vertical:
            y0, y1 = i * height / steps, (i + 1) * height / steps + 1
            canvas.create_rectangle(0, y0, width, y1, fill=col, outline=col, tags=tag)
        else:
            x0, x1 = i * width / steps, (i + 1) * width / steps + 1
            canvas.create_rectangle(x0, 0, x1, height, fill=col, outline=col, tags=tag)
    canvas.tag_lower(tag)


# ---- ttk styling ---------------------------------------------------------------------------------------
def apply_theme(root):
    root.configure(bg=BG)
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", font=FONT, background=BG, foreground=TEXT)
    s.configure("TFrame", background=BG)
    s.configure("TLabel", background=BG, foreground=TEXT)
    s.configure("Muted.TLabel", background=BG, foreground=MUTED)
    s.configure("Title.TLabel", background=BG, foreground=NAVY, font=FONT_TITLE)
    s.configure("Card.TLabel", background=CARD, foreground=TEXT)
    s.configure("TCombobox", padding=5, fieldbackground="white", bordercolor=BORDER, arrowcolor=PRIMARY)
    s.map("TCombobox", bordercolor=[("focus", PRIMARY)], fieldbackground=[("readonly", "white")])
    s.configure("TEntry", padding=5, fieldbackground="white", bordercolor=BORDER)
    s.map("TEntry", bordercolor=[("focus", PRIMARY)])
    s.configure("Treeview", rowheight=31, background="white", fieldbackground="white", bordercolor=BORDER,
                borderwidth=0)
    s.configure("Treeview.Heading", background=NAVY, foreground="white", font=FONT_BOLD, relief="flat",
                padding=9)
    s.map("Treeview.Heading", background=[("active", PRIMARY)])
    s.map("Treeview", background=[("selected", "#DDE1FF")], foreground=[("selected", TEXT)])
    s.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 4, 0, 0))
    s.configure("TNotebook.Tab", padding=(20, 9), font=FONT_BOLD, background="#E0E4FF", foreground=NAVY)
    s.map("TNotebook.Tab", background=[("selected", PRIMARY), ("active", "#C7CCFF")],
          foreground=[("selected", "white")])
    s.configure("Vertical.TScrollbar", background="#C7CCFF", troughcolor=BG, bordercolor=BG, arrowcolor="white")
    s.configure("Horizontal.TScrollbar", background="#C7CCFF", troughcolor=BG, bordercolor=BG, arrowcolor="white")
    s.map("Vertical.TScrollbar", background=[("active", PRIMARY)])
    s.map("Horizontal.TScrollbar", background=[("active", PRIMARY)])


# ---- widgets -------------------------------------------------------------------------------------------
def button(parent, text, command, color=PRIMARY):
    b = tk.Button(parent, text=text, command=command, bg=color, fg="white", activebackground=darken(color, 0.12),
                  activeforeground="white", relief="flat", bd=0, font=FONT_BOLD, padx=16, pady=8,
                  cursor="hand2")
    hover = darken(color, 0.10)
    b.bind("<Enter>", lambda _e: b.config(bg=hover))
    b.bind("<Leave>", lambda _e: b.config(bg=color))
    return b


def card(parent, **kw):
    return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1, **kw)


class Banner(tk.Canvas):
    """Gradient page banner. Always stretches across the page, whatever pack() options the caller passes."""

    def __init__(self, parent, title, subtitle="", height=88):
        c1, c2, icon = PAGE_STYLE.get(title, (PRIMARY, PURPLE, "✨"))
        super().__init__(parent, height=height, highlightthickness=0, bd=0, bg=BG)
        self.c1, self.c2 = c1, c2
        self.create_text(26, 32, text=f"{icon}  {title}", anchor="w", fill="white", font=("Segoe UI", 19, "bold"))
        self.create_text(28, 62, text=subtitle, anchor="w", fill="#EEF2FF", font=("Segoe UI", 10))
        # decorative translucent-looking circles
        self.deco = [self.create_oval(0, 0, 0, 0, fill=blend(c2, "#FFFFFF", 0.22), outline="", tags="deco"),
                     self.create_oval(0, 0, 0, 0, fill=blend(c1, c2, 0.55), outline="", tags="deco"),
                     self.create_oval(0, 0, 0, 0, fill=blend(c2, "#FFFFFF", 0.35), outline="", tags="deco")]
        self.bind("<Configure>", self._redraw)

    def _redraw(self, event):
        w, h = event.width, event.height
        draw_gradient(self, self.c1, self.c2, w, h)
        self.coords(self.deco[0], w - 170, -50, w - 30, 90)
        self.coords(self.deco[1], w - 260, 24, w - 170, 114)
        self.coords(self.deco[2], w - 70, 52, w + 10, 132)
        self.tag_raise("deco")
        for item in self.find_all():
            if self.type(item) == "text":
                self.tag_raise(item)

    def pack(self, **kw):
        kw.pop("anchor", None)
        kw["fill"] = "x"
        super().pack(**kw)


def header(parent, title, subtitle=""):
    return Banner(parent, title, subtitle)


def make_tree(parent, columns, widths=None, height=12):
    """Return (frame, treeview) with both scrollbars and colour tags."""
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height, selectmode="browse")
    configure_columns(tree, columns, widths)
    vs = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    hs = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vs.grid(row=0, column=1, sticky="ns")
    hs.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    tree.tag_configure("odd", background="#F7F8FF")
    tree.tag_configure("expired", background="#FFE4E6", foreground="#9F1239")
    tree.tag_configure("soon", background="#FEF3C7", foreground="#92400E")
    # status colours (applied automatically when a row contains one of these values)
    tree.tag_configure("st_active", foreground="#047857")
    tree.tag_configure("st_available", foreground="#0E7490")
    tree.tag_configure("st_repair", foreground="#C2410C")
    tree.tag_configure("st_retired", foreground="#6B7280")
    tree.tag_configure("st_pending", foreground="#B45309")
    tree.tag_configure("st_progress", foreground="#1D4ED8")
    tree.tag_configure("st_done", foreground="#047857")
    return frame, tree


def configure_columns(tree, columns, widths=None):
    tree["columns"] = columns
    for i, c in enumerate(columns):
        tree.heading(c, text=c)
        tree.column(c, width=(widths[i] if widths else 110), minwidth=60, anchor="w")


STATUS_TAGS = {"Active": "st_active", "Available": "st_available", "In Repair": "st_repair",
               "Retired": "st_retired", "Pending": "st_pending", "In Progress": "st_progress",
               "Completed": "st_done"}


def fill_tree(tree, rows, tag_fn=None, use_iid=False):
    """Replace tree content. If use_iid, the first column value becomes the row id."""
    tree.delete(*tree.get_children())
    for i, r in enumerate(rows):
        values = ["" if v is None else v for v in tuple(r)]
        tag = tag_fn(values) if tag_fn else ""
        if tag:
            tags = [tag]
        else:
            tags = ["odd"] if i % 2 else []
            status = next((STATUS_TAGS[v] for v in values if isinstance(v, str) and v in STATUS_TAGS), None)
            if status:
                tags.append(status)
        tree.insert("", "end", iid=str(values[0]) if use_iid else None, values=values, tags=tags)


def labeled_row(parent, row, text, widget):
    ttk.Label(parent, text=text, style="Card.TLabel").grid(row=row, column=0, sticky="w", padx=(14, 8), pady=5)
    widget.grid(row=row, column=1, sticky="ew", padx=(0, 14), pady=5)
