import sqlite3
import os
from datetime import datetime

DB_FILE = "thunder_bills.db"

def get_connection():
    """Establish a connection to the SQLite database and enable foreign keys."""
    conn = sqlite3.connect(DB_FILE)
    # Enable foreign key support (disabled by default in SQLite)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize the database schema and seed mock data if empty."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Create bills table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bills (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        start_date TEXT NOT NULL,
        due_date TEXT NOT NULL,
        amount INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'Unpaid' CHECK (status IN ('Paid', 'Unpaid'))
    )
    """)
    
    # Create customers table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        bill_no INTEGER NOT NULL,
        bill_id INTEGER, -- Nullable to allow registration without bills
        FOREIGN KEY (bill_id) REFERENCES bills (id) ON DELETE CASCADE
    )
    """)
    conn.commit()
    conn.close()

def register_customer(name, phone, bill_no):
    """Register a new customer account with no bills initially."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Check if bill_no already exists
        cursor.execute("SELECT COUNT(*) FROM customers WHERE bill_no = ?", (int(bill_no),))
        if cursor.fetchone()[0] > 0:
            raise ValueError(f"Account number {bill_no} is already registered.")
            
        cursor.execute(
            "INSERT INTO customers (name, phone, bill_no, bill_id) VALUES (?, ?, ?, NULL)",
            (name.strip(), phone.strip(), int(bill_no))
        )
        conn.commit()
        return cursor.lastrowid
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_customer_profile(old_bill_no, new_name, new_phone, new_bill_no):
    """Update name, phone, and account number for a customer across all their records."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Check if new_bill_no already exists (if changing bill_no)
        if int(old_bill_no) != int(new_bill_no):
            cursor.execute("SELECT COUNT(*) FROM customers WHERE bill_no = ?", (int(new_bill_no),))
            if cursor.fetchone()[0] > 0:
                raise ValueError(f"Account number {new_bill_no} is already in use.")
                
        cursor.execute(
            "UPDATE customers SET name = ?, phone = ?, bill_no = ? WHERE bill_no = ?",
            (new_name.strip(), new_phone.strip(), int(new_bill_no), int(old_bill_no))
        )
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def add_bill(name, phone, bill_no, start_date, due_date, amount, status='Unpaid'):
    """Record a new bill and link it to the customer (registering customer if they don't exist)."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Insert bill record
        cursor.execute(
            "INSERT INTO bills (start_date, due_date, amount, status) VALUES (?, ?, ?, ?)",
            (start_date, due_date, amount, status)
        )
        bill_id = cursor.lastrowid
        
        # Check if customer already exists (by bill_no)
        cursor.execute("SELECT id, name, phone, bill_id FROM customers WHERE bill_no = ?", (int(bill_no),))
        rows = cursor.fetchall()
        
        # Find if there is a row with bill_id IS NULL
        null_row = next((row for row in rows if row['bill_id'] is None), None)
        
        if null_row:
            # Update the existing row (meaning we fill the blank bill slot for registered customer)
            cursor.execute(
                "UPDATE customers SET name = ?, phone = ?, bill_id = ? WHERE id = ?",
                (name.strip(), phone.strip(), bill_id, null_row['id'])
            )
        else:
            # Insert a new customer row pointing to the new bill
            cursor.execute(
                "INSERT INTO customers (name, phone, bill_no, bill_id) VALUES (?, ?, ?, ?)",
                (name.strip(), phone.strip(), int(bill_no), bill_id)
            )
            
        conn.commit()
        return bill_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def update_bill(bill_id, name, phone, bill_no, start_date, due_date, amount, status):
    """Update an existing bill and its associated customer details."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        # Get original bill_no for cascade update if bill_no changes
        cursor.execute("SELECT bill_no FROM customers WHERE bill_id = ?", (bill_id,))
        orig_row = cursor.fetchone()
        orig_bill_no = orig_row[0] if orig_row else None
        
        # Update bills table
        cursor.execute(
            "UPDATE bills SET start_date = ?, due_date = ?, amount = ?, status = ? WHERE id = ?",
            (start_date, due_date, amount, status, bill_id)
        )
        
        # Update customers table for this specific bill_id
        cursor.execute(
            "UPDATE customers SET name = ?, phone = ?, bill_no = ? WHERE bill_id = ?",
            (name.strip(), phone.strip(), int(bill_no), bill_id)
        )
        
        # Cascade update name/phone for all rows sharing the same bill_no
        cursor.execute(
            "UPDATE customers SET name = ?, phone = ? WHERE bill_no = ?",
            (name.strip(), phone.strip(), int(bill_no))
        )
        
        # If the bill_no was changed, update all other rows of the old bill_no as well
        if orig_bill_no and orig_bill_no != int(bill_no):
            cursor.execute(
                "UPDATE customers SET bill_no = ?, name = ?, phone = ? WHERE bill_no = ?",
                (int(bill_no), name.strip(), phone.strip(), orig_bill_no)
            )
            
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def delete_bill(bill_id):
    """Delete a bill. The associated customer row will cascade delete."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM bills WHERE id = ?", (bill_id,))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()

def get_all_bills(search_query=None, filter_status=None, sort_by=None):
    """Retrieve all bill records with optional filtering and sorting."""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT 
            b.id as bill_id, 
            c.id as customer_id, 
            c.name, 
            c.phone, 
            c.bill_no, 
            b.start_date, 
            b.due_date, 
            b.amount, 
            b.status 
        FROM bills b 
        JOIN customers c ON c.bill_id = b.id
    """
    params = []
    conditions = []
    
    # 1. Search Query Filter
    if search_query and search_query.strip():
        conditions.append("(c.name LIKE ? OR c.phone LIKE ? OR CAST(c.bill_no AS TEXT) LIKE ?)")
        search_val = f"%{search_query.strip()}%"
        params.extend([search_val, search_val, search_val])
        
    # 2. Status Filter
    current_date = datetime.now().strftime("%Y-%m-%d")
    if filter_status:
        if filter_status == "Paid":
            conditions.append("b.status = 'Paid'")
        elif filter_status == "Unpaid":
            conditions.append("b.status = 'Unpaid' AND b.due_date >= ?")
            params.append(current_date)
        elif filter_status == "Overdue":
            conditions.append("b.status = 'Unpaid' AND b.due_date < ?")
            params.append(current_date)
            
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
        
    # 3. Sorting
    if sort_by == "Due Date (Newest)":
        query += " ORDER BY b.due_date DESC, b.id DESC"
    elif sort_by == "Due Date (Oldest)":
        query += " ORDER BY b.due_date ASC, b.id ASC"
    elif sort_by == "Amount (High-Low)":
        query += " ORDER BY b.amount DESC"
    elif sort_by == "Amount (Low-High)":
        query += " ORDER BY b.amount ASC"
    elif sort_by == "Customer Name":
        query += " ORDER BY c.name COLLATE NOCASE ASC"
    else:
        # Default order: latest bills first
        query += " ORDER BY b.id DESC"
        
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_unique_customers(search_query=None):
    """Retrieve summarized customer details (grouped by bill_no)."""
    conn = get_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT 
            c.name, 
            c.phone, 
            c.bill_no, 
            SUM(CASE WHEN b.id IS NOT NULL THEN 1 ELSE 0 END) as total_bills, 
            COALESCE(SUM(b.amount), 0) as total_amount, 
            MAX(b.due_date) as latest_due_date
        FROM customers c 
        LEFT JOIN bills b ON c.bill_id = b.id 
    """
    params = []
    
    if search_query and search_query.strip():
        query += " WHERE (c.name LIKE ? OR c.phone LIKE ? OR CAST(c.bill_no AS TEXT) LIKE ?)"
        search_val = f"%{search_query.strip()}%"
        params.extend([search_val, search_val, search_val])
        
    query += " GROUP BY c.bill_no ORDER BY c.name COLLATE NOCASE ASC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_customer_by_bill_no(bill_no):
    """Fetch the latest name/phone for a specific bill_no (account number) to auto-fill forms."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT name, phone FROM customers WHERE bill_no = ? ORDER BY id DESC LIMIT 1",
            (int(bill_no),)
        )
        row = cursor.fetchone()
        return dict(row) if row else None
    except ValueError:
        return None
    finally:
        conn.close()

