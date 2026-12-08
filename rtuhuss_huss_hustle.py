"""Native Python desktop prototype for RTU Huss, Huss, Hustle."""

import os
import hashlib
import hmac
import secrets
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "rtu_marketplace.sqlite3"
TCL_ROOT = ROOT / ".runtime-tcl"
if (TCL_ROOT / "tcl8.6" / "init.tcl").exists():
    os.environ.setdefault("TCL_LIBRARY", str(TCL_ROOT / "tcl8.6"))
    os.environ.setdefault("TK_LIBRARY", str(TCL_ROOT / "tk8.6"))

INK, MUTED, PAPER, WHITE = "#083c5d", "#647686", "#f4f8fa", "#ffffff"
GREEN, PALE_GREEN, LINE = "#2eaa70", "#e6f4ec", "#d8e1e7"
GOLD, CYAN, SLATE = "#f5bd41", "#2989b9", "#1c2833"


def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


def initialize():
    with connect() as db:
        migrations = {
            "users": {"user_id": "id", "full_name": "name", "business_name": "business"},
            "listings": {"listing_id": "id"},
            "inquiries": {"inquiry_id": "id"},
            "orders": {"order_id": "id"},
            "reviews": {"review_id": "id"},
        }
        for table, columns in migrations.items():
            existing = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
            for old, new in columns.items():
                if old in existing and new not in existing:
                    db.execute(f"ALTER TABLE {table} RENAME COLUMN {old} TO {new}")
                    existing.remove(old)
                    existing.add(new)
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id INTEGER PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
          email TEXT NOT NULL UNIQUE, contact TEXT DEFAULT '', business TEXT DEFAULT '',
          bio TEXT DEFAULT '', location TEXT DEFAULT '', password_hash TEXT
        );
        CREATE TABLE IF NOT EXISTS listings (
          id INTEGER PRIMARY KEY, seller_id INTEGER NOT NULL REFERENCES users(id),
          name TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('Product','Service')),
          category TEXT NOT NULL, description TEXT DEFAULT '', price REAL NOT NULL CHECK(price>=0),
          availability TEXT NOT NULL DEFAULT 'Available', portfolio TEXT DEFAULT '',
          featured INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS inquiries (
          id INTEGER PRIMARY KEY, listing_id INTEGER NOT NULL REFERENCES listings(id),
          buyer_id INTEGER NOT NULL REFERENCES users(id), message TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS orders (
          id INTEGER PRIMARY KEY, listing_id INTEGER NOT NULL REFERENCES listings(id),
          buyer_id INTEGER NOT NULL REFERENCES users(id), details TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'Pending', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
          updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS reviews (
          id INTEGER PRIMARY KEY, order_id INTEGER NOT NULL UNIQUE REFERENCES orders(id),
          reviewer_id INTEGER NOT NULL REFERENCES users(id), rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
          comment TEXT DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """)
        columns = {row[1] for row in db.execute("PRAGMA table_info(users)")}
        if "password_hash" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")


class MarketApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RTU Huss, Huss, Hustle")
        screen_width, screen_height = self.winfo_screenwidth(), self.winfo_screenheight()
        width, height = min(1260, screen_width - 40), min(760, screen_height - 80)
        self.geometry(f"{width}x{height}+20+20")
        self.minsize(min(990, screen_width), min(600, screen_height))
        self.after(100, lambda: self.state("zoomed"))
        self.configure(bg=PAPER)
        self.active_user = None
        self.view = "explore"
        self.users = []
        self.listings = {}
        self.orders = {}
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.style.configure("TFrame", background=PAPER)
        self.style.configure("White.TFrame", background=WHITE)
        self.style.configure("Side.TFrame", background=WHITE)
        self.style.configure("TLabel", background=PAPER, foreground=INK, font=("Segoe UI", 10))
        self.style.configure("Muted.TLabel", foreground=MUTED)
        self.style.configure("Title.TLabel", font=("Segoe UI Semibold", 25), foreground=INK)
        self.style.configure("Section.TLabel", font=("Segoe UI Semibold", 14), foreground=INK)
        self.style.configure("Brand.TLabel", background=WHITE, font=("Segoe UI Semibold", 12), foreground=INK)
        self.style.configure("BrandSub.TLabel", background=WHITE, foreground=MUTED, font=("Segoe UI Semibold", 7))
        self.style.configure("TButton", font=("Segoe UI Semibold", 9), padding=(12, 8), background="#edf1f4", foreground=INK, borderwidth=0)
        self.style.map("TButton", background=[("active", "#dfe6eb")])
        self.style.configure("Primary.TButton", background=INK, foreground=WHITE)
        self.style.map("Primary.TButton", background=[("active", "#29415f")], foreground=[("active", WHITE)])
        self.style.configure("Accent.TButton", background=GOLD, foreground=INK)
        self.style.map("Accent.TButton", background=[("active", "#e6aa28")])
        self.style.configure("Nav.TButton", background=WHITE, foreground="#657487", anchor="w", padding=(13, 10))
        self.style.map("Nav.TButton", background=[("active", "#f1f5f6")])
        self.style.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=INK, rowheight=32, borderwidth=0, font=("Segoe UI", 9))
        self.style.configure("Treeview.Heading", background="#f2f5f6", foreground=MUTED, font=("Segoe UI Semibold", 8), relief="flat", padding=9)
        self.style.map("Treeview", background=[("selected", PALE_GREEN)], foreground=[("selected", INK)])
        self.style.configure("TEntry", padding=9, fieldbackground=WHITE)
        self.style.configure("TCombobox", padding=8, fieldbackground=WHITE)
        self._show_auth_page("welcome")

    def _build_shell(self):
        shell = ttk.Frame(self)
        shell.pack(fill="both", expand=True)
        shell.columnconfigure(1, weight=1)
        shell.rowconfigure(0, weight=1)

        side = ttk.Frame(shell, style="Side.TFrame", width=218, padding=(15, 25))
        side.grid(row=0, column=0, sticky="ns")
        side.grid_propagate(False)
        logo = tk.Canvas(side, width=42, height=42, bg=WHITE, highlightthickness=0)
        logo.create_polygon(3, 13, 13, 18, 19, 16, 17, 22, 10, 22, 19, 28, 23, 23, 21, 17, 16, 12, fill=INK, outline=INK)
        logo.create_polygon(39, 13, 29, 18, 23, 16, 25, 22, 32, 22, 23, 28, 19, 23, 21, 17, 26, 12, fill=INK, outline=INK)
        logo.create_polygon(22, 4, 16, 22, 22, 21, 18, 37, 29, 17, 23, 18, 26, 4, fill=GOLD, outline=INK, width=1)
        logo.grid(row=0, column=0, sticky="w", padx=4)
        brand_copy = ttk.Frame(side, style="Side.TFrame")
        brand_copy.grid(row=0, column=1, sticky="w", padx=(9, 0))
        ttk.Label(brand_copy, text="HUSS, HUSS,\nHUSTLE", style="Brand.TLabel", font=("Segoe UI Semibold", 9), justify="left").pack(anchor="w")
        ttk.Label(brand_copy, text="RTU STUDENT MARKET", style="BrandSub.TLabel").pack(anchor="w")
        side.columnconfigure(1, weight=1)
        ttk.Label(side, text="MARKETPLACE", style="Muted.TLabel", font=("Segoe UI Semibold", 8)).grid(row=1, column=0, columnspan=2, sticky="w", padx=8, pady=(37, 9))
        self.nav_buttons = {}
        for row, (key, label, icon) in enumerate((("explore", "Explore", "⌕"), ("listings", "My listings", "▤"), ("orders", "Orders", "◷"), ("inquiries", "Inquiries", "↗"), ("admin", "Admin summary", "▦")), 2):
            button = ttk.Button(side, text=f"{icon}   {label}", style="Nav.TButton", command=lambda k=key: self.show_view(k))
            button.grid(row=row, column=0, columnspan=2, sticky="ew", pady=2)
            self.nav_buttons[key] = button
        ttk.Separator(side).grid(row=8, column=0, columnspan=2, sticky="ew", pady=(28, 15))
        ttk.Label(side, text="Built around RTU talent.\nDiscover what students make, sell, and do.", style="Muted.TLabel", wraplength=175, justify="left").grid(row=9, column=0, columnspan=2, sticky="sw", padx=8)

        main = ttk.Frame(shell, padding=(28, 0, 28, 22))
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)
        bar = ttk.Frame(main)
        bar.grid(row=0, column=0, sticky="ew")
        bar.columnconfigure(0, weight=1)
        self.crumb = ttk.Label(bar, text="Marketplace / Explore", style="Muted.TLabel")
        self.crumb.grid(row=0, column=0, sticky="w", pady=19)
        self.auth_frame = ttk.Frame(bar)
        self.auth_frame.grid(row=0, column=1, sticky="e", pady=13)
        self._set_auth_buttons()
        self.content = ttk.Frame(main)
        self.content.grid(row=1, column=0, sticky="nsew", pady=(18, 0))
        self.content.columnconfigure(0, weight=1)
        self.content.rowconfigure(0, weight=1)
        self.status_var = tk.StringVar(value="Local marketplace prototype")
        ttk.Label(main, textvariable=self.status_var, style="Muted.TLabel", font=("Segoe UI", 8)).grid(row=2, column=0, sticky="w", pady=(9, 0))

    def _set_auth_buttons(self):
        for child in self.auth_frame.winfo_children():
            child.destroy()
        if self.active_user:
            with connect() as db:
                user = db.execute("SELECT name FROM users WHERE id=?", (self.active_user,)).fetchone()
            if user:
                ttk.Label(self.auth_frame, text=user["name"], style="Section.TLabel").pack(side="left", padx=10)
                ttk.Button(self.auth_frame, text="Sign out", command=self.sign_out).pack(side="left")
                return
            self.active_user = None
        ttk.Button(self.auth_frame, text="Sign in", command=self.sign_in).pack(side="left", padx=5)
        ttk.Button(self.auth_frame, text="Sign up", style="Accent.TButton", command=self.register_profile).pack(side="left", padx=5)

    def _password_hash(self, password, salt=None):
        salt = salt or secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310_000)
        return f"{salt.hex()}:{digest.hex()}"

    def _verify_password(self, password, stored):
        try:
            salt_hex, digest_hex = stored.split(":", 1)
            check = self._password_hash(password, bytes.fromhex(salt_hex)).split(":", 1)[1]
            return hmac.compare_digest(check, digest_hex)
        except (AttributeError, ValueError):
            return False

    def _show_auth_page(self, mode):
        self._auth_mode = mode
        self.unbind("<Return>")
        for child in self.winfo_children():
            child.destroy()
        self.configure(bg=PAPER)
        page = tk.Frame(self, bg=PAPER)
        page.pack(fill="both", expand=True)
        page.grid_columnconfigure(0, weight=6, uniform="auth")
        page.grid_columnconfigure(1, weight=5, uniform="auth")
        page.grid_rowconfigure(0, weight=1)

        story_panel = tk.Frame(page, bg=INK, padx=42, pady=32)
        story_panel.grid(row=0, column=0, sticky="nsew")
        story_panel.grid_columnconfigure(0, weight=1)
        brand = tk.Frame(story_panel, bg=INK)
        brand.grid(row=0, column=0, sticky="w")
        mark = tk.Canvas(brand, width=42, height=42, bg=INK, highlightthickness=0)
        mark.create_polygon(3, 13, 13, 18, 19, 16, 17, 22, 10, 22, 19, 28, 23, 23, 21, 17, 16, 12, fill=WHITE, outline=WHITE)
        mark.create_polygon(39, 13, 29, 18, 23, 16, 25, 22, 32, 22, 23, 28, 19, 23, 21, 17, 26, 12, fill=WHITE, outline=WHITE)
        mark.create_polygon(22, 4, 16, 22, 22, 21, 18, 37, 29, 17, 23, 18, 26, 4, fill=GOLD, outline=GOLD)
        mark.pack(side="left", padx=(0, 12))
        tk.Label(brand, text="RTU HUSS, HUSS, HUSTLE", bg=INK, fg=WHITE, font=("Segoe UI Semibold", 15)).pack(side="left")
        tk.Label(story_panel, text="Good ideas deserve\na bigger crowd.", bg=INK, fg=WHITE,
                 font=("Segoe UI Semibold", 30), justify="left").grid(row=1, column=0, sticky="w", pady=(48, 8))
        tk.Label(story_panel, text="A student marketplace for the things RTU students make, sell, and do.",
                 bg=INK, fg="#d6e6ef", font=("Segoe UI", 11), wraplength=540, justify="left").grid(row=2, column=0, sticky="w", pady=(0, 24))
        tk.Label(story_panel, text="MARKETPLACE USE CASES  ·  EXAMPLE SCENARIOS", bg=INK, fg=GOLD,
                 font=("Segoe UI Semibold", 9)).grid(row=3, column=0, sticky="w", pady=(0, 11))
        cases = (
            ("01", "FOOD MAKER", "Turn merienda into orders", "List your products, set a price, and keep buyer requests together."),
            ("02", "CREATIVE FREELANCER", "Show your work. Find a client.", "Add a portfolio link and receive inquiries for design, tutoring, and tech."),
            ("03", "CAMPUS BUYER", "Find something made nearby", "Browse RTU offers, contact the seller, and follow your request status."),
        )
        for row, (num, role, title, detail) in enumerate(cases, 4):
            card = tk.Frame(story_panel, bg="#104b6b", padx=15, pady=10)
            card.grid(row=row, column=0, sticky="ew", pady=5)
            tk.Label(card, text=num, bg=GOLD, fg=INK, font=("Segoe UI Semibold", 10), width=3, height=1).grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 13))
            tk.Label(card, text=role, bg="#104b6b", fg="#9dcfe5", font=("Segoe UI Semibold", 8)).grid(row=0, column=1, sticky="w")
            tk.Label(card, text=title, bg="#104b6b", fg=WHITE, font=("Segoe UI Semibold", 12)).grid(row=1, column=1, sticky="w", pady=(1, 2))
            tk.Label(card, text=detail, bg="#104b6b", fg="#d6e6ef", font=("Segoe UI", 9), wraplength=480,
                     justify="left").grid(row=2, column=1, sticky="w")
            card.grid_columnconfigure(1, weight=1)
        tk.Label(story_panel, text="Example journeys for the prototype — not customer testimonials.", bg=INK,
                 fg="#b7cbd6", font=("Segoe UI", 8)).grid(row=7, column=0, sticky="w", pady=(10, 0))

        form_panel = tk.Frame(page, bg=WHITE, padx=42, pady=30)
        form_panel.grid(row=0, column=1, sticky="nsew")
        form_panel.grid_columnconfigure(0, weight=1)
        top = tk.Frame(form_panel, bg=WHITE)
        top.grid(row=0, column=0, sticky="ew")
        top.grid_columnconfigure(0, weight=1)
        tk.Label(top, text="RTU STUDENT MARKETPLACE", bg=WHITE, fg=MUTED, font=("Segoe UI Semibold", 8)).grid(row=0, column=0, sticky="w")
        if mode != "welcome":
            tk.Button(top, text="← Back", command=lambda: self._show_auth_page("welcome"), bg=WHITE, fg=INK,
                      relief="flat", font=("Segoe UI Semibold", 9), cursor="hand2").grid(row=0, column=1, sticky="e")

        if mode == "welcome":
            tk.Label(form_panel, text="Your next hustle starts here.", bg=WHITE, fg=INK,
                     font=("Segoe UI Semibold", 25), wraplength=440, justify="left").grid(row=1, column=0, sticky="w", pady=(82, 10))
            tk.Label(form_panel, text="Sign in to manage your marketplace activity, or create an account to publish your first offer.",
                     bg=WHITE, fg=MUTED, font=("Segoe UI", 11), wraplength=430, justify="left").grid(row=2, column=0, sticky="w", pady=(0, 27))
            ttk.Button(form_panel, text="Create an account", style="Accent.TButton", command=lambda: self._show_auth_page("signup")).grid(row=3, column=0, sticky="ew", ipady=7, pady=5)
            ttk.Button(form_panel, text="Sign in", style="Primary.TButton", command=lambda: self._show_auth_page("signin")).grid(row=4, column=0, sticky="ew", ipady=7, pady=5)
            tk.Label(form_panel, text="Just looking around?", bg=WHITE, fg=MUTED, font=("Segoe UI", 9)).grid(row=5, column=0, pady=(24, 5))
            ttk.Button(form_panel, text="Browse as guest", command=self._open_marketplace).grid(row=6, column=0)
            tk.Label(form_panel, text="You can browse without signing in. An account is needed to list, inquire, order, or view your activity.",
                     bg=WHITE, fg=MUTED, font=("Segoe UI", 8), wraplength=410, justify="center").grid(row=7, column=0, pady=(9, 0))
            return

        signup = mode == "signup"
        tk.Label(form_panel, text="Create your account" if signup else "Welcome back", bg=WHITE, fg=INK,
                 font=("Segoe UI Semibold", 25)).grid(row=1, column=0, sticky="w", pady=(42, 3))
        tk.Label(form_panel, text="Set up your RTU marketplace profile." if signup else "Sign in to continue to your marketplace.",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 10)).grid(row=2, column=0, sticky="w", pady=(0, 17))
        fields = [("Full name", "name"), ("Email address", "email")]
        if signup:
            fields.append(("I am a", "role"))
        fields.append(("Password", "password"))
        if signup:
            fields.append(("Confirm password", "confirm"))
        self.auth_vars = {}
        fields_frame = tk.Frame(form_panel, bg=WHITE)
        fields_frame.grid(row=3, column=0, sticky="ew")
        fields_frame.grid_columnconfigure(0, weight=1)
        for i, (label, key) in enumerate(fields):
            tk.Label(fields_frame, text=label, bg=WHITE, fg=INK, font=("Segoe UI Semibold", 9)).grid(row=i*2, column=0, sticky="w", pady=(4, 3))
            var = tk.StringVar()
            if key == "role":
                widget = ttk.Combobox(fields_frame, textvariable=var,
                    values=["Buyer", "Seller", "Freelancer", "Buyer, Seller", "Buyer, Freelancer", "Faculty", "Staff"], state="readonly")
                widget.current(0)
            else:
                widget = ttk.Entry(fields_frame, textvariable=var, show="•" if key in ("password", "confirm") else "")
            widget.grid(row=i*2+1, column=0, sticky="ew", ipady=4, pady=(0, 4))
            self.auth_vars[key] = var
        self.auth_error = tk.StringVar()
        tk.Label(form_panel, textvariable=self.auth_error, bg=WHITE, fg="#b42318", font=("Segoe UI", 9),
                 wraplength=410, justify="left").grid(row=4, column=0, sticky="w", pady=(4, 0))
        ttk.Button(form_panel, text="Create account" if signup else "Sign in", style="Accent.TButton" if signup else "Primary.TButton",
                   command=self._submit_auth).grid(row=5, column=0, sticky="ew", ipady=6, pady=(10, 8))
        link_text = "Already have an account? Sign in" if signup else "New to the marketplace? Create an account"
        ttk.Button(form_panel, text=link_text, command=lambda: self._show_auth_page("signin" if signup else "signup")).grid(row=6, column=0, pady=4)
        ttk.Button(form_panel, text="Browse as guest", command=self._open_marketplace).grid(row=7, column=0, pady=(4, 0))
        self.bind("<Return>", lambda _event: self._submit_auth())

    def _submit_auth(self):
        values = self.auth_vars
        email = values["email"].get().strip().lower()
        password = values["password"].get()
        if self._auth_mode == "signup":
            name = values["name"].get().strip()
            if not name or "@" not in email or "." not in email.rsplit("@", 1)[-1]:
                self.auth_error.set("Enter your name and a valid email address.")
                return
            if len(password) < 8:
                self.auth_error.set("Use a password with at least 8 characters.")
                return
            if password != values["confirm"].get():
                self.auth_error.set("The passwords do not match.")
                return
            try:
                with connect() as db:
                    cur = db.execute("INSERT INTO users(name,role,email,password_hash) VALUES(?,?,?,?)",
                        (name, values["role"].get(), email, self._password_hash(password)))
                self.active_user = cur.lastrowid
            except sqlite3.IntegrityError:
                self.auth_error.set("That email already has an account. Sign in instead.")
                return
        else:
            with connect() as db:
                user = db.execute("SELECT id,password_hash FROM users WHERE lower(email)=?", (email,)).fetchone()
            if not user or not self._verify_password(password, user["password_hash"]):
                self.auth_error.set("Email or password is incorrect.")
                return
            self.active_user = user["id"]
        self._open_marketplace()

    def _open_marketplace(self):
        self.unbind("<Return>")
        for child in self.winfo_children():
            child.destroy()
        self._build_shell()
        self.show_view("explore")

    def sign_in(self):
        self._show_auth_page("signin")

    def sign_out(self):
        self.active_user = None
        self._show_auth_page("welcome")

    def _form(self, title, fields, initial=None):
        initial = initial or {}
        win = tk.Toplevel(self)
        win.title(title)
        win.configure(bg=PAPER)
        win.resizable(False, False)
        win.transient(self)
        win.grab_set()
        frame = ttk.Frame(win, padding=22)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=title, style="Section.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))
        vars_, widgets = {}, {}
        for r, item in enumerate(fields, 1):
            label, key = item[0], item[1]
            ttk.Label(frame, text=label, style="Muted.TLabel").grid(row=r, column=0, sticky="w", padx=(0, 14), pady=6)
            var = tk.StringVar(value=str(initial.get(key, "")))
            if len(item) > 2:
                widget = ttk.Combobox(frame, textvariable=var, values=item[2], state="readonly", width=34)
                if not var.get() and item[2]:
                    var.set(item[2][0])
            else:
                widget = ttk.Entry(frame, textvariable=var, width=37)
            widget.grid(row=r, column=1, sticky="ew", pady=6)
            vars_[key], widgets[key] = var, widget
        result = {"value": None}
        def save():
            result["value"] = {key: var.get().strip() for key, var in vars_.items()}
            win.destroy()
        buttons = ttk.Frame(frame)
        buttons.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="e", pady=(15, 0))
        ttk.Button(buttons, text="Cancel", command=win.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(buttons, text="Save", style="Primary.TButton", command=save).pack(side="right")
        win.bind("<Escape>", lambda _e: win.destroy())
        self.wait_window(win)
        return result["value"]

    def _clear(self):
        for child in self.content.winfo_children():
            child.destroy()

    def show_view(self, view):
        self.view = view
        labels = {"explore": "Explore", "listings": "My listings", "orders": "Orders", "inquiries": "Inquiries", "admin": "Admin summary"}
        self.crumb.configure(text=f"Marketplace / {labels[view]}")
        for key, button in self.nav_buttons.items():
            button.configure(style="Nav.TButton")
        self.nav_buttons[view].configure(style="Accent.TButton")
        self._clear()
        if view in ("explore", "listings"):
            self._build_market(view == "listings")
        elif view == "orders":
            self._build_orders()
        elif view == "inquiries":
            self._build_inquiries()
        else:
            self._build_admin()

    def _build_market(self, own):
        frame = self.content
        frame.columnconfigure(0, weight=1)
        title = "Your storefront" if own else "Made at RTU. Found here."
        subtitle = "Manage your products and services." if own else "Shop student-made goods and find skills from across the university."
        head = ttk.Frame(frame)
        head.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        head.columnconfigure(0, weight=1)
        ttk.Label(head, text=title, style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(head, text=subtitle, style="Muted.TLabel").grid(row=1, column=0, sticky="w", pady=(3, 0))
        ttk.Button(head, text="+  Add a listing", style="Accent.TButton", command=self.add_listing).grid(row=0, column=1, rowspan=2, padx=(14, 0))
        if not own:
            banner = tk.Canvas(frame, height=92, bg=INK, highlightthickness=0)
            banner.grid(row=1, column=0, sticky="ew", pady=(0, 15))
            banner.create_text(25, 28, anchor="w", text="Good ideas deserve a bigger crowd.", fill=WHITE, font=("Segoe UI Semibold", 16))
            banner.create_text(25, 58, anchor="w", text="From merienda and handmade pieces to design, tutoring, and tech.", fill="#d4dde5", font=("Segoe UI", 9))
            banner.create_oval(690, -55, 810, 65, fill=CYAN, outline=CYAN)
            banner.create_oval(753, 18, 811, 76, fill=INK, outline=GOLD, width=13)
            filters_row = 2
        else:
            filters_row = 1
        filters = ttk.Frame(frame)
        filters.grid(row=filters_row, column=0, sticky="ew", pady=(0, 12))
        filters.columnconfigure(0, weight=1)
        self.search_placeholder = "Search products or skills"
        self.price_placeholder = "Max price ₱"
        self.search_var = tk.StringVar(value=self.search_placeholder)
        self.category_var = tk.StringVar(value="All categories")
        self.price_var = tk.StringVar(value=self.price_placeholder)
        search_entry = ttk.Entry(filters, textvariable=self.search_var)
        search_entry.grid(row=0, column=0, sticky="ew", padx=(0, 7), pady=4, ipady=3)
        search_entry.bind("<FocusIn>", lambda _e: self.search_var.set("") if self.search_var.get() == self.search_placeholder else None)
        search_entry.bind("<FocusOut>", lambda _e: self.search_var.set(self.search_placeholder) if not self.search_var.get().strip() else None)
        category_box = ttk.Combobox(filters, textvariable=self.category_var, state="readonly", width=18,
                     values=("All categories", "Food", "Fashion", "Accessories", "Creative", "Technology", "Tutoring", "Other"))
        category_box.grid(row=0, column=1, padx=7, pady=4, ipady=3)
        price_entry = ttk.Entry(filters, textvariable=self.price_var, width=13)
        price_entry.grid(row=0, column=2, padx=7, pady=4, ipady=3)
        price_entry.bind("<FocusIn>", lambda _e: self.price_var.set("") if self.price_var.get() == self.price_placeholder else None)
        price_entry.bind("<FocusOut>", lambda _e: self.price_var.set(self.price_placeholder) if not self.price_var.get().strip() else None)
        ttk.Button(filters, text="Search", style="Primary.TButton", command=lambda: self._fill_listing_table(own)).grid(row=0, column=3, padx=(7, 0), pady=4)
        table_frame = ttk.Frame(frame, style="White.TFrame")
        table_frame.grid(row=filters_row + 1, column=0, sticky="nsew")
        frame.rowconfigure(filters_row + 1, weight=1)
        cols = ("id", "kind", "name", "category", "price", "seller", "availability", "rating")
        self.list_tree = ttk.Treeview(table_frame, columns=cols, show="headings", selectmode="browse")
        for col, label, width in (("id", "ID", 65), ("kind", "TYPE", 82), ("name", "OFFERING", 230), ("category", "CATEGORY", 120), ("price", "PRICE", 100), ("seller", "SELLER", 175), ("availability", "STATUS", 110), ("rating", "RATING", 80)):
            self.list_tree.heading(col, text=label)
            self.list_tree.column(col, width=width, anchor="w" if col in ("name", "seller", "category") else "center")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.list_tree.yview)
        self.list_tree.configure(yscrollcommand=scrollbar.set)
        self.list_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.table_empty = ttk.Label(table_frame, text="", background=WHITE, foreground=MUTED, justify="center", font=("Segoe UI", 10))
        self.list_tree.bind("<<TreeviewSelect>>", self._show_listing_detail)
        self.detail_var = tk.StringVar(value="Select a listing to see its details.")
        detail = ttk.Frame(frame, style="White.TFrame", padding=(14, 10))
        detail.grid(row=filters_row + 2, column=0, sticky="ew", pady=(10, 0))
        detail.columnconfigure(0, weight=1)
        ttk.Label(detail, textvariable=self.detail_var, style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        self.action_frame = ttk.Frame(detail, style="White.TFrame")
        self.action_frame.grid(row=0, column=1, sticky="e")
        self._fill_listing_table(own)
        self._is_own_listings = own

    def _fill_listing_table(self, own):
        if not hasattr(self, "list_tree") or not self.list_tree.winfo_exists():
            return
        with connect() as db:
            query = """SELECT l.*,u.name seller,u.business,
              (SELECT AVG(r.rating) FROM reviews r JOIN orders o ON o.id=r.order_id WHERE o.listing_id=l.id) rating
              FROM listings l JOIN users u ON u.id=l.seller_id"""
            rows = db.execute(query + (" WHERE l.seller_id=?" if own else " WHERE l.availability='Available'") + " ORDER BY l.featured DESC,l.id DESC",
                              (self.active_user,) if own and self.active_user else (-1,) if own else ()).fetchall()
        self.listings = {row["id"]: row for row in rows}
        self.list_tree.delete(*self.list_tree.get_children())
        needle = self.search_var.get().strip().casefold()
        if needle == self.search_placeholder.casefold():
            needle = ""
        category = self.category_var.get().casefold()
        price_text = self.price_var.get().strip()
        if price_text == self.price_placeholder:
            price_text = ""
        try:
            maximum = float(price_text) if price_text else None
            if maximum is not None and maximum < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid price", "Enter a non-negative maximum price.", parent=self)
            return
        count = 0
        for row in rows:
            haystack = " ".join(str(row[k] or "") for k in ("name", "kind", "category", "description", "seller", "business")).casefold()
            if needle and needle not in haystack:
                continue
            if category != "all categories" and category not in row["category"].casefold():
                continue
            if maximum is not None and row["price"] > maximum:
                continue
            seller = row["business"] or row["seller"]
            rating = f'{row["rating"]:.1f} / 5' if row["rating"] is not None else "New"
            self.list_tree.insert("", "end", iid=str(row["id"]), values=(f'L{row["id"]:05d}', row["kind"], row["name"], row["category"], f'₱{row["price"]:,.2f}', seller, row["availability"], rating))
            count += 1
        if count:
            self.table_empty.place_forget()
        else:
            message = "Choose or create a profile to view your listings." if own and not self.active_user else "No listings yet. Add the first offering to the RTU marketplace."
            self.table_empty.configure(text=message)
            self.table_empty.place(relx=.5, rely=.52, anchor="center")
        self.status_var.set(f"{count} {('your ' if own else 'available ')}listing(s)  ·  Stored locally in {DB_PATH.name}")

    def _show_listing_detail(self, _event=None):
        for child in self.action_frame.winfo_children():
            child.destroy()
        selected = self.list_tree.selection()
        if not selected:
            return
        row = self.listings.get(int(selected[0]))
        if not row:
            return
        seller = row["business"] or row["seller"]
        self.detail_var.set(f'{row["name"]}  ·  {row["description"] or row["category"]}  ·  {seller}  ·  {row["contact"] or "Contact through RTU"}')
        if self._is_own_listings:
            ttk.Button(self.action_frame, text="Edit", command=self.edit_listing).pack(side="left", padx=3)
            ttk.Button(self.action_frame, text="Hide / show", command=self.toggle_listing).pack(side="left", padx=3)
            ttk.Button(self.action_frame, text="Delete", command=self.delete_listing).pack(side="left", padx=3)
        else:
            ttk.Button(self.action_frame, text="Send inquiry", command=lambda: self.send_request(False)).pack(side="left", padx=3)
            ttk.Button(self.action_frame, text="Order / request", style="Accent.TButton", command=lambda: self.send_request(True)).pack(side="left", padx=3)

    def _selected_listing(self):
        selected = self.list_tree.selection()
        if not selected:
            messagebox.showinfo("Select a listing", "Choose a listing first.", parent=self)
            return None
        return self.listings.get(int(selected[0]))

    def register_profile(self):
        self._auth_dialog(True)

    def add_listing(self):
        if not self.active_user:
            messagebox.showinfo("Sign in required", "Sign in or create an account before publishing a listing.", parent=self)
            self.sign_in()
            if not self.active_user:
                return
        data = self._form("Add a product or service", [("Name", "name"), ("Type", "kind", ["Product", "Service"]),
            ("Category", "category"), ("Description", "description"), ("Price / fee", "price"), ("Portfolio URL", "portfolio")])
        if not data:
            return
        try:
            price = float(data["price"])
            if not data["name"] or not data["category"] or price < 0:
                raise ValueError
            if data["portfolio"] and not data["portfolio"].startswith(("https://", "http://")):
                raise ValueError
            with connect() as db:
                db.execute("INSERT INTO listings(seller_id,name,kind,category,description,price,portfolio) VALUES(?,?,?,?,?,?,?)",
                           (self.active_user, data["name"], data["kind"], data["category"], data["description"], price, data["portfolio"]))
            self.show_view("listings")
        except ValueError:
            messagebox.showerror("Check listing", "Enter a name, category, non-negative price, and an http(s) portfolio link.", parent=self)

    def edit_listing(self):
        row = self._selected_listing()
        if not row:
            return
        if row["seller_id"] != self.active_user:
            messagebox.showerror("Not your listing", "Choose your own seller profile to edit this listing.", parent=self)
            return
        data = self._form("Edit listing", [("Name", "name"), ("Category", "category"), ("Description", "description"),
            ("Price / fee", "price"), ("Availability", "availability", ["Available", "Unavailable", "Fully Booked", "Hidden"]), ("Portfolio URL", "portfolio")],
            {k: row[k] for k in ("name", "category", "description", "price", "availability", "portfolio")})
        if not data:
            return
        try:
            price = float(data["price"])
            if price < 0 or not data["name"] or not data["category"]:
                raise ValueError
            with connect() as db:
                db.execute("UPDATE listings SET name=?,category=?,description=?,price=?,availability=?,portfolio=? WHERE id=? AND seller_id=?",
                    (data["name"], data["category"], data["description"], price, data["availability"], data["portfolio"], row["id"], self.active_user))
            self.show_view("listings")
        except ValueError:
            messagebox.showerror("Check listing", "Enter a valid non-negative price.", parent=self)

    def toggle_listing(self):
        row = self._selected_listing()
        if not row:
            return
        if row["seller_id"] != self.active_user:
            return messagebox.showerror("Not your listing", "Choose your own seller profile to change availability.", parent=self)
        new_status = "Available" if row["availability"] == "Hidden" else "Hidden"
        with connect() as db:
            db.execute("UPDATE listings SET availability=? WHERE id=? AND seller_id=?", (new_status, row["id"], self.active_user))
        self.show_view("listings")

    def delete_listing(self):
        row = self._selected_listing()
        if not row:
            return
        if row["seller_id"] != self.active_user:
            return messagebox.showerror("Not your listing", "Choose your own seller profile to delete this listing.", parent=self)
        if not messagebox.askyesno("Delete listing", "Permanently delete this listing?", parent=self):
            return
        try:
            with connect() as db:
                db.execute("DELETE FROM listings WHERE id=? AND seller_id=?", (row["id"], self.active_user))
            self.show_view("listings")
        except sqlite3.IntegrityError:
            messagebox.showerror("Listing has activity", "This listing has order or inquiry history. Hide it instead.", parent=self)

    def send_request(self, order):
        row = self._selected_listing()
        if not row:
            return
        if not self.active_user:
            return messagebox.showinfo("Sign in required", "Sign in or create an account before contacting a seller.", parent=self)
        if row["seller_id"] == self.active_user:
            return messagebox.showinfo("Your listing", "Choose a different buyer profile to contact this seller.", parent=self)
        label = "Quantity or service request" if order else "Your question"
        data = self._form("Place a request" if order else "Send an inquiry", [(label, "message")])
        if not data or not data["message"]:
            return
        with connect() as db:
            if order:
                db.execute("INSERT INTO orders(listing_id,buyer_id,details) VALUES(?,?,?)", (row["id"], self.active_user, data["message"]))
            else:
                db.execute("INSERT INTO inquiries(listing_id,buyer_id,message) VALUES(?,?,?)", (row["id"], self.active_user, data["message"]))
        messagebox.showinfo("Saved", "Your order request was recorded. Arrange payment and fulfillment directly with the seller." if order else "Your inquiry was sent to the seller.", parent=self)

    def _build_orders(self):
        self._title("Orders and service requests", "Track buyer requests and seller progress.")
        if not self.active_user:
            self._empty("Sign in to view your orders and service requests.")
            return
        wrap = ttk.Frame(self.content, style="White.TFrame")
        wrap.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        self.content.rowconfigure(1, weight=1)
        cols = ("id", "listing", "buyer", "seller", "details", "status")
        tree = ttk.Treeview(wrap, columns=cols, show="headings", selectmode="browse")
        self.order_tree = tree
        for col, label, width in (("id", "REQUEST", 90), ("listing", "LISTING", 175), ("buyer", "BUYER", 125), ("seller", "SELLER", 125), ("details", "DETAILS", 275), ("status", "STATUS", 115)):
            tree.heading(col, text=label); tree.column(col, width=width)
        tree.pack(fill="both", expand=True)
        with connect() as db:
            rows = db.execute("""SELECT o.*,l.name listing,l.seller_id,u.name buyer,s.name seller
              FROM orders o JOIN listings l ON l.id=o.listing_id JOIN users u ON u.id=o.buyer_id
              JOIN users s ON s.id=l.seller_id WHERE o.buyer_id=? OR l.seller_id=? ORDER BY o.id DESC""", (self.active_user, self.active_user)).fetchall()
        self.orders = {r["id"]: r for r in rows}
        for r in rows:
            tree.insert("", "end", iid=str(r["id"]), values=(f'O{r["id"]:05d}', r["listing"], r["buyer"], r["seller"], r["details"], r["status"]))
        actions = ttk.Frame(self.content)
        actions.grid(row=2, column=0, sticky="e", pady=10)
        ttk.Button(actions, text="Update selected (seller)", command=self.update_order).pack(side="left", padx=4)
        ttk.Button(actions, text="Review completed (buyer)", style="Accent.TButton", command=self.review_order).pack(side="left", padx=4)
        if not rows:
            self.status_var.set("No orders or service requests yet.")

    def _selected_order(self):
        selected = self.order_tree.selection() if hasattr(self, "order_tree") and self.order_tree.winfo_exists() else ()
        if not selected:
            messagebox.showinfo("Select an order", "Choose an order first.", parent=self)
            return None
        return self.orders.get(int(selected[0]))

    def update_order(self):
        row = self._selected_order()
        if not row:
            return
        if row["seller_id"] != self.active_user:
            return messagebox.showerror("Seller only", "Only the seller profile can update this request.", parent=self)
        data = self._form("Update request status", [("New status", "status", ["Accepted", "In Progress", "Completed", "Cancelled"])], {"status": row["status"]})
        if data:
            with connect() as db:
                db.execute("UPDATE orders SET status=?,updated_at=CURRENT_TIMESTAMP WHERE id=?", (data["status"], row["id"]))
            self.show_view("orders")

    def review_order(self):
        row = self._selected_order()
        if not row:
            return
        if row["buyer_id"] != self.active_user or row["status"] != "Completed":
            return messagebox.showinfo("Review unavailable", "Only the buyer can review a completed order.", parent=self)
        with connect() as db:
            if db.execute("SELECT 1 FROM reviews WHERE order_id=?", (row["id"],)).fetchone():
                return messagebox.showinfo("Already reviewed", "This request already has a review.", parent=self)
        data = self._form("Review completed request", [("Rating", "rating", ["5", "4", "3", "2", "1"]), ("Comment", "comment")])
        if not data:
            return
        with connect() as db:
            db.execute("INSERT INTO reviews(order_id,reviewer_id,rating,comment) VALUES(?,?,?,?)", (row["id"], self.active_user, int(data["rating"]), data["comment"]))
        self.show_view("orders")

    def _build_inquiries(self):
        self._title("Inquiries", "Questions buyers have sent about listings.")
        if not self.active_user:
            self._empty("Sign in to view your inquiries.")
            return
        wrap = ttk.Frame(self.content, style="White.TFrame")
        wrap.grid(row=1, column=0, sticky="nsew", pady=(16, 0))
        self.content.rowconfigure(1, weight=1)
        cols = ("id", "listing", "buyer", "message", "status", "date")
        tree = ttk.Treeview(wrap, columns=cols, show="headings")
        for col, label, width in (("id", "INQUIRY", 90), ("listing", "LISTING", 175), ("buyer", "BUYER", 140), ("message", "QUESTION", 330), ("status", "STATUS", 95), ("date", "RECEIVED", 140)):
            tree.heading(col, text=label); tree.column(col, width=width)
        tree.pack(fill="both", expand=True)
        with connect() as db:
            rows = db.execute("""SELECT q.*,l.name listing,u.name buyer FROM inquiries q
              JOIN listings l ON l.id=q.listing_id JOIN users u ON u.id=q.buyer_id
              WHERE q.buyer_id=? OR l.seller_id=? ORDER BY q.id DESC""", (self.active_user, self.active_user)).fetchall()
        for r in rows:
            tree.insert("", "end", values=(f'Q{r["id"]:05d}', r["listing"], r["buyer"], r["message"], r["status"], r["created_at"]))
        if not rows:
            self.status_var.set("Your inbox is clear.")

    def _build_admin(self):
        self._title("Marketplace overview", "A quick view of activity across the RTU community.")
        with connect() as db:
            values = [db.execute(q).fetchone()[0] for q in (
                "SELECT COUNT(*) FROM users", "SELECT COUNT(*) FROM listings", "SELECT COUNT(*) FROM inquiries WHERE status='Open'",
                "SELECT COUNT(*) FROM orders WHERE status='Pending'", "SELECT COUNT(*) FROM orders WHERE status='Completed'", "SELECT COUNT(*) FROM reviews")]
        names = ("Profiles", "Listings", "Open inquiries", "Pending orders", "Completed orders", "Reviews")
        grid = ttk.Frame(self.content)
        grid.grid(row=1, column=0, sticky="new", pady=20)
        for i, (name, value) in enumerate(zip(names, values)):
            card = tk.Frame(grid, bg=WHITE, highlightthickness=1, highlightbackground=LINE, padx=20, pady=15)
            card.grid(row=i // 3, column=i % 3, sticky="nsew", padx=6, pady=6)
            tk.Label(card, text=name, bg=WHITE, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
            tk.Label(card, text=str(value), bg=WHITE, fg=INK, font=("Segoe UI Semibold", 25)).pack(anchor="w", pady=(5, 0))
            grid.columnconfigure(i % 3, weight=1)

    def _title(self, title, subtitle):
        head = ttk.Frame(self.content)
        head.grid(row=0, column=0, sticky="w")
        ttk.Label(head, text=title, style="Title.TLabel").pack(anchor="w")
        ttk.Label(head, text=subtitle, style="Muted.TLabel").pack(anchor="w", pady=(3, 0))

    def _empty(self, text):
        box = tk.Frame(self.content, bg=WHITE, highlightthickness=1, highlightbackground=LINE, padx=24, pady=26)
        box.grid(row=1, column=0, sticky="new", pady=20)
        tk.Label(box, text="✳", bg=PALE_GREEN, fg=INK, font=("Segoe UI", 19), width=3, height=1).pack(pady=(0, 10))
        tk.Label(box, text=text, bg=WHITE, fg=MUTED, font=("Segoe UI", 10)).pack()


if __name__ == "__main__":
    initialize()
    MarketApp().mainloop()
