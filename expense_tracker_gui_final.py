import csv
import json
import os
import tkinter as tk
import uuid
from datetime import datetime
from tkinter import filedialog, messagebox

import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter

# ---------------- APP CONFIGURATION ----------------

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TRANSACTIONS_FILE = os.path.join(BASE_DIR, "transactions.json")
BUDGETS_FILE = os.path.join(BASE_DIR, "budgets.json")

EXPENSE_CATEGORIES = [
    "Food",
    "Transport",
    "Shopping",
    "Bills",
    "Education",
    "Health",
    "Entertainment",
    "Housing",
    "General",
    "Other",
]

INCOME_CATEGORIES = [
    "Salary",
    "Freelance",
    "Business",
    "Investment",
    "Bonus",
    "Gift",
    "General",
    "Other",
]

ALL_CATEGORIES = list(dict.fromkeys(INCOME_CATEGORIES + EXPENSE_CATEGORIES))

# Obsidian Teal FinTech Palette
THEME = {
    "bg_app": "#10141C",
    "bg_sidebar": "#191F2B",
    "bg_surface": "#151A24",
    "bg_card": "#191F2B",
    "bg_elevated": "#222938",
    "bg_hover": "#2A3244",
    "border": "#283042",
    "border_strong": "#354056",
    "accent": "#19C6B4",
    "accent_hover": "#14A899",
    "accent_soft": "#133336",
    "teal": "#19C6B4",
    "income": "#22C98A",
    "income_hover": "#1AB077",
    "income_soft": "#13332A",
    "expense": "#F06475",
    "expense_hover": "#D94B5D",
    "expense_soft": "#381B24",
    "info": "#38BDF8",
    "info_soft": "#142E42",
    "warning": "#F59E0B",
    "warning_soft": "#382B14",
    "purple": "#818CF8",
    "text_primary": "#F1F5F9",
    "text_secondary": "#94A3B8",
    "text_muted": "#64748B",
    "btn_muted": "#242C3D",
    "btn_muted_hover": "#2E384D",
}

CATEGORY_PALETTE = [
    "#19C6B4",
    "#22C98A",
    "#38BDF8",
    "#F59E0B",
    "#F06475",
    "#818CF8",
    "#A855F7",
    "#EC4899",
    "#22D3EE",
    "#FB923C",
]

FONT_FAMILY = "Segoe UI"


def font(size=12, weight="normal"):
    return (FONT_FAMILY, size, weight)


def format_pkr(amount, signed=False):
    val = float(amount)
    if signed:
        prefix = "+" if val >= 0 else "-"
        return f"{prefix} Rs. {abs(val):,.2f}"
    if val < 0:
        return f"- Rs. {abs(val):,.2f}"
    return f"Rs. {val:,.2f}"


def compact_currency(value, _pos=None):
    abs_val = abs(value)
    sign = "-" if value < 0 else ""
    if abs_val >= 1_000_000:
        return f"{sign}{abs_val / 1_000_000:.1f}M"
    if abs_val >= 1_000:
        return f"{sign}{abs_val / 1_000:.0f}k"
    return f"{sign}{abs_val:.0f}"


