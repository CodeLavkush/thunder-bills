# ⚡ Thunder Bills — Electricity Record Keeping System

Thunder Bills is a premium, modern desktop application designed for managing electricity billing records and customer accounts. Built with Python using **CustomTkinter** for a sleek, responsive user interface and **SQLite** for secure, local database management, the application offers utility administrators a fast, offline solution for tracking bill cycles, status, service commissions, and customer details.

---

## 🚀 Key Features

*   **📊 Interactive Dashboard**
    *   **Quick Statistics Cards:** Instantly view total bills, total billed amount, collections from paid bills, and outstanding overdue amounts.
    *   **Data Visualizations:** View monthly billing trends (using Matplotlib bar graphs) and a breakdown of payment statuses (using donut-style pie charts) that dynamically adjust to your light or dark mode theme.
*   **📋 Bills Directory & Records Management**
    *   **Advanced Search & Filter:** Search records by customer name, phone, or account number. Filter by status (Paid, Unpaid, Overdue) and sort by due dates, bill amounts, or alphabetical order.
    *   **Inline Editing:** Update payment status (Paid/Unpaid) directly from the list with automated color-coded badge updates.
    *   **Full CRUD Support:** Quickly record new bills, edit existing records, or delete entries (with confirmation dialogs).
*   **👤 Customer Directory**
    *   **Grouped Accounts:** Track unique customer accounts with summarized details such as total bills recorded, total amount billed, and latest due dates.
    *   **One-Click Billing:** Select any registered customer to quickly generate a new bill, auto-populating their customer profile details.
    *   **Registration Portal:** Register customer accounts without any initial bills to establish records beforehand.
*   **💸 Automated Financial Calculations**
    *   **Service Charge Auto-Calculation:** Automatically calculates service commissions at the standard rate of ₹10 per ₹1000 of the base bill amount.
    *   **Total Amount Resolution:** Computes total collection amount dynamically on form input.
*   **📥 Professional Excel Export**
    *   Generates beautifully styled Excel reports (`.xlsx`) using `openpyxl` with customized headers, cell alignments, currency formatting (`₹`), color-coded status blocks, and auto-adjusted column widths.
*   **🌗 Adaptive Dark/Light Mode UI**
    *   Supports Dark, Light, and System themes with a dynamic sidebar navigation layout.

---

## 🛠️ Technology Stack

*   **Frontend GUI:** [CustomTkinter](https://github.com/tomschimansky/CustomTkinter) (modern styling wrapper on top of Tkinter)
*   **Date Pickers:** [tkcalendar](https://github.com/jerrysprod/tkcalendar)
*   **Database:** SQLite (`sqlite3` with foreign keys enabled)
*   **Plotting & Charts:** [Matplotlib](https://matplotlib.org/) (TkAgg backend integration)
*   **Spreadsheet Generation:** [openpyxl](https://openpyxl.readthedocs.io/)
*   **Executable Packaging:** [PyInstaller](https://pyinstaller.org/)

---

## 🗄️ Database Architecture

The application initializes a local SQLite database file named `thunder_bills.db` in the working directory. It utilizes a two-table relational schema:

### 1. `bills` Table
Holds the financial details of each billing cycle.
```sql
CREATE TABLE IF NOT EXISTS bills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    start_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    amount INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'Unpaid' CHECK (status IN ('Paid', 'Unpaid'))
);
```

### 2. `customers` Table
Holds customer profile details. Each customer row is associated with a bill (via `bill_id`). For customers registered without a bill, `bill_id` remains `NULL`.
```sql
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    bill_no INTEGER NOT NULL,
    bill_id INTEGER,
    FOREIGN KEY (bill_id) REFERENCES bills (id) ON DELETE CASCADE
);
```

> [!NOTE]
> Foreign Key support (`PRAGMA foreign_keys = ON;`) is enabled on connection. A cascade delete constraint ensures that deleting a bill automatically deletes its associated customer row.

---

## 📦 File Structure

*   [main.py](file:///c:/Users/Lavkush/Desktop/coding/full_stack/thunder-bills/main.py) — Contains the CustomTkinter GUI layout, navigation controller, form validation, event handling, charting logic, and Excel exports.
*   [database.py](file:///c:/Users/Lavkush/Desktop/coding/full_stack/thunder-bills/database.py) — Contains database connection functions, schema initialization, database CRUD transactions, and statistics queries.
*   [ThunderBills.spec](file:///c:/Users/Lavkush/Desktop/coding/full_stack/thunder-bills/ThunderBills.spec) — Configuration file for packaging the project into a standalone executable using PyInstaller.
*   [requirements.txt](file:///c:/Users/Lavkush/Desktop/coding/full_stack/thunder-bills/requirements.txt) — Project dependencies file containing version-locked packages.

---

## 🚀 Setup & Installation

### 1. Prerequisites
Ensure you have Python 3.8+ installed on your computer.

### 2. Clone/Extract the Project
Open a terminal (e.g., PowerShell on Windows) in the project root directory.

### 3. Create a Virtual Environment (Recommended)
```bash
python -m venv venv
```
Activate the virtual environment:
*   **Windows (PowerShell):**
    ```powershell
    .\venv\Scripts\Activate.ps1
    ```
*   **Windows (CMD):**
    ```cmd
    .\venv\Scripts\activate.bat
    ```
*   **macOS/Linux:**
    ```bash
    source venv/bin/activate
    ```

### 4. Install Dependencies
Install the required packages from `requirements.txt`:
```bash
pip install -r requirements.txt
```

---

## 🎮 How to Run

Execute the main file using your Python interpreter:
```bash
python main.py
```

---

## 📦 Packaging to Standalone Executable (`.exe`)

You can compile the application into a single executable file using PyInstaller:

1.  Install PyInstaller in your environment:
    ```bash
    pip install pyinstaller
    ```
2.  Run the builder using the provided spec configuration:
    ```bash
    pyinstaller ThunderBills.spec
    ```
3.  Once the build completes successfully, find your standalone executable inside the `dist/` directory.
