# FinTrack Pro — Personal Finance Suite

A modern, dark-themed desktop **Personal Finance & Expense Tracker** built with **Python**, **CustomTkinter**, and **Matplotlib**. Designed with an Obsidian & Electric Teal FinTech interface for tracking income, expenses, budgets, and monthly cashflow analytics locally.

---

## Features

- **Interactive Dashboard**:
  - Real-time KPI cards for **Total Income**, **Total Expenses**, **Net Balance**, and **Savings Rate**.
  - **6-Month Cashflow Bar Chart** comparing Income, Expenses, and Net cashflow.
  - **Expense Breakdown Donut Chart** showing category-wise spending share.
  - Live **Monthly Budget Health** progress bar and **Recent Transactions** feed.
- **Dedicated Income & Expense Managers**:
  - Type-specific KPIs (Total, This Month, Top Category, Average Entry).
  - Tailored categories (`Salary`, `Freelance`, `Business`, `Investment`, `Bonus`, `Gift` for Income; `Food`, `Transport`, `Shopping`, `Bills`, `Education`, `Health`, `Entertainment`, `Housing` for Expenses).
  - Category distribution chart and progress bars.
- **Full Transaction Ledger (`Records`)**:
  - Live instant search across description, category, and amount.
  - Filter by **Type**, **Category**, and **Month**, plus sorting (`Newest First`, `Oldest First`, `Amount: High to Low`, `Amount: Low to High`).
  - Filtered totals summary (count, income, expenses, net).
  - **Add**, **Edit** (including date & time), **Repeat**, **Delete**, and **Export Filtered CSV**.
- **Monthly Reports & Exports**:
  - Period selector (`All Months` or any `YYYY-MM`).
  - Category summary table (transaction count, total spent, % share) and highest expenses list.
  - Export formatted `.txt` financial statements or `.csv` spreadsheets.
- **Budget Planner**:
  - Set an **Overall Monthly Budget** and per-category monthly spending caps.
  - Color-coded progress bars (Emerald `< 75%`, Amber `75–99%`, Coral Red `>= 100%`) saved automatically to `budgets.json`.

---

## Project Structure

```text
expense tracker/
├── expense_tracker_gui_final.py   # Main FinTrack Pro GUI application
├── transactions.json              # Local JSON transaction storage (sample data included)
├── gui_expense_tracker.py         # Earlier GUI prototype (v2.0)
├── expense_tracker.py             # Original CLI version (v1.0)
└── README.md                      # Project documentation
```

> `budgets.json` is automatically created in the project directory when you configure monthly budget limits.

---

## Tech Stack

- **Language:** Python 3.8+
- **GUI Framework:** CustomTkinter
- **Charts & Visualization:** Matplotlib (`FigureCanvasTkAgg`)
- **Data Storage:** Local JSON (`transactions.json`, `budgets.json`) & CSV/TXT exports

---

## Getting Started

### 1. Clone the Repository
```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd "<your-repo-name>"
```

### 2. Install Dependencies
```bash
pip install customtkinter matplotlib
```

### 3. Run the Application
```bash
python expense_tracker_gui_final.py
```

---

## Screenshots

> Add your app screenshots in a `screenshots/` folder and link them here:
>
> ```markdown
> ![Dashboard](screenshots/dashboard.png)
> ![Records](screenshots/records.png)
> ![Monthly Reports](screenshots/reports.png)
> ```

---

## License

This project is open-source and available under the [MIT License](LICENSE).