def get_dashboard_stats():
    """Retrieve statistical summary for the dashboard cards."""
    conn = get_connection()
    cursor = conn.cursor()
    current_date = datetime.now().strftime("%Y-%m-%d")
    
    stats = {}
    
    # 1. Total Bills
    cursor.execute("SELECT COUNT(*) FROM bills")
    stats['total_bills'] = cursor.fetchone()[0] or 0
    
    # 2. Total Billed Amount
    cursor.execute("SELECT SUM(amount) FROM bills")
    stats['total_amount'] = cursor.fetchone()[0] or 0
    
    # 3. Average Bill Amount
    cursor.execute("SELECT AVG(amount) FROM bills")
    stats['avg_amount'] = round(cursor.fetchone()[0] or 0, 2)
    
    # 4. Overdue Count (Unpaid and due_date in the past)
    cursor.execute("SELECT COUNT(*) FROM bills WHERE status = 'Unpaid' AND due_date < ?", (current_date,))
    stats['overdue_bills'] = cursor.fetchone()[0] or 0
    
    # 5. Paid vs Unpaid counts & amounts
    cursor.execute("SELECT COUNT(*), SUM(amount) FROM bills WHERE status = 'Paid'")
    row_paid = cursor.fetchone()
    stats['paid_count'] = row_paid[0] or 0
    stats['paid_amount'] = row_paid[1] or 0
    
    cursor.execute("SELECT COUNT(*), SUM(amount) FROM bills WHERE status = 'Unpaid'")
    row_unpaid = cursor.fetchone()
    stats['unpaid_count'] = row_unpaid[0] or 0
    stats['unpaid_amount'] = row_unpaid[1] or 0
    
    conn.close()
    return stats

def get_monthly_billing_data():
    """Retrieve monthly total billing for the trend chart."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # We group by the first 7 chars of start_date (YYYY-MM)
    query = """
        SELECT 
            SUBSTR(start_date, 1, 7) as month_label, 
            SUM(amount) as total_amount 
        FROM bills 
        GROUP BY month_label 
        ORDER BY month_label ASC 
        LIMIT 12
    """
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    
    # Format months for chart presentation (e.g. "2026-06" to "Jun 2026")
    formatted_data = []
    for row in rows:
        label = row['month_label']
        try:
            date_obj = datetime.strptime(label, "%Y-%m")
            nice_label = date_obj.strftime("%b %Y")
        except ValueError:
            nice_label = label
        formatted_data.append({
            'label': nice_label,
            'amount': row['total_amount']
        })
        
    return formatted_data

def update_bill_status(bill_id, status):
    """Directly update a bill's payment status."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE bills SET status = ? WHERE id = ?", (status, bill_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()
