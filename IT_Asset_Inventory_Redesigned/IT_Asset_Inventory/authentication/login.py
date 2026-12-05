"""authentication/login.py - administrator login screen."""
import tkinter as tk
from tkinter import ttk, messagebox

from database.db_connection import query, verify_password
from utils import theme


def authenticate(username, password):
    """Return the user's full name if the credentials are valid, else None."""
    rows = query("SELECT password_hash, full_name FROM users WHERE username=?", (username.strip(),))
    if rows and verify_password(password, rows[0]["password_hash"]):
        return rows[0]["full_name"] or username
    return None


class LoginFrame(tk.Frame):
    W, H, LEFT = 860, 500, 400

    def __init__(self, parent, on_success):
        super().__init__(parent, bg=theme.SIDEBAR_BG)
        self.on_success = on_success
        self.user_var, self.pass_var = tk.StringVar(), tk.StringVar()

        # full-window gradient background with soft colour blobs
        self.bg = tk.Canvas(self, highlightthickness=0, bd=0, bg=theme.SIDEBAR_BG)
        self.bg.place(x=0, y=0, relwidth=1, relheight=1)
        self.bg.bind("<Configure>", self._paint_bg)

        shadow = tk.Frame(self, bg="#0B0930", width=self.W, height=self.H)
        shadow.place(relx=0.5, rely=0.5, anchor="center", x=8, y=10)
        box = tk.Frame(self, bg="white", width=self.W, height=self.H)
        box.place(relx=0.5, rely=0.5, anchor="center")
        box.pack_propagate(False)

        # ---- left: brand panel -------------------------------------------------------------------------
        left = tk.Canvas(box, width=self.LEFT, height=self.H, highlightthickness=0, bd=0, bg="#4338CA")
        left.pack(side="left", fill="y")
        theme.draw_gradient(left, "#4338CA", "#DB2777", self.LEFT, self.H, vertical=True)
        left.create_oval(self.LEFT - 150, -90, self.LEFT + 90, 150, fill=theme.blend("#4338CA", "#DB2777", 0.62), outline="")
        left.create_oval(-80, self.H - 150, 130, self.H + 60, fill=theme.blend("#4338CA", "#DB2777", 0.35), outline="")
        left.create_oval(self.LEFT - 120, self.H - 120, self.LEFT - 40, self.H - 40,
                         fill=theme.blend("#DB2777", "#FFFFFF", 0.25), outline="")
        left.create_text(40, 70, text="🖥", font=("Segoe UI Emoji", 30), fill="white", anchor="w")
        left.create_text(40, 128, text="IT Asset\nInventory", font=("Segoe UI", 28, "bold"), fill="white", anchor="w")
        left.create_text(42, 196, text="Track hardware, people, repairs\nand warranties in one place.",
                         font=("Segoe UI", 11), fill="#EEF2FF", anchor="nw")
        for i, (icon, text) in enumerate((("📊", "Live dashboard & charts"), ("🔗", "Assignments with full history"),
                                          ("🛡", "Warranty & repair tracking"))):
            y = 300 + i * 40
            left.create_oval(40, y - 14, 68, y + 14, fill=theme.blend("#4338CA", "#FFFFFF", 0.25), outline="")
            left.create_text(54, y, text=icon, font=("Segoe UI Emoji", 11), fill="white")
            left.create_text(82, y, text=text, font=("Segoe UI", 11), fill="white", anchor="w")

        # ---- right: form -------------------------------------------------------------------------------
        body = tk.Frame(box, bg="white", padx=48)
        body.pack(side="left", fill="both", expand=True)
        tk.Frame(body, bg="white", height=78).pack()
        tk.Label(body, text="Welcome back 👋", font=("Segoe UI", 20, "bold"), bg="white", fg=theme.NAVY).pack(anchor="w")
        tk.Label(body, text="Sign in to manage your IT hardware", font=theme.FONT, bg="white",
                 fg=theme.MUTED).pack(anchor="w", pady=(2, 26))

        tk.Label(body, text="Username", bg="white", font=theme.FONT_BOLD, fg=theme.TEXT).pack(anchor="w")
        self.user_entry = ttk.Entry(body, textvariable=self.user_var, width=34)
        self.user_entry.pack(pady=(4, 16), ipady=5, fill="x")
        tk.Label(body, text="Password", bg="white", font=theme.FONT_BOLD, fg=theme.TEXT).pack(anchor="w")
        pw = ttk.Entry(body, textvariable=self.pass_var, show="•", width=34)
        pw.pack(pady=(4, 26), ipady=5, fill="x")

        theme.button(body, "Sign In  →", self.login, theme.PRIMARY).pack(fill="x", ipady=5)
        tk.Label(body, text="Secure sign-in  •  salted password hashing", font=("Segoe UI", 8), bg="white",
                 fg=theme.MUTED).pack(pady=(18, 0))
        self.user_entry.focus_set()
        for w in (self.user_entry, pw):
            w.bind("<Return>", lambda _e: self.login())

    def _paint_bg(self, e):
        c = self.bg
        theme.draw_gradient(c, "#14123A", "#3B1D7A", e.width, e.height, tag="grad", vertical=True)
        c.delete("blob")
        for x, y, r, col in ((0.10, 0.16, 190, "#6366F1"), (0.90, 0.88, 240, "#EC4899"),
                             (0.88, 0.10, 120, "#06B6D4"), (0.08, 0.90, 130, "#8B5CF6")):
            cx, cy = x * e.width, y * e.height
            c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=theme.blend("#14123A", col, 0.30), outline="",
                          tags="blob")
        c.tag_lower("blob")
        c.tag_lower("grad")

    def login(self):
        user, pwd = self.user_var.get(), self.pass_var.get()
        if not user.strip() or not pwd:
            messagebox.showwarning("Login", "Please enter both username and password.")
            return
        try:
            name = authenticate(user, pwd)
        except Exception as exc:  # database problems
            messagebox.showerror("Database error", f"Could not read the user table:\n{exc}")
            return
        if name is None:
            messagebox.showerror("Login failed", "Invalid username or password.")
            self.pass_var.set("")
            return
        self.on_success(name)