def parse_tx_datetime(item):
    raw = str(item.get("date", "")).strip()
    for fmt in ("%d-%m-%Y %I:%M %p", "%d-%m-%Y %H:%M", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None


def safe_amount(item):
    try:
        return float(item.get("amount", 0))
    except (ValueError, TypeError):
        return 0.0


def calculate_totals(items):
    income = sum(safe_amount(i) for i in items if i.get("type") == "Income")
    expenses = sum(safe_amount(i) for i in items if i.get("type") == "Expense")
    return income, expenses, income - expenses


class ExpenseTrackerApp(ctk.CTk):
    """Ultra-professional Personal Finance & Expense Tracker Desktop App."""

    NAV_ITEMS = [
        ("dashboard", "Dashboard", "Overview & Analytics"),
        ("income", "Income", "Earnings & Sources"),
        ("expenses", "Expenses", "Spending & Categories"),
        ("records", "Records", "Full Transaction Ledger"),
        ("reports", "Monthly Reports", "Statements & Exports"),
        ("budgets", "Budgets", "Limits & Spending Goals"),
    ]

    def __init__(self):
        super().__init__()

        self.title("FinTrack Pro  |  Personal Finance Suite")
        self.geometry("1320x880")
        self.minsize(1060, 740)
        self.configure(fg_color=THEME["bg_app"])

        self.transactions = []
        self.budgets = {"monthly_overall": 0.0, "categories": {}}
        self.active_page = "dashboard"
        self.nav_buttons = {}
        self.nav_indicators = {}
        self.toast_after_id = None
        self.toast_frame = None

        # Active view widget state references
        self.record_search_var = ctk.StringVar()
        self.record_type_var = ctk.StringVar(value="All Types")
        self.record_cat_var = ctk.StringVar(value="All Categories")
        self.record_month_var = ctk.StringVar(value="All Months")
        self.record_sort_var = ctk.StringVar(value="Newest First")
        self.report_month_var = ctk.StringVar(value="All Months")

        self.load_data()
        self.load_budgets()
        self._build_shell()
        self.switch_page("dashboard")

    # ---------------- DATA PERSISTENCE ----------------

    def load_data(self):
        if not os.path.exists(TRANSACTIONS_FILE):
            self.transactions = []
            return
        try:
            with open(TRANSACTIONS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                cleaned = []
                for item in data:
                    if not isinstance(item, dict):
                        continue
                    item.setdefault("id", uuid.uuid4().hex[:10])
                    item.setdefault("type", "Expense")
                    item.setdefault("description", "Untitled")
                    item.setdefault("category", "General")
                    item.setdefault("date", datetime.now().strftime("%d-%m-%Y %I:%M %p"))
                    cleaned.append(item)
                self.transactions = cleaned
            else:
                self.transactions = []
        except (json.JSONDecodeError, OSError):
            messagebox.showwarning(
                "Data Warning",
                "transactions.json could not be read. Starting with an empty ledger.",
            )
            self.transactions = []

    def save_data(self):
        try:
            with open(TRANSACTIONS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.transactions, f, indent=4, ensure_ascii=False)
        except OSError as err:
            messagebox.showerror("Save Error", f"Could not save transactions:\n{err}")

    def load_budgets(self):
        if not os.path.exists(BUDGETS_FILE):
            self.budgets = {"monthly_overall": 0.0, "categories": {}}
            return
        try:
            with open(BUDGETS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                self.budgets = {
                    "monthly_overall": float(data.get("monthly_overall", 0.0)),
                    "categories": {
                        k: float(v)
                        for k, v in data.get("categories", {}).items()
                        if isinstance(v, (int, float)) and v >= 0
                    },
                }
        except (json.JSONDecodeError, OSError, ValueError, TypeError):
            self.budgets = {"monthly_overall": 0.0, "categories": {}}

    def save_budgets(self):
        try:
            with open(BUDGETS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.budgets, f, indent=4, ensure_ascii=False)
        except OSError as err:
            messagebox.showerror("Save Error", f"Could not save budgets:\n{err}")

    def get_month_options(self):
        months = set()
        for item in self.transactions:
            dt = parse_tx_datetime(item)
            if dt:
                months.add(dt.strftime("%Y-%m"))
        return ["All Months"] + sorted(months, reverse=True)

    def get_sorted_transactions(self, items, sort_mode="Newest First"):
        def date_key(item):
            dt = parse_tx_datetime(item)
            return dt if dt else datetime.min

        if sort_mode == "Oldest First":
            return sorted(items, key=date_key)
        if sort_mode == "Amount: High to Low":
            return sorted(items, key=safe_amount, reverse=True)
        if sort_mode == "Amount: Low to High":
            return sorted(items, key=safe_amount)
        return sorted(items, key=date_key, reverse=True)

    # ---------------- SHELL & NAVIGATION ----------------

    def _create_brand_logo(self, parent):
        canvas = tk.Canvas(
            parent,
            width=42,
            height=42,
            bg=THEME["bg_sidebar"],
            highlightthickness=0,
            bd=0,
        )
        r = 10
        x1, y1, x2, y2 = 2, 2, 40, 40
        pts = [
            x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1,
            x2, y1, x2, y1 + r, x2, y1 + r, x2, y2 - r,
            x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
            x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
            x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1,
        ]
        canvas.create_polygon(
            pts,
            smooth=True,
            splinesteps=36,
            fill=THEME["accent_soft"],
            outline=THEME["accent"],
            width=1.6,
        )
        # Rising financial bars
        canvas.create_line(9, 32, 33, 32, fill=THEME["border_strong"], width=1.2)
        canvas.create_rectangle(10, 24, 15, 31, fill=THEME["income"], outline="")
        canvas.create_rectangle(18, 19, 23, 31, fill=THEME["accent"], outline="")
        canvas.create_rectangle(26, 14, 31, 31, fill=THEME["accent"], outline="")
        # Upward growth trend line & peak node
        canvas.create_line(
            11, 20, 19, 14, 24, 16, 31, 9,
            fill=THEME["text_primary"],
            width=2,
            capstyle="round",
            joinstyle="round",
        )
        canvas.create_oval(
            28, 6, 34, 12,
            fill=THEME["income"],
            outline=THEME["text_primary"],
            width=1.4,
        )
        return canvas

    def _build_shell(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = ctk.CTkFrame(
            self,
            width=250,
            fg_color=THEME["bg_sidebar"],
            corner_radius=0,
            border_width=0,
        )
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_propagate(False)

        # Right border hairline on sidebar
        ctk.CTkFrame(
            self.sidebar, width=1, fg_color=THEME["border"], corner_radius=0
        ).pack(side="right", fill="y")

        sidebar_inner = ctk.CTkFrame(self.sidebar, fg_color="transparent")
        sidebar_inner.pack(side="left", fill="both", expand=True)

        # Brand Header
        brand_box = ctk.CTkFrame(sidebar_inner, fg_color="transparent")
        brand_box.pack(fill="x", padx=22, pady=(26, 20))

        brand_row = ctk.CTkFrame(brand_box, fg_color="transparent")
        brand_row.pack(fill="x")

        self._create_brand_logo(brand_row).pack(side="left")

        title_col = ctk.CTkFrame(brand_row, fg_color="transparent")
        title_col.pack(side="left", padx=(12, 0))
        ctk.CTkLabel(
            title_col,
            text="FinTrack Pro",
            font=font(17, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col,
            text="Personal Wealth Suite",
            font=font(10),
            text_color=THEME["text_muted"],
        ).pack(anchor="w")

        ctk.CTkFrame(sidebar_inner, height=1, fg_color=THEME["border"]).pack(
            fill="x", padx=20, pady=(4, 18)
        )

        ctk.CTkLabel(
            sidebar_inner,
            text="WORKSPACE",
            font=font(10, "bold"),
            text_color=THEME["text_muted"],
        ).pack(anchor="w", padx=24, pady=(0, 8))

        # Navigation Buttons
        for key, label, _subtitle in self.NAV_ITEMS:
            row = ctk.CTkFrame(sidebar_inner, fg_color="transparent", height=42)
            row.pack(fill="x", padx=14, pady=3)
            row.pack_propagate(False)

            indicator = ctk.CTkFrame(
                row,
                width=4,
                height=22,
                corner_radius=2,
                fg_color="transparent",
            )
            indicator.pack(side="left", padx=(0, 6))

            btn = ctk.CTkButton(
                row,
                text=f"  {label}",
                anchor="w",
                height=38,
                corner_radius=10,
                font=font(13, "bold"),
                fg_color="transparent",
                hover_color=THEME["bg_elevated"],
                text_color=THEME["text_secondary"],
                command=lambda k=key: self.switch_page(k),
            )
            btn.pack(side="left", fill="both", expand=True)

            self.nav_buttons[key] = btn
            self.nav_indicators[key] = indicator

        # Sidebar Net Balance Mini-Widget at bottom
        bottom_box = ctk.CTkFrame(sidebar_inner, fg_color="transparent")
        bottom_box.pack(side="bottom", fill="x", padx=16, pady=20)

        self.sidebar_summary_card = ctk.CTkFrame(
            bottom_box,
            fg_color=THEME["bg_elevated"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["border_strong"],
        )
        self.sidebar_summary_card.pack(fill="x", pady=(0, 14))

        ctk.CTkLabel(
            self.sidebar_summary_card,
            text="NET BALANCE",
            font=font(10, "bold"),
            text_color=THEME["text_muted"],
        ).pack(anchor="w", padx=14, pady=(12, 2))

        self.sidebar_balance_lbl = ctk.CTkLabel(
            self.sidebar_summary_card,
            text="Rs. 0.00",
            font=font(16, "bold"),
            text_color=THEME["text_primary"],
        )
        self.sidebar_balance_lbl.pack(anchor="w", padx=14)

        self.sidebar_tx_count_lbl = ctk.CTkLabel(
            self.sidebar_summary_card,
            text="0 transactions",
            font=font(10),
            text_color=THEME["text_secondary"],
        )
        self.sidebar_tx_count_lbl.pack(anchor="w", padx=14, pady=(2, 12))

        ctk.CTkButton(
            bottom_box,
            text="Export Ledger (CSV)",
            height=34,
            corner_radius=8,
            font=font(11, "bold"),
            fg_color=THEME["btn_muted"],
            hover_color=THEME["btn_muted_hover"],
            text_color=THEME["text_primary"],
            border_width=1,
            border_color=THEME["border"],
            command=lambda: self.export_csv(self.transactions),
        ).pack(fill="x")

        ctk.CTkLabel(
            bottom_box,
            text="v4.0  •  Obsidian Edition",
            font=font(10),
            text_color=THEME["text_muted"],
        ).pack(pady=(10, 0))

        # Main Area (Top Bar + Scrollable Page Container)
        self.main_shell = ctk.CTkFrame(
            self, fg_color=THEME["bg_app"], corner_radius=0
        )
        self.main_shell.grid(row=0, column=1, sticky="nsew")
        self.main_shell.grid_rowconfigure(1, weight=1)
        self.main_shell.grid_columnconfigure(0, weight=1)

        # Top Header Bar
        self.topbar = ctk.CTkFrame(
            self.main_shell,
            height=74,
            fg_color=THEME["bg_sidebar"],
            corner_radius=0,
        )
        self.topbar.grid(row=0, column=0, sticky="ew")
        self.topbar.grid_propagate(False)

        ctk.CTkFrame(
            self.topbar, height=1, fg_color=THEME["border"], corner_radius=0
        ).pack(side="bottom", fill="x")

        topbar_left = ctk.CTkFrame(self.topbar, fg_color="transparent")
        topbar_left.pack(side="left", padx=28, pady=12)

        self.page_title_lbl = ctk.CTkLabel(
            topbar_left,
            text="Dashboard",
            font=font(21, "bold"),
            text_color=THEME["text_primary"],
        )
        self.page_title_lbl.pack(anchor="w")

        self.page_subtitle_lbl = ctk.CTkLabel(
            topbar_left,
            text="Overview & Analytics",
            font=font(11),
            text_color=THEME["text_secondary"],
        )
        self.page_subtitle_lbl.pack(anchor="w")

        topbar_right = ctk.CTkFrame(self.topbar, fg_color="transparent")
        topbar_right.pack(side="right", padx=28)

        date_pill = ctk.CTkFrame(
            topbar_right,
            fg_color=THEME["bg_elevated"],
            corner_radius=8,
            border_width=1,
            border_color=THEME["border_strong"],
        )
        date_pill.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(
            date_pill,
            text=datetime.now().strftime("%a, %d %b %Y"),
            font=font(11, "bold"),
            text_color=THEME["text_secondary"],
        ).pack(padx=12, pady=6)

        ctk.CTkButton(
            topbar_right,
            text="+ Quick Add",
            width=118,
            height=34,
            corner_radius=8,
            font=font(12, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#042F2E",
            command=self.open_quick_add_dialog,
        ).pack(side="left")

        # Scrollable Page Body
        self.page_scroll = ctk.CTkScrollableFrame(
            self.main_shell,
            fg_color=THEME["bg_app"],
            corner_radius=0,
            scrollbar_button_color=THEME["bg_elevated"],
            scrollbar_button_hover_color=THEME["border_strong"],
        )
        self.page_scroll.grid(row=1, column=0, sticky="nsew")

    def switch_page(self, page_key):
        self.active_page = page_key
        for key, title, subtitle in self.NAV_ITEMS:
            btn = self.nav_buttons[key]
            ind = self.nav_indicators[key]
            if key == page_key:
                btn.configure(
                    fg_color=THEME["bg_elevated"],
                    text_color=THEME["text_primary"],
                )
                ind.configure(fg_color=THEME["accent"])
                self.page_title_lbl.configure(text=title)
                self.page_subtitle_lbl.configure(text=subtitle)
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=THEME["text_secondary"],
                )
                ind.configure(fg_color="transparent")

        self.refresh_active_page()

    def refresh_active_page(self):
        self._update_sidebar_summary()
        for widget in self.page_scroll.winfo_children():
            widget.destroy()

        if self.active_page == "dashboard":
            self._render_dashboard()
        elif self.active_page == "income":
            self._render_type_manager("Income")
        elif self.active_page == "expenses":
            self._render_type_manager("Expense")
        elif self.active_page == "records":
            self._render_records_page()
        elif self.active_page == "reports":
            self._render_reports_page()
        elif self.active_page == "budgets":
            self._render_budgets_page()

    def _update_sidebar_summary(self):
        _inc, _exp, bal = calculate_totals(self.transactions)
        bal_color = (
            THEME["income"]
            if bal > 0
            else (THEME["expense"] if bal < 0 else THEME["text_primary"])
        )
        self.sidebar_balance_lbl.configure(text=format_pkr(bal), text_color=bal_color)
        count = len(self.transactions)
        suffix = "transaction" if count == 1 else "transactions"
        self.sidebar_tx_count_lbl.configure(text=f"{count} {suffix}")

    # ---------------- SHARED UI COMPONENTS ----------------

    def show_toast(self, message, kind="success"):
        if self.toast_after_id:
            self.after_cancel(self.toast_after_id)
            self.toast_after_id = None
        if self.toast_frame and self.toast_frame.winfo_exists():
            self.toast_frame.destroy()

        colors = {
            "success": (THEME["income_soft"], THEME["income"]),
            "error": (THEME["expense_soft"], THEME["expense"]),
            "info": (THEME["info_soft"], THEME["info"]),
        }
        bg, border = colors.get(kind, colors["info"])

        self.toast_frame = ctk.CTkFrame(
            self,
            fg_color=bg,
            border_width=1,
            border_color=border,
            corner_radius=10,
        )
        self.toast_frame.place(relx=0.98, rely=0.96, anchor="se")
        self.toast_frame.lift()

        ctk.CTkLabel(
            self.toast_frame,
            text=message,
            font=font(12, "bold"),
            text_color=THEME["text_primary"],
        ).pack(padx=16, pady=10)

        self.toast_after_id = self.after(3200, self._dismiss_toast)

    def _dismiss_toast(self):
        self.toast_after_id = None
        if self.toast_frame and self.toast_frame.winfo_exists():
            self.toast_frame.destroy()
            self.toast_frame = None

    def _create_kpi_card(self, parent, title, value, subtitle, accent_color, column, total_cols=4):
        card = ctk.CTkFrame(
            parent,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
            height=118,
        )
        padx = (0, 8) if column == 0 else ((8, 0) if column == total_cols - 1 else 8)
        card.grid(row=0, column=column, sticky="ew", padx=padx)
        card.pack_propagate(False)

        # Top subtle accent bar
        ctk.CTkFrame(
            card, height=3, fg_color=accent_color, corner_radius=2
        ).pack(fill="x", padx=16, pady=(0, 10))

        ctk.CTkLabel(
            card,
            text=title.upper(),
            font=font(10, "bold"),
            text_color=THEME["text_muted"],
        ).pack(anchor="w", padx=18)

        ctk.CTkLabel(
            card,
            text=value,
            font=font(21, "bold"),
            text_color=accent_color if accent_color != THEME["info"] else THEME["text_primary"],
        ).pack(anchor="w", padx=18, pady=(4, 2))

        ctk.CTkLabel(
            card,
            text=subtitle,
            font=font(11),
            text_color=THEME["text_secondary"],
        ).pack(anchor="w", padx=18)

        return card

    def _create_inline_add_card(self, parent, fixed_type=None):
        card = ctk.CTkFrame(
            parent,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
        )
        card.pack(fill="x", padx=26, pady=(0, 16))

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(16, 10))

        title_text = (
            f"Record New {fixed_type}" if fixed_type else "Quick Add Transaction"
        )
        ctk.CTkLabel(
            header,
            text=title_text,
            font=font(15, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="Press Enter in any field to submit",
            font=font(11),
            text_color=THEME["text_muted"],
        ).pack(side="right")

        form_row = ctk.CTkFrame(card, fg_color="transparent")
        form_row.pack(fill="x", padx=20, pady=(0, 18))

        amount_entry = ctk.CTkEntry(
            form_row,
            placeholder_text="Amount (PKR)",
            width=145,
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        amount_entry.pack(side="left", padx=(0, 8))

        desc_entry = ctk.CTkEntry(
            form_row,
            placeholder_text="Description (e.g., Grocery, Client Invoice)",
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        desc_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

        categories = (
            INCOME_CATEGORIES
            if fixed_type == "Income"
            else (EXPENSE_CATEGORIES if fixed_type == "Expense" else ALL_CATEGORIES)
        )
        cat_menu = ctk.CTkOptionMenu(
            form_row,
            values=categories,
            width=145,
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            button_color=THEME["btn_muted"],
            button_hover_color=THEME["btn_muted_hover"],
            dropdown_fg_color=THEME["bg_card"],
            dropdown_hover_color=THEME["bg_elevated"],
            text_color=THEME["text_primary"],
        )
        cat_menu.set("Salary" if fixed_type == "Income" else "General")
        cat_menu.pack(side="left", padx=(0, 8))

        date_entry = ctk.CTkEntry(
            form_row,
            placeholder_text="DD-MM-YYYY",
            width=120,
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        date_entry.insert(0, datetime.now().strftime("%d-%m-%Y"))
        date_entry.pack(side="left", padx=(0, 10))

        def submit(tx_type):
            self._handle_add_transaction(
                tx_type=tx_type,
                amount_str=amount_entry.get(),
                description=desc_entry.get(),
                category=cat_menu.get(),
                date_str=date_entry.get(),
            )

        if fixed_type in ("Income", "Expense"):
            btn_color = (
                THEME["income"] if fixed_type == "Income" else THEME["expense"]
            )
            btn_hover = (
                THEME["income_hover"]
                if fixed_type == "Income"
                else THEME["expense_hover"]
            )
            btn_text = "#042F2E" if fixed_type == "Income" else "#FFFFFF"
            ctk.CTkButton(
                form_row,
                text=f"+ Add {fixed_type}",
                width=140,
                height=40,
                corner_radius=8,
                font=font(12, "bold"),
                fg_color=btn_color,
                hover_color=btn_hover,
                text_color=btn_text,
                command=lambda: submit(fixed_type),
            ).pack(side="left")
            default_enter_type = fixed_type
        else:
            ctk.CTkButton(
                form_row,
                text="+ Income",
                width=105,
                height=40,
                corner_radius=8,
                font=font(12, "bold"),
                fg_color=THEME["income"],
                hover_color=THEME["income_hover"],
                text_color="#042F2E",
                command=lambda: submit("Income"),
            ).pack(side="left", padx=(0, 6))

            ctk.CTkButton(
                form_row,
                text="- Expense",
                width=105,
                height=40,
                corner_radius=8,
                font=font(12, "bold"),
                fg_color=THEME["expense"],
                hover_color=THEME["expense_hover"],
                text_color="#FFFFFF",
                command=lambda: submit("Expense"),
            ).pack(side="left")
            default_enter_type = "Expense"

        for entry_w in (amount_entry, desc_entry, date_entry):
            entry_w.bind("<Return>", lambda _e, t=default_enter_type: submit(t))

    def _render_transaction_row(self, parent, item, show_duplicate=True):
        is_income = item.get("type") == "Income"
        stripe_color = THEME["income"] if is_income else THEME["expense"]
        badge_bg = THEME["income_soft"] if is_income else THEME["expense_soft"]

        row = ctk.CTkFrame(
            parent,
            fg_color=THEME["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["border"],
        )
        row.pack(fill="x", pady=4)

        # Left indicator bar
        ctk.CTkFrame(
            row, width=4, height=38, corner_radius=2, fg_color=stripe_color
        ).pack(side="left", padx=(10, 12), pady=10)

        # Details column
        details = ctk.CTkFrame(row, fg_color="transparent")
        details.pack(side="left", fill="x", expand=True, pady=10)

        top_line = ctk.CTkFrame(details, fg_color="transparent")
        top_line.pack(fill="x")

        ctk.CTkLabel(
            top_line,
            text=item.get("description", "Untitled"),
            font=font(13, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        cat_pill = ctk.CTkFrame(
            top_line, fg_color=THEME["bg_elevated"], corner_radius=6
        )
        cat_pill.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(
            cat_pill,
            text=item.get("category", "General"),
            font=font(10, "bold"),
            text_color=THEME["text_secondary"],
        ).pack(padx=8, pady=2)

        type_pill = ctk.CTkFrame(top_line, fg_color=badge_bg, corner_radius=6)
        type_pill.pack(side="left", padx=(6, 0))
        ctk.CTkLabel(
            type_pill,
            text=item.get("type", "Expense"),
            font=font(10, "bold"),
            text_color=stripe_color,
        ).pack(padx=8, pady=2)

        ctk.CTkLabel(
            details,
            text=item.get("date", "Unknown date"),
            font=font(11),
            text_color=THEME["text_muted"],
        ).pack(anchor="w", pady=(2, 0))

        # Action buttons (packed right-to-left)
        actions = ctk.CTkFrame(row, fg_color="transparent")
        actions.pack(side="right", padx=(8, 12))

        ctk.CTkButton(
            actions,
            text="Delete",
            width=64,
            height=30,
            corner_radius=7,
            font=font(11, "bold"),
            fg_color=THEME["expense_soft"],
            hover_color=THEME["expense"],
            text_color=THEME["expense"],
            command=lambda tx=item: self._delete_transaction(tx),
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            actions,
            text="Edit",
            width=56,
            height=30,
            corner_radius=7,
            font=font(11, "bold"),
            fg_color=THEME["btn_muted"],
            hover_color=THEME["btn_muted_hover"],
            text_color=THEME["text_primary"],
            command=lambda tx=item: self.open_edit_dialog(tx),
        ).pack(side="right", padx=(6, 0))

        if show_duplicate:
            ctk.CTkButton(
                actions,
                text="Repeat",
                width=62,
                height=30,
                corner_radius=7,
                font=font(11),
                fg_color="transparent",
                hover_color=THEME["btn_muted"],
                border_width=1,
                border_color=THEME["border"],
                text_color=THEME["text_secondary"],
                command=lambda tx=item: self._duplicate_transaction(tx),
            ).pack(side="right")

        # Amount label
        sign = "+" if is_income else "-"
        ctk.CTkLabel(
            row,
            text=f"{sign} {format_pkr(safe_amount(item))}",
            font=font(14, "bold"),
            text_color=stripe_color,
        ).pack(side="right", padx=14)

    # ---------------- DASHBOARD VIEW ----------------

    def _render_dashboard(self):
        income, expenses, balance = calculate_totals(self.transactions)
        savings_rate = ((income - expenses) / income * 100) if income > 0 else 0.0

        current_ym = datetime.now().strftime("%Y-%m")
        this_month_items = [
            i for i in self.transactions
            if (dt := parse_tx_datetime(i)) and dt.strftime("%Y-%m") == current_ym
        ]
        m_inc, m_exp, _m_bal = calculate_totals(this_month_items)

        # KPI Grid
        kpi_grid = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        kpi_grid.pack(fill="x", padx=26, pady=(22, 16))
        for col in range(4):
            kpi_grid.grid_columnconfigure(col, weight=1, uniform="kpi")

        self._create_kpi_card(
            kpi_grid,
            "Total Income",
            format_pkr(income),
            f"This month: {format_pkr(m_inc)}",
            THEME["income"],
            0,
        )
        self._create_kpi_card(
            kpi_grid,
            "Total Expenses",
            format_pkr(expenses),
            f"This month: {format_pkr(m_exp)}",
            THEME["expense"],
            1,
        )
        self._create_kpi_card(
            kpi_grid,
            "Net Balance",
            format_pkr(balance),
            f"{len(self.transactions)} total entries",
            THEME["info"] if balance >= 0 else THEME["expense"],
            2,
        )
        self._create_kpi_card(
            kpi_grid,
            "Savings Rate",
            f"{savings_rate:.1f}%",
            "Healthy (>20%)" if savings_rate >= 20 else "Target: 20%+ of income",
            THEME["purple"] if savings_rate >= 20 else THEME["warning"],
            3,
        )

        # Quick Add Bar
        self._create_inline_add_card(self.page_scroll, fixed_type=None)

        # Charts Row (60% Cashflow / 40% Category Donut)
        charts_row = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        charts_row.pack(fill="x", padx=26, pady=(0, 16))
        charts_row.grid_columnconfigure(0, weight=3)
        charts_row.grid_columnconfigure(1, weight=2)

        # Left Chart: 6-Month Cashflow
        cashflow_card = ctk.CTkFrame(
            charts_row,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
            height=320,
        )
        cashflow_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        cashflow_card.pack_propagate(False)

        cf_hdr = ctk.CTkFrame(cashflow_card, fg_color="transparent")
        cf_hdr.pack(fill="x", padx=18, pady=(14, 0))
        ctk.CTkLabel(
            cf_hdr,
            text="6-Month Cashflow Overview",
            font=font(14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")
        ctk.CTkLabel(
            cf_hdr,
            text="Income vs Expenses vs Net",
            font=font(11),
            text_color=THEME["text_muted"],
        ).pack(side="right")

        self._embed_cashflow_chart(cashflow_card)

        # Right Chart: Expense Category Breakdown
        donut_card = ctk.CTkFrame(
            charts_row,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
            height=320,
        )
        donut_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        donut_card.pack_propagate(False)

        dn_hdr = ctk.CTkFrame(donut_card, fg_color="transparent")
        dn_hdr.pack(fill="x", padx=18, pady=(14, 0))
        ctk.CTkLabel(
            dn_hdr,
            text="Expense Breakdown",
            font=font(14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")
        ctk.CTkLabel(
            dn_hdr,
            text="All-time categories",
            font=font(11),
            text_color=THEME["text_muted"],
        ).pack(side="right")

        self._embed_category_donut_chart(donut_card, self.transactions, "Expense")

        # Budget Health Snapshot (if overall or category budgets configured)
        self._render_budget_snapshot_widget(self.page_scroll, m_exp)

        # Recent Transactions Header + List
        recent_hdr = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        recent_hdr.pack(fill="x", padx=26, pady=(6, 8))

        ctk.CTkLabel(
            recent_hdr,
            text="Recent Transactions",
            font=font(16, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        ctk.CTkButton(
            recent_hdr,
            text="View All Records ->",
            width=135,
            height=30,
            corner_radius=8,
            font=font(11, "bold"),
            fg_color=THEME["btn_muted"],
            hover_color=THEME["btn_muted_hover"],
            text_color=THEME["accent"],
            command=lambda: self.switch_page("records"),
        ).pack(side="right")

        recent_list = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        recent_list.pack(fill="x", padx=26, pady=(0, 24))

        recent_items = self.get_sorted_transactions(self.transactions, "Newest First")[:7]
        if not recent_items:
            self._render_empty_state(
                recent_list,
                "No transactions recorded yet",
                "Use the Quick Add bar above to log your first income or expense.",
            )
        else:
            for item in recent_items:
                self._render_transaction_row(recent_list, item, show_duplicate=False)

    def _render_budget_snapshot_widget(self, parent, month_expenses):
        overall = self.budgets.get("monthly_overall", 0.0)
        if overall <= 0:
            return

        ratio = min(month_expenses / overall, 1.0)
        pct = (month_expenses / overall) * 100
        bar_color = (
            THEME["expense"]
            if pct >= 100
            else (THEME["warning"] if pct >= 75 else THEME["accent"])
        )

        card = ctk.CTkFrame(
            parent,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
        )
        card.pack(fill="x", padx=26, pady=(0, 16))

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.pack(fill="x", padx=20, pady=(14, 8))

        ctk.CTkLabel(
            top,
            text=f"Monthly Budget Health ({datetime.now().strftime('%B %Y')})",
            font=font(13, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        ctk.CTkLabel(
            top,
            text=f"{format_pkr(month_expenses)} / {format_pkr(overall)}  ({pct:.1f}%)",
            font=font(12, "bold"),
            text_color=bar_color,
        ).pack(side="right")

        pb = ctk.CTkProgressBar(
            card,
            height=9,
            corner_radius=5,
            fg_color=THEME["bg_elevated"],
            progress_color=bar_color,
        )
        pb.pack(fill="x", padx=20, pady=(0, 16))
        pb.set(ratio)

    # ---------------- INCOME / EXPENSE TYPE MANAGER VIEW ----------------

    def _render_type_manager(self, tx_type):
        is_income = tx_type == "Income"
        accent = THEME["income"] if is_income else THEME["expense"]
        items = [i for i in self.transactions if i.get("type") == tx_type]
        total = sum(safe_amount(i) for i in items)

        current_ym = datetime.now().strftime("%Y-%m")
        month_items = [
            i for i in items
            if (dt := parse_tx_datetime(i)) and dt.strftime("%Y-%m") == current_ym
        ]
        month_total = sum(safe_amount(i) for i in month_items)

        # Category totals
        cat_totals = {}
        for i in items:
            c = i.get("category", "General")
            cat_totals[c] = cat_totals.get(c, 0.0) + safe_amount(i)
        top_cat = max(cat_totals, key=cat_totals.get) if cat_totals else "—"
        avg_val = (total / len(items)) if items else 0.0

        # KPI Grid (4 columns)
        kpi_grid = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        kpi_grid.pack(fill="x", padx=26, pady=(22, 16))
        for col in range(4):
            kpi_grid.grid_columnconfigure(col, weight=1, uniform="type_kpi")

        self._create_kpi_card(
            kpi_grid,
            f"Total {tx_type}",
            format_pkr(total),
            f"{len(items)} total entries",
            accent,
            0,
        )
        self._create_kpi_card(
            kpi_grid,
            "This Month",
            format_pkr(month_total),
            f"{len(month_items)} entries in {datetime.now().strftime('%b')}",
            THEME["info"],
            1,
        )
        self._create_kpi_card(
            kpi_grid,
            "Top Category",
            top_cat,
            format_pkr(cat_totals.get(top_cat, 0.0)) if cat_totals else "No data",
            THEME["purple"],
            2,
        )
        self._create_kpi_card(
            kpi_grid,
            "Average Entry",
            format_pkr(avg_val),
            f"Per {tx_type.lower()} record",
            THEME["warning"],
            3,
        )

        # Quick add form locked to tx_type
        self._create_inline_add_card(self.page_scroll, fixed_type=tx_type)

        # Analytics split: Category Donut + Category Breakdown list
        split = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        split.pack(fill="x", padx=26, pady=(0, 16))
        split.grid_columnconfigure(0, weight=2)
        split.grid_columnconfigure(1, weight=3)

        donut_card = ctk.CTkFrame(
            split,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
            height=290,
        )
        donut_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        donut_card.pack_propagate(False)

        ctk.CTkLabel(
            donut_card,
            text=f"{tx_type} Distribution",
            font=font(14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=18, pady=(14, 0))

        self._embed_category_donut_chart(donut_card, self.transactions, tx_type)

        breakdown_card = ctk.CTkFrame(
            split,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
            height=290,
        )
        breakdown_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))
        breakdown_card.pack_propagate(False)

        ctk.CTkLabel(
            breakdown_card,
            text=f"Top {tx_type} Categories",
            font=font(14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=18, pady=(14, 10))

        if not cat_totals:
            self._render_empty_state(
                breakdown_card,
                f"No {tx_type.lower()} categories yet",
                f"Add a {tx_type.lower()} transaction to see category distribution.",
            )
        else:
            sorted_cats = sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)[:5]
            for idx, (cat_name, cat_amt) in enumerate(sorted_cats):
                pct = (cat_amt / total * 100) if total > 0 else 0
                c_color = CATEGORY_PALETTE[idx % len(CATEGORY_PALETTE)]

                row = ctk.CTkFrame(breakdown_card, fg_color="transparent")
                row.pack(fill="x", padx=18, pady=5)

                lbl_row = ctk.CTkFrame(row, fg_color="transparent")
                lbl_row.pack(fill="x")
                ctk.CTkLabel(
                    lbl_row, text=cat_name, font=font(12, "bold"), text_color=THEME["text_primary"]
                ).pack(side="left")
                ctk.CTkLabel(
                    lbl_row,
                    text=f"{format_pkr(cat_amt)}  ({pct:.1f}%)",
                    font=font(11, "bold"),
                    text_color=THEME["text_secondary"],
                ).pack(side="right")

                pb = ctk.CTkProgressBar(
                    row, height=7, corner_radius=4, fg_color=THEME["bg_elevated"], progress_color=c_color
                )
                pb.pack(fill="x", pady=(4, 0))
                pb.set(min(pct / 100.0, 1.0))

        # Records List for this type
        list_hdr = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        list_hdr.pack(fill="x", padx=26, pady=(6, 8))
        ctk.CTkLabel(
            list_hdr,
            text=f"{tx_type} Ledger ({len(items)})",
            font=font(16, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        list_box = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        list_box.pack(fill="x", padx=26, pady=(0, 24))

        sorted_items = self.get_sorted_transactions(items, "Newest First")
        if not sorted_items:
            self._render_empty_state(
                list_box,
                f"No {tx_type.lower()} records yet",
                f"Use the form above to record your first {tx_type.lower()}.",
            )
        else:
            for item in sorted_items:
                self._render_transaction_row(list_box, item)

    # ---------------- FULL RECORDS & FILTER VIEW ----------------

    def _render_records_page(self):
        # Quick add compact bar at top? Keep Records clean and focused on search/filter/export!
        filter_card = ctk.CTkFrame(
            self.page_scroll,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
        )
        filter_card.pack(fill="x", padx=26, pady=(22, 12))

        row1 = ctk.CTkFrame(filter_card, fg_color="transparent")
        row1.pack(fill="x", padx=18, pady=(16, 10))

        search_entry = ctk.CTkEntry(
            row1,
            textvariable=self.record_search_var,
            placeholder_text="Search description, category, or amount...",
            height=38,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        months = self.get_month_options()
        if self.record_month_var.get() not in months:
            self.record_month_var.set("All Months")

        type_opt = ctk.CTkOptionMenu(
            row1,
            values=["All Types", "Income", "Expense"],
            variable=self.record_type_var,
            width=125,
            height=38,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            button_color=THEME["btn_muted"],
            button_hover_color=THEME["btn_muted_hover"],
            dropdown_fg_color=THEME["bg_card"],
            dropdown_hover_color=THEME["bg_elevated"],
            dropdown_text_color=THEME["text_primary"],
            text_color=THEME["text_primary"],
            command=lambda _v: self._populate_records_list(),
        )
        type_opt.pack(side="left", padx=(0, 8))

        cat_opt = ctk.CTkOptionMenu(
            row1,
            values=["All Categories"] + ALL_CATEGORIES,
            variable=self.record_cat_var,
            width=145,
            height=38,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            button_color=THEME["btn_muted"],
            button_hover_color=THEME["btn_muted_hover"],
            dropdown_fg_color=THEME["bg_card"],
            dropdown_hover_color=THEME["bg_elevated"],
            dropdown_text_color=THEME["text_primary"],
            text_color=THEME["text_primary"],
            command=lambda _v: self._populate_records_list(),
        )
        cat_opt.pack(side="left", padx=(0, 8))

        month_opt = ctk.CTkOptionMenu(
            row1,
            values=months,
            variable=self.record_month_var,
            width=130,
            height=38,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            button_color=THEME["btn_muted"],
            button_hover_color=THEME["btn_muted_hover"],
            dropdown_fg_color=THEME["bg_card"],
            dropdown_hover_color=THEME["bg_elevated"],
            dropdown_text_color=THEME["text_primary"],
            text_color=THEME["text_primary"],
            command=lambda _v: self._populate_records_list(),
        )
        month_opt.pack(side="left", padx=(0, 8))

        sort_opt = ctk.CTkOptionMenu(
            row1,
            values=[
                "Newest First",
                "Oldest First",
                "Amount: High to Low",
                "Amount: Low to High",
            ],
            variable=self.record_sort_var,
            width=165,
            height=38,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            button_color=THEME["btn_muted"],
            button_hover_color=THEME["btn_muted_hover"],
            dropdown_fg_color=THEME["bg_card"],
            dropdown_hover_color=THEME["bg_elevated"],
            dropdown_text_color=THEME["text_primary"],
            text_color=THEME["text_primary"],
            command=lambda _v: self._populate_records_list(),
        )
        sort_opt.pack(side="left")

        row2 = ctk.CTkFrame(filter_card, fg_color="transparent")
        row2.pack(fill="x", padx=18, pady=(0, 14))

        self.records_summary_lbl = ctk.CTkLabel(
            row2,
            text="",
            font=font(12, "bold"),
            text_color=THEME["text_secondary"],
        )
        self.records_summary_lbl.pack(side="left")

        ctk.CTkButton(
            row2,
            text="Export Filtered CSV",
            width=140,
            height=30,
            corner_radius=7,
            font=font(11, "bold"),
            fg_color=THEME["accent_soft"],
            hover_color=THEME["accent_hover"],
            text_color=THEME["accent"],
            command=lambda: self.export_csv(self._get_filtered_records()),
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            row2,
            text="Reset Filters",
            width=105,
            height=30,
            corner_radius=7,
            font=font(11, "bold"),
            fg_color=THEME["btn_muted"],
            hover_color=THEME["btn_muted_hover"],
            text_color=THEME["text_primary"],
            command=self._reset_record_filters,
        ).pack(side="right")

        self.records_list_container = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        self.records_list_container.pack(fill="x", padx=26, pady=(0, 24))

        # Bind live search
        search_entry.bind("<KeyRelease>", lambda _e: self._populate_records_list())
        self._populate_records_list()

    def _get_filtered_records(self):
        query = self.record_search_var.get().strip().lower()
        t_filter = self.record_type_var.get()
        c_filter = self.record_cat_var.get()
        m_filter = self.record_month_var.get()

        filtered = []
        for item in self.transactions:
            if query:
                haystack = (
                    f"{item.get('description', '')} "
                    f"{item.get('category', '')} "
                    f"{item.get('amount', '')}"
                ).lower()
                if query not in haystack:
                    continue
            if t_filter != "All Types" and item.get("type") != t_filter:
                continue
            if c_filter != "All Categories" and item.get("category") != c_filter:
                continue
            if m_filter != "All Months":
                dt = parse_tx_datetime(item)
                if not dt or dt.strftime("%Y-%m") != m_filter:
                    continue
            filtered.append(item)

        return self.get_sorted_transactions(filtered, self.record_sort_var.get())

    def _populate_records_list(self):
        if not hasattr(self, "records_list_container") or not self.records_list_container.winfo_exists():
            return

        for w in self.records_list_container.winfo_children():
            w.destroy()

        items = self._get_filtered_records()
        inc, exp, net = calculate_totals(items)
        self.records_summary_lbl.configure(
            text=(
                f"{len(items)} record(s)   •   "
                f"Income: {format_pkr(inc)}   •   "
                f"Expenses: {format_pkr(exp)}   •   "
                f"Net: {format_pkr(net, signed=True)}"
            )
        )

        if not items:
            self._render_empty_state(
                self.records_list_container,
                "No matching transactions",
                "Try clearing filters or adjusting your search query.",
            )
            return

        for item in items:
            self._render_transaction_row(self.records_list_container, item)

    def _reset_record_filters(self):
        self.record_search_var.set("")
        self.record_type_var.set("All Types")
        self.record_cat_var.set("All Categories")
        self.record_month_var.set("All Months")
        self.record_sort_var.set("Newest First")
        self._populate_records_list()

    # ---------------- MONTHLY REPORTS VIEW ----------------

    def _render_reports_page(self):
        months = self.get_month_options()
        if self.report_month_var.get() not in months:
            self.report_month_var.set("All Months")

        # Controls Bar
        ctrl_card = ctk.CTkFrame(
            self.page_scroll,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
        )
        ctrl_card.pack(fill="x", padx=26, pady=(22, 16))

        ctrl_inner = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        ctrl_inner.pack(fill="x", padx=20, pady=14)

        ctk.CTkLabel(
            ctrl_inner,
            text="Reporting Period:",
            font=font(13, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left", padx=(0, 12))

        ctk.CTkOptionMenu(
            ctrl_inner,
            values=months,
            variable=self.report_month_var,
            width=165,
            height=36,
            corner_radius=8,
            font=font(12, "bold"),
            fg_color=THEME["bg_elevated"],
            button_color=THEME["accent"],
            button_hover_color=THEME["accent_hover"],
            dropdown_fg_color=THEME["bg_card"],
            dropdown_hover_color=THEME["bg_elevated"],
            dropdown_text_color=THEME["text_primary"],
            text_color=THEME["text_primary"],
            command=lambda _v: self.refresh_active_page(),
        ).pack(side="left")

        selected_month = self.report_month_var.get()
        if selected_month == "All Months":
            period_items = self.transactions[:]
            period_title = "All-Time Financial Statement"
        else:
            period_items = [
                i for i in self.transactions
                if (dt := parse_tx_datetime(i)) and dt.strftime("%Y-%m") == selected_month
            ]
            period_title = datetime.strptime(selected_month, "%Y-%m").strftime("%B %Y") + " Statement"

        ctk.CTkButton(
            ctrl_inner,
            text="Export Statement (.txt)",
            width=165,
            height=36,
            corner_radius=8,
            font=font(12, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#042F2E",
            command=lambda: self._export_text_report(period_title, period_items),
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            ctrl_inner,
            text="Export CSV",
            width=110,
            height=36,
            corner_radius=8,
            font=font(12, "bold"),
            fg_color=THEME["btn_muted"],
            hover_color=THEME["btn_muted_hover"],
            text_color=THEME["text_primary"],
            command=lambda: self.export_csv(period_items),
        ).pack(side="right")

        # Statement KPIs
        inc, exp, net = calculate_totals(period_items)
        savings_rate = ((inc - exp) / inc * 100) if inc > 0 else 0.0

        kpi_grid = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        kpi_grid.pack(fill="x", padx=26, pady=(0, 16))
        for col in range(4):
            kpi_grid.grid_columnconfigure(col, weight=1, uniform="rep_kpi")

        self._create_kpi_card(
            kpi_grid,
            "Period Income",
            format_pkr(inc),
            f"{sum(1 for i in period_items if i.get('type') == 'Income')} credits",
            THEME["income"],
            0,
        )
        self._create_kpi_card(
            kpi_grid,
            "Period Expenses",
            format_pkr(exp),
            f"{sum(1 for i in period_items if i.get('type') == 'Expense')} debits",
            THEME["expense"],
            1,
        )
        self._create_kpi_card(
            kpi_grid,
            "Net Cashflow",
            format_pkr(net, signed=True),
            "Surplus" if net >= 0 else "Deficit",
            THEME["info"] if net >= 0 else THEME["expense"],
            2,
        )
        self._create_kpi_card(
            kpi_grid,
            "Savings Ratio",
            f"{savings_rate:.1f}%",
            f"{len(period_items)} total entries",
            THEME["purple"] if savings_rate >= 20 else THEME["warning"],
            3,
        )

        # Two-column breakdown: Category Table + Top Expenses
        body_grid = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        body_grid.pack(fill="x", padx=26, pady=(0, 24))
        body_grid.grid_columnconfigure(0, weight=3)
        body_grid.grid_columnconfigure(1, weight=2)

        # Left: Category Breakdown Table
        cat_card = ctk.CTkFrame(
            body_grid,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
        )
        cat_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        ctk.CTkLabel(
            cat_card,
            text=f"{period_title} — Category Summary",
            font=font(14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=20, pady=(16, 12))

        exp_by_cat = {}
        count_by_cat = {}
        for item in period_items:
            if item.get("type") == "Expense":
                c = item.get("category", "General")
                exp_by_cat[c] = exp_by_cat.get(c, 0.0) + safe_amount(item)
                count_by_cat[c] = count_by_cat.get(c, 0) + 1

        if not exp_by_cat:
            self._render_empty_state(
                cat_card,
                "No expenses in this period",
                "Select another month or add expense entries.",
            )
        else:
            # Table Header
            hdr_row = ctk.CTkFrame(cat_card, fg_color=THEME["bg_elevated"], corner_radius=8)
            hdr_row.pack(fill="x", padx=18, pady=(0, 6))
            hdr_row.grid_columnconfigure(0, weight=3)
            hdr_row.grid_columnconfigure(1, weight=1)
            hdr_row.grid_columnconfigure(2, weight=2)
            hdr_row.grid_columnconfigure(3, weight=1)

            for idx, col_title in enumerate(["Category", "Count", "Spent", "Share"]):
                ctk.CTkLabel(
                    hdr_row,
                    text=col_title.upper(),
                    font=font(10, "bold"),
                    text_color=THEME["text_muted"],
                ).grid(row=0, column=idx, sticky="w" if idx == 0 else "e", padx=12, pady=8)

            for cat_name, amt in sorted(exp_by_cat.items(), key=lambda x: x[1], reverse=True):
                share = (amt / exp * 100) if exp > 0 else 0.0
                row = ctk.CTkFrame(cat_card, fg_color="transparent")
                row.pack(fill="x", padx=18, pady=2)
                row.grid_columnconfigure(0, weight=3)
                row.grid_columnconfigure(1, weight=1)
                row.grid_columnconfigure(2, weight=2)
                row.grid_columnconfigure(3, weight=1)

                ctk.CTkLabel(
                    row, text=cat_name, font=font(12, "bold"), text_color=THEME["text_primary"]
                ).grid(row=0, column=0, sticky="w", padx=12, pady=6)
                ctk.CTkLabel(
                    row, text=str(count_by_cat[cat_name]), font=font(12), text_color=THEME["text_secondary"]
                ).grid(row=0, column=1, sticky="e", padx=12, pady=6)
                ctk.CTkLabel(
                    row, text=format_pkr(amt), font=font(12, "bold"), text_color=THEME["expense"]
                ).grid(row=0, column=2, sticky="e", padx=12, pady=6)
                ctk.CTkLabel(
                    row, text=f"{share:.1f}%", font=font(12), text_color=THEME["text_secondary"]
                ).grid(row=0, column=3, sticky="e", padx=12, pady=6)

                ctk.CTkFrame(cat_card, height=1, fg_color=THEME["border"]).pack(
                    fill="x", padx=24
                )

            ctk.CTkFrame(cat_card, height=12, fg_color="transparent").pack()

        # Right: Largest Expenses in Period
        top_card = ctk.CTkFrame(
            body_grid,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
        )
        top_card.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        ctk.CTkLabel(
            top_card,
            text="Highest Expenses",
            font=font(14, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=20, pady=(16, 12))

        top_expenses = sorted(
            [i for i in period_items if i.get("type") == "Expense"],
            key=safe_amount,
            reverse=True,
        )[:6]

        if not top_expenses:
            self._render_empty_state(
                top_card,
                "No expense highlights",
                "Expenses for the selected period appear here.",
            )
        else:
            for item in top_expenses:
                r = ctk.CTkFrame(
                    top_card, fg_color=THEME["bg_elevated"], corner_radius=10
                )
                r.pack(fill="x", padx=18, pady=4)
                left = ctk.CTkFrame(r, fg_color="transparent")
                left.pack(side="left", padx=12, pady=8)
                ctk.CTkLabel(
                    left,
                    text=item.get("description", "Untitled"),
                    font=font(12, "bold"),
                    text_color=THEME["text_primary"],
                ).pack(anchor="w")
                ctk.CTkLabel(
                    left,
                    text=f"{item.get('category', 'General')} • {item.get('date', '')}",
                    font=font(10),
                    text_color=THEME["text_muted"],
                ).pack(anchor="w")
                ctk.CTkLabel(
                    r,
                    text=format_pkr(safe_amount(item)),
                    font=font(12, "bold"),
                    text_color=THEME["expense"],
                ).pack(side="right", padx=12)

            ctk.CTkFrame(top_card, height=12, fg_color="transparent").pack()

    # ---------------- BUDGETS VIEW ----------------

    def _render_budgets_page(self):
        current_ym = datetime.now().strftime("%Y-%m")
        month_expenses = [
            i for i in self.transactions
            if i.get("type") == "Expense"
            and (dt := parse_tx_datetime(i))
            and dt.strftime("%Y-%m") == current_ym
        ]
        total_spent_month = sum(safe_amount(i) for i in month_expenses)
        overall_limit = self.budgets.get("monthly_overall", 0.0)

        # Overall Budget Card
        overall_card = ctk.CTkFrame(
            self.page_scroll,
            fg_color=THEME["bg_card"],
            corner_radius=14,
            border_width=1,
            border_color=THEME["border"],
        )
        overall_card.pack(fill="x", padx=26, pady=(22, 16))

        top = ctk.CTkFrame(overall_card, fg_color="transparent")
        top.pack(fill="x", padx=22, pady=(18, 10))

        title_col = ctk.CTkFrame(top, fg_color="transparent")
        title_col.pack(side="left")
        ctk.CTkLabel(
            title_col,
            text=f"Overall Monthly Budget  ({datetime.now().strftime('%B %Y')})",
            font=font(16, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col,
            text="Track total monthly spending against your target cap.",
            font=font(11),
            text_color=THEME["text_secondary"],
        ).pack(anchor="w")

        ctk.CTkButton(
            top,
            text="Set Overall Budget",
            width=145,
            height=36,
            corner_radius=8,
            font=font(12, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#042F2E",
            command=lambda: self.open_budget_dialog(None),
        ).pack(side="right")

        if overall_limit > 0:
            pct = (total_spent_month / overall_limit) * 100
            rem = overall_limit - total_spent_month
            bar_color = (
                THEME["expense"]
                if pct >= 100
                else (THEME["warning"] if pct >= 75 else THEME["accent"])
            )

            stats_row = ctk.CTkFrame(overall_card, fg_color="transparent")
            stats_row.pack(fill="x", padx=22, pady=(4, 8))
            ctk.CTkLabel(
                stats_row,
                text=f"Spent: {format_pkr(total_spent_month)} of {format_pkr(overall_limit)}",
                font=font(13, "bold"),
                text_color=THEME["text_primary"],
            ).pack(side="left")
            rem_text = (
                f"Remaining: {format_pkr(rem)}"
                if rem >= 0
                else f"Over budget by {format_pkr(abs(rem))}"
            )
            ctk.CTkLabel(
                stats_row,
                text=f"{rem_text}  ({pct:.1f}%)",
                font=font(12, "bold"),
                text_color=bar_color,
            ).pack(side="right")

            pb = ctk.CTkProgressBar(
                overall_card,
                height=11,
                corner_radius=6,
                fg_color=THEME["bg_elevated"],
                progress_color=bar_color,
            )
            pb.pack(fill="x", padx=22, pady=(0, 20))
            pb.set(min(total_spent_month / overall_limit, 1.0))
        else:
            ctk.CTkLabel(
                overall_card,
                text=f"No overall cap set yet. Current month spending: {format_pkr(total_spent_month)}",
                font=font(12),
                text_color=THEME["text_muted"],
            ).pack(anchor="w", padx=22, pady=(0, 18))

        # Category Budgets Header
        cat_hdr = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        cat_hdr.pack(fill="x", padx=26, pady=(6, 10))
        ctk.CTkLabel(
            cat_hdr,
            text="Category Monthly Limits",
            font=font(16, "bold"),
            text_color=THEME["text_primary"],
        ).pack(side="left")

        ctk.CTkButton(
            cat_hdr,
            text="+ Set Category Limit",
            width=155,
            height=34,
            corner_radius=8,
            font=font(12, "bold"),
            fg_color=THEME["btn_muted"],
            hover_color=THEME["btn_muted_hover"],
            text_color=THEME["accent"],
            command=lambda: self.open_budget_dialog("Food"),
        ).pack(side="right")

        cat_spent = {}
        for item in month_expenses:
            c = item.get("category", "General")
            cat_spent[c] = cat_spent.get(c, 0.0) + safe_amount(item)

        cat_grid = ctk.CTkFrame(self.page_scroll, fg_color="transparent")
        cat_grid.pack(fill="x", padx=26, pady=(0, 24))
        cat_grid.grid_columnconfigure(0, weight=1, uniform="bcat")
        cat_grid.grid_columnconfigure(1, weight=1, uniform="bcat")

        for idx, cat in enumerate(EXPENSE_CATEGORIES):
            limit = self.budgets.get("categories", {}).get(cat, 0.0)
            spent = cat_spent.get(cat, 0.0)
            row_i = idx // 2
            col_i = idx % 2
            padx = (0, 8) if col_i == 0 else (8, 0)

            card = ctk.CTkFrame(
                cat_grid,
                fg_color=THEME["bg_card"],
                corner_radius=12,
                border_width=1,
                border_color=THEME["border"],
            )
            card.grid(row=row_i, column=col_i, sticky="ew", padx=padx, pady=6)

            top_r = ctk.CTkFrame(card, fg_color="transparent")
            top_r.pack(fill="x", padx=16, pady=(12, 6))

            ctk.CTkLabel(
                top_r, text=cat, font=font(13, "bold"), text_color=THEME["text_primary"]
            ).pack(side="left")

            ctk.CTkButton(
                top_r,
                text="Edit" if limit > 0 else "Set Limit",
                width=74,
                height=26,
                corner_radius=6,
                font=font(10, "bold"),
                fg_color=THEME["btn_muted"],
                hover_color=THEME["btn_muted_hover"],
                text_color=THEME["text_primary"],
                command=lambda c=cat: self.open_budget_dialog(c),
            ).pack(side="right")

            if limit > 0:
                pct = (spent / limit) * 100
                p_color = (
                    THEME["expense"]
                    if pct >= 100
                    else (THEME["warning"] if pct >= 75 else THEME["accent"])
                )
                ctk.CTkLabel(
                    card,
                    text=f"{format_pkr(spent)} / {format_pkr(limit)}  ({pct:.0f}%)",
                    font=font(11, "bold"),
                    text_color=p_color,
                ).pack(anchor="w", padx=16)
                pb = ctk.CTkProgressBar(
                    card, height=7, corner_radius=4, fg_color=THEME["bg_elevated"], progress_color=p_color
                )
                pb.pack(fill="x", padx=16, pady=(6, 14))
                pb.set(min(spent / limit, 1.0))
            else:
                ctk.CTkLabel(
                    card,
                    text=f"Spent this month: {format_pkr(spent)}  •  No limit set",
                    font=font(11),
                    text_color=THEME["text_muted"],
                ).pack(anchor="w", padx=16, pady=(2, 14))

    # ---------------- MATPLOTLIB CHARTS ----------------

    def _embed_cashflow_chart(self, parent):
        fig = Figure(figsize=(6.4, 2.7), dpi=100, facecolor=THEME["bg_card"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(THEME["bg_card"])

        now = datetime.now()
        months = []
        for i in range(5, -1, -1):
            m = now.month - i
            y = now.year
            while m <= 0:
                m += 12
                y -= 1
            months.append(f"{y}-{m:02d}")

        inc_map = {m: 0.0 for m in months}
        exp_map = {m: 0.0 for m in months}

        for item in self.transactions:
            dt = parse_tx_datetime(item)
            if not dt:
                continue
            key = dt.strftime("%Y-%m")
            if key not in inc_map:
                continue
            amt = safe_amount(item)
            if item.get("type") == "Income":
                inc_map[key] += amt
            elif item.get("type") == "Expense":
                exp_map[key] += amt

        labels = [datetime.strptime(m, "%Y-%m").strftime("%b %y") for m in months]
        inc_vals = [inc_map[m] for m in months]
        exp_vals = [exp_map[m] for m in months]
        net_vals = [inc_map[m] - exp_map[m] for m in months]

        x = list(range(len(months)))
        w = 0.25

        ax.bar([i - w for i in x], inc_vals, w, label="Income", color=THEME["income"], zorder=3)
        ax.bar(x, exp_vals, w, label="Expenses", color=THEME["expense"], zorder=3)
        ax.bar([i + w for i in x], net_vals, w, label="Net", color=THEME["info"], zorder=3)

        ax.axhline(0, color=THEME["border_strong"], linewidth=0.9, zorder=2)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, color=THEME["text_secondary"], fontsize=8.5)
        ax.yaxis.set_major_formatter(FuncFormatter(compact_currency))
        ax.tick_params(axis="y", colors=THEME["text_secondary"], labelsize=8.5)
        ax.grid(axis="y", color=THEME["border"], alpha=0.55, linestyle="--", linewidth=0.7, zorder=0)
        ax.set_axisbelow(True)

        for spine_name in ("top", "right"):
            ax.spines[spine_name].set_visible(False)
        for spine_name in ("bottom", "left"):
            ax.spines[spine_name].set_color(THEME["border"])

        ax.legend(
            facecolor=THEME["bg_card"],
            labelcolor=THEME["text_primary"],
            frameon=False,
            fontsize=8.5,
            ncol=3,
            loc="upper left",
        )
        fig.tight_layout(pad=1.4)

        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw_idle()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(4, 10))

    def _embed_category_donut_chart(self, parent, items, tx_type):
        cat_map = {}
        for item in items:
            if item.get("type") == tx_type:
                c = item.get("category", "General")
                cat_map[c] = cat_map.get(c, 0.0) + safe_amount(item)

        if not cat_map or sum(cat_map.values()) <= 0:
            self._render_empty_state(
                parent,
                f"No {tx_type.lower()} chart data",
                f"Add {tx_type.lower()} transactions to visualize breakdown.",
            )
            return

        sorted_cats = sorted(cat_map.items(), key=lambda x: x[1], reverse=True)
        # Group smaller categories beyond top 5 into "Other" for clean donut readability
        if len(sorted_cats) > 5:
            top5 = sorted_cats[:5]
            other_sum = sum(v for _k, v in sorted_cats[5:])
            sorted_cats = top5 + [("Other", other_sum)]

        labels = [k for k, _v in sorted_cats]
        values = [v for _k, v in sorted_cats]
        total = sum(values)
        colors = [CATEGORY_PALETTE[i % len(CATEGORY_PALETTE)] for i in range(len(labels))]

        fig = Figure(figsize=(4.2, 2.7), dpi=100, facecolor=THEME["bg_card"])
        ax = fig.add_subplot(111)
        ax.set_facecolor(THEME["bg_card"])

        wedges, _texts = ax.pie(
            values,
            colors=colors,
            startangle=90,
            wedgeprops={"width": 0.36, "edgecolor": THEME["bg_card"], "linewidth": 2},
        )

        ax.text(
            0,
            0.06,
            "TOTAL",
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="bold",
            color=THEME["text_muted"],
        )
        ax.text(
            0,
            -0.12,
            compact_currency(total),
            ha="center",
            va="center",
            fontsize=11,
            fontweight="bold",
            color=THEME["text_primary"],
        )

        legend_labels = [f"{lbl} ({val / total * 100:.0f}%)" for lbl, val in sorted_cats]
        ax.legend(
            wedges,
            legend_labels,
            loc="center left",
            bbox_to_anchor=(0.92, 0.5),
            frameon=False,
            fontsize=8,
            labelcolor=THEME["text_secondary"],
        )
        fig.subplots_adjust(left=0.02, right=0.58, top=0.95, bottom=0.05)

        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw_idle()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=(4, 10))

    def _render_empty_state(self, parent, title, subtitle):
        box = ctk.CTkFrame(
            parent,
            fg_color=THEME["bg_card"],
            corner_radius=12,
            border_width=1,
            border_color=THEME["border"],
        )
        box.pack(fill="x", padx=14, pady=12)
        ctk.CTkLabel(
            box, text=title, font=font(13, "bold"), text_color=THEME["text_primary"]
        ).pack(pady=(20, 4))
        ctk.CTkLabel(
            box, text=subtitle, font=font(11), text_color=THEME["text_muted"]
        ).pack(pady=(0, 20))

    # ---------------- TRANSACTIONS CRUD & DIALOGS ----------------

    def _parse_user_date(self, date_str):
        raw = date_str.strip()
        if not raw:
            return datetime.now().strftime("%d-%m-%Y %I:%M %p")
        for fmt in ("%d-%m-%Y %I:%M %p", "%d-%m-%Y %H:%M", "%d-%m-%Y", "%Y-%m-%d"):
            try:
                dt = datetime.strptime(raw, fmt)
                if fmt in ("%d-%m-%Y", "%Y-%m-%d"):
                    now = datetime.now()
                    dt = dt.replace(hour=now.hour, minute=now.minute)
                return dt.strftime("%d-%m-%Y %I:%M %p")
            except ValueError:
                continue
        return None

    def _handle_add_transaction(self, tx_type, amount_str, description, category, date_str):
        try:
            amount = float(amount_str.strip().replace(",", ""))
        except ValueError:
            self.show_toast("Please enter a valid numeric amount.", "error")
            return False

        if amount <= 0:
            self.show_toast("Amount must be greater than zero.", "error")
            return False

        clean_desc = description.strip()
        if not clean_desc:
            self.show_toast("Please enter a transaction description.", "error")
            return False

        formatted_date = self._parse_user_date(date_str)
        if not formatted_date:
            self.show_toast("Invalid date. Use DD-MM-YYYY format.", "error")
            return False

        self.transactions.append(
            {
                "id": uuid.uuid4().hex[:10],
                "type": tx_type,
                "amount": round(amount, 2),
                "description": clean_desc,
                "category": category or "General",
                "date": formatted_date,
            }
        )
        self.save_data()
        self.refresh_active_page()
        self.show_toast(f"{tx_type} of {format_pkr(amount)} recorded.", "success")
        return True

    def _duplicate_transaction(self, item):
        self.transactions.append(
            {
                "id": uuid.uuid4().hex[:10],
                "type": item.get("type", "Expense"),
                "amount": safe_amount(item),
                "description": item.get("description", "Untitled"),
                "category": item.get("category", "General"),
                "date": datetime.now().strftime("%d-%m-%Y %I:%M %p"),
            }
        )
        self.save_data()
        self.refresh_active_page()
        self.show_toast("Transaction repeated with today's timestamp.", "info")

    def _delete_transaction(self, item):
        if not messagebox.askyesno(
            "Delete Transaction",
            f"Delete '{item.get('description', 'this transaction')}' ({format_pkr(safe_amount(item))})?",
        ):
            return
        if item in self.transactions:
            self.transactions.remove(item)
            self.save_data()
            self.refresh_active_page()
            self.show_toast("Transaction deleted.", "info")

    def _center_dialog(self, dialog, width, height):
        self.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() - width) // 2
        y = self.winfo_y() + (self.winfo_height() - height) // 2
        dialog.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")

    def open_quick_add_dialog(self):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Quick Add Transaction")
        dialog.resizable(False, False)
        dialog.configure(fg_color=THEME["bg_app"])
        dialog.transient(self)
        dialog.grab_set()
        self._center_dialog(dialog, 440, 460)

        card = ctk.CTkFrame(
            dialog,
            fg_color=THEME["bg_card"],
            corner_radius=16,
            border_width=1,
            border_color=THEME["border"],
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        ctk.CTkLabel(
            card,
            text="New Transaction",
            font=font(18, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=22, pady=(20, 4))
        ctk.CTkLabel(
            card,
            text="Add an income or expense entry to your ledger.",
            font=font(11),
            text_color=THEME["text_secondary"],
        ).pack(anchor="w", padx=22, pady=(0, 14))

        type_seg = ctk.CTkSegmentedButton(
            card,
            values=["Expense", "Income"],
            height=36,
            font=font(12, "bold"),
            fg_color=THEME["bg_elevated"],
            selected_color=THEME["accent"],
            selected_hover_color=THEME["accent_hover"],
            unselected_color=THEME["bg_elevated"],
            text_color=THEME["text_primary"],
        )
        type_seg.set("Expense")
        type_seg.pack(fill="x", padx=22, pady=(0, 12))

        amt_entry = ctk.CTkEntry(
            card,
            placeholder_text="Amount (PKR)",
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        amt_entry.pack(fill="x", padx=22, pady=6)

        desc_entry = ctk.CTkEntry(
            card,
            placeholder_text="Description",
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        desc_entry.pack(fill="x", padx=22, pady=6)

        cat_menu = ctk.CTkOptionMenu(
            card,
            values=EXPENSE_CATEGORIES,
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            button_color=THEME["btn_muted"],
            button_hover_color=THEME["btn_muted_hover"],
            dropdown_fg_color=THEME["bg_card"],
            dropdown_hover_color=THEME["bg_elevated"],
            dropdown_text_color=THEME["text_primary"],
            text_color=THEME["text_primary"],
        )
        cat_menu.set("General")
        cat_menu.pack(fill="x", padx=22, pady=6)

        def on_type_change(val):
            cats = INCOME_CATEGORIES if val == "Income" else EXPENSE_CATEGORIES
            cat_menu.configure(values=cats)
            cat_menu.set("Salary" if val == "Income" else "General")

        type_seg.configure(command=on_type_change)

        date_entry = ctk.CTkEntry(
            card,
            placeholder_text="Date (DD-MM-YYYY)",
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        date_entry.insert(0, datetime.now().strftime("%d-%m-%Y"))
        date_entry.pack(fill="x", padx=22, pady=6)

        def save_new():
            ok = self._handle_add_transaction(
                tx_type=type_seg.get(),
                amount_str=amt_entry.get(),
                description=desc_entry.get(),
                category=cat_menu.get(),
                date_str=date_entry.get(),
            )
            if ok:
                dialog.destroy()

        for w in (amt_entry, desc_entry, date_entry):
            w.bind("<Return>", lambda _e: save_new())

        ctk.CTkButton(
            card,
            text="Save Transaction",
            height=42,
            corner_radius=9,
            font=font(13, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#042F2E",
            command=save_new,
        ).pack(fill="x", padx=22, pady=(16, 18))

        amt_entry.focus()

    def open_edit_dialog(self, item):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Edit Transaction")
        dialog.resizable(False, False)
        dialog.configure(fg_color=THEME["bg_app"])
        dialog.transient(self)
        dialog.grab_set()
        self._center_dialog(dialog, 440, 465)

        card = ctk.CTkFrame(
            dialog,
            fg_color=THEME["bg_card"],
            corner_radius=16,
            border_width=1,
            border_color=THEME["border"],
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        ctk.CTkLabel(
            card,
            text="Edit Transaction",
            font=font(18, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=22, pady=(20, 12))

        type_seg = ctk.CTkSegmentedButton(
            card,
            values=["Expense", "Income"],
            height=36,
            font=font(12, "bold"),
            fg_color=THEME["bg_elevated"],
            selected_color=THEME["accent"],
            selected_hover_color=THEME["accent_hover"],
            unselected_color=THEME["bg_elevated"],
            text_color=THEME["text_primary"],
        )
        type_seg.set(item.get("type", "Expense"))
        type_seg.pack(fill="x", padx=22, pady=(0, 12))

        amt_entry = ctk.CTkEntry(
            card,
            placeholder_text="Amount",
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        amt_entry.insert(0, str(safe_amount(item)))
        amt_entry.pack(fill="x", padx=22, pady=6)

        desc_entry = ctk.CTkEntry(
            card,
            placeholder_text="Description",
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        desc_entry.insert(0, item.get("description", ""))
        desc_entry.pack(fill="x", padx=22, pady=6)

        cat_menu = ctk.CTkOptionMenu(
            card,
            values=ALL_CATEGORIES,
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            button_color=THEME["btn_muted"],
            button_hover_color=THEME["btn_muted_hover"],
            dropdown_fg_color=THEME["bg_card"],
            dropdown_hover_color=THEME["bg_elevated"],
            dropdown_text_color=THEME["text_primary"],
            text_color=THEME["text_primary"],
        )
        cat_val = item.get("category", "General")
        if cat_val not in ALL_CATEGORIES:
            cat_menu.configure(values=ALL_CATEGORIES + [cat_val])
        cat_menu.set(cat_val)
        cat_menu.pack(fill="x", padx=22, pady=6)

        date_entry = ctk.CTkEntry(
            card,
            placeholder_text="DD-MM-YYYY HH:MM AM/PM",
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        date_entry.insert(0, item.get("date", ""))
        date_entry.pack(fill="x", padx=22, pady=6)

        def save_edit():
            try:
                new_amt = float(amt_entry.get().strip().replace(",", ""))
            except ValueError:
                messagebox.showerror("Invalid Amount", "Please enter a valid number.", parent=dialog)
                return
            if new_amt <= 0:
                messagebox.showerror("Invalid Amount", "Amount must be greater than zero.", parent=dialog)
                return

            new_desc = desc_entry.get().strip()
            if not new_desc:
                messagebox.showerror("Missing Description", "Description cannot be empty.", parent=dialog)
                return

            parsed_date = self._parse_user_date(date_entry.get())
            if not parsed_date:
                messagebox.showerror(
                    "Invalid Date",
                    "Use DD-MM-YYYY or DD-MM-YYYY HH:MM AM/PM.",
                    parent=dialog,
                )
                return

            item["type"] = type_seg.get()
            item["amount"] = round(new_amt, 2)
            item["description"] = new_desc
            item["category"] = cat_menu.get()
            item["date"] = parsed_date

            self.save_data()
            dialog.destroy()
            self.refresh_active_page()
            self.show_toast("Transaction updated.", "success")

        for w in (amt_entry, desc_entry, date_entry):
            w.bind("<Return>", lambda _e: save_edit())

        ctk.CTkButton(
            card,
            text="Save Changes",
            height=42,
            corner_radius=9,
            font=font(13, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#042F2E",
            command=save_edit,
        ).pack(fill="x", padx=22, pady=(16, 18))

    def open_budget_dialog(self, category=None):
        dialog = ctk.CTkToplevel(self)
        dialog.title("Configure Budget")
        dialog.resizable(False, False)
        dialog.configure(fg_color=THEME["bg_app"])
        dialog.transient(self)
        dialog.grab_set()
        self._center_dialog(dialog, 400, 300 if category is None else 340)

        card = ctk.CTkFrame(
            dialog,
            fg_color=THEME["bg_card"],
            corner_radius=16,
            border_width=1,
            border_color=THEME["border"],
        )
        card.pack(fill="both", expand=True, padx=18, pady=18)

        is_overall = category is None
        ctk.CTkLabel(
            card,
            text="Overall Monthly Budget" if is_overall else "Category Monthly Limit",
            font=font(17, "bold"),
            text_color=THEME["text_primary"],
        ).pack(anchor="w", padx=22, pady=(20, 4))

        ctk.CTkLabel(
            card,
            text="Enter 0 to remove the budget limit.",
            font=font(11),
            text_color=THEME["text_muted"],
        ).pack(anchor="w", padx=22, pady=(0, 14))

        cat_menu = None
        if not is_overall:
            cat_menu = ctk.CTkOptionMenu(
                card,
                values=EXPENSE_CATEGORIES,
                height=38,
                corner_radius=8,
                font=font(12),
                fg_color=THEME["bg_elevated"],
                button_color=THEME["btn_muted"],
                button_hover_color=THEME["btn_muted_hover"],
                dropdown_fg_color=THEME["bg_card"],
                dropdown_hover_color=THEME["bg_elevated"],
                dropdown_text_color=THEME["text_primary"],
                text_color=THEME["text_primary"],
            )
            cat_menu.set(category)
            cat_menu.pack(fill="x", padx=22, pady=(0, 10))

        limit_entry = ctk.CTkEntry(
            card,
            placeholder_text="Monthly Limit (PKR)",
            height=40,
            corner_radius=8,
            font=font(12),
            fg_color=THEME["bg_elevated"],
            border_width=1,
            border_color=THEME["border_strong"],
            text_color=THEME["text_primary"],
        )
        existing = (
            self.budgets.get("monthly_overall", 0.0)
            if is_overall
            else self.budgets.get("categories", {}).get(category, 0.0)
        )
        if existing > 0:
            limit_entry.insert(0, str(existing))
        limit_entry.pack(fill="x", padx=22, pady=(0, 14))

        if cat_menu is not None:
            def on_cat_switch(val):
                limit_entry.delete(0, "end")
                cur = self.budgets.get("categories", {}).get(val, 0.0)
                if cur > 0:
                    limit_entry.insert(0, str(cur))

            cat_menu.configure(command=on_cat_switch)

        def save_budget():
            try:
                val = float(limit_entry.get().strip().replace(",", "") or "0")
            except ValueError:
                messagebox.showerror("Invalid Amount", "Enter a valid numeric limit.", parent=dialog)
                return
            if val < 0:
                messagebox.showerror("Invalid Amount", "Limit cannot be negative.", parent=dialog)
                return

            if is_overall:
                self.budgets["monthly_overall"] = round(val, 2)
            else:
                target_cat = cat_menu.get()
                if val == 0:
                    self.budgets["categories"].pop(target_cat, None)
                else:
                    self.budgets["categories"][target_cat] = round(val, 2)

            self.save_budgets()
            dialog.destroy()
            self.refresh_active_page()
            self.show_toast("Budget settings saved.", "success")

        limit_entry.bind("<Return>", lambda _e: save_budget())
        limit_entry.focus()

        ctk.CTkButton(
            card,
            text="Save Budget",
            height=40,
            corner_radius=8,
            font=font(13, "bold"),
            fg_color=THEME["accent"],
            hover_color=THEME["accent_hover"],
            text_color="#042F2E",
            command=save_budget,
        ).pack(fill="x", padx=22, pady=(4, 18))

    # ---------------- EXPORTS ----------------

    def export_csv(self, items):
        if not items:
            self.show_toast("No transactions to export.", "error")
            return

        path = filedialog.asksaveasfilename(
            title="Export Transactions to CSV",
            defaultextension=".csv",
            initialfile=f"fintrack_export_{datetime.now().strftime('%Y%m%d')}.csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not path:
            return

        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(["Date", "Type", "Category", "Description", "Amount (PKR)"])
                for item in items:
                    writer.writerow(
                        [
                            item.get("date", ""),
                            item.get("type", ""),
                            item.get("category", ""),
                            item.get("description", ""),
                            f"{safe_amount(item):.2f}",
                        ]
                    )
            self.show_toast(f"Exported {len(items)} record(s) to CSV.", "success")
        except OSError as err:
            messagebox.showerror("Export Error", f"Could not write CSV:\n{err}")

    def _export_text_report(self, title, items):
        if not items:
            self.show_toast("No transactions in this period to export.", "error")
            return

        path = filedialog.asksaveasfilename(
            title="Export Statement Summary",
            defaultextension=".txt",
            initialfile=f"fintrack_statement_{datetime.now().strftime('%Y%m%d')}.txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
        )
        if not path:
            return

        inc, exp, net = calculate_totals(items)
        rate = ((inc - exp) / inc * 100) if inc > 0 else 0.0

        exp_by_cat = {}
        for item in items:
            if item.get("type") == "Expense":
                c = item.get("category", "General")
                exp_by_cat[c] = exp_by_cat.get(c, 0.0) + safe_amount(item)

        lines = [
            "====================================================",
            f"  FINTRACK PRO  |  {title.upper()}",
            f"  Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
            "====================================================",
            f"  Total Income   : {format_pkr(inc)}",
            f"  Total Expenses : {format_pkr(exp)}",
            f"  Net Cashflow   : {format_pkr(net, signed=True)}",
            f"  Savings Ratio  : {rate:.1f}%",
            f"  Transactions   : {len(items)}",
            "",
            "  EXPENSE BREAKDOWN BY CATEGORY",
            "----------------------------------------------------",
        ]
        if exp_by_cat:
            for cat, amt in sorted(exp_by_cat.items(), key=lambda x: x[1], reverse=True):
                share = (amt / exp * 100) if exp > 0 else 0.0
                lines.append(f"  {cat:<18} {format_pkr(amt):>18}  ({share:5.1f}%)")
        else:
            lines.append("  No expense entries recorded.")

        lines.extend(["", "===================================================="])

        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            self.show_toast("Statement summary exported.", "success")
        except OSError as err:
            messagebox.showerror("Export Error", f"Could not write report:\n{err}")


if __name__ == "__main__":
    app = ExpenseTrackerApp()
    app.mainloop()
