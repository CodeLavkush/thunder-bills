import sys
import os

# Make sure we can import from the main workspace
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database

def run_tests():
    print("Initializing test database...")
    # Delete database if exists to start fresh
    if os.path.exists(database.DB_FILE):
        os.remove(database.DB_FILE)
        
    database.init_db()
    
    # Check tables
    conn = database.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"Tables found: {tables}")
    assert "bills" in tables, "bills table missing"
    assert "customers" in tables, "customers table missing"
    conn.close()
    
    # Get initial counts (due to auto-seeding)
    initial_custs = database.get_unique_customers()
    initial_cust_count = len(initial_custs)
    print(f"Initial unique customers count: {initial_cust_count}")
    
    # Test 1: Register Customer (No bills yet)
    print("\nTest 1: Registering a customer with no bills...")
    cust_id = database.register_customer("Test User", "1111111111", 9999)
    print(f"Customer registered with row ID: {cust_id}")
    
    # Verify they show up in unique customers list with 0 bills
    unique_custs = database.get_unique_customers()
    print(f"Unique customers count: {len(unique_custs)}")
    assert len(unique_custs) == initial_cust_count + 1, "Should have registered one more customer"
    
    test_cust = next(c for c in unique_custs if c['bill_no'] == 9999)
    assert test_cust['name'] == "Test User"
    assert test_cust['total_bills'] == 0, "Registered customer should have 0 bills"
    assert test_cust['total_amount'] == 0, "Registered customer should have 0 billed amount"
    assert test_cust['latest_due_date'] is None, "Latest due date should be None"

    # Test 2: Add first bill to this customer account
    print("\nTest 2: Adding first bill to Test User (9999)...")
    b1_id = database.add_bill("Test User", "1111111111", 9999, "2026-05-01", "2026-05-15", 1500, "Paid")
    print(f"Added bill ID: {b1_id}")
    
    # Verify they now have 1 bill
    unique_custs = database.get_unique_customers()
    test_cust = next(c for c in unique_custs if c['bill_no'] == 9999)
    print(f"Customer 9999 state: {test_cust}")
    assert test_cust['total_bills'] == 1
    assert test_cust['total_amount'] == 1500
    assert test_cust['latest_due_date'] == "2026-05-15"
    
    # Test 3: Add second bill to the same customer account
    print("\nTest 3: Adding second bill (next month) to Test User (9999)...")
    b2_id = database.add_bill("Test User", "1111111111", 9999, "2026-06-01", "2026-06-15", 1800, "Unpaid")
    print(f"Added bill ID: {b2_id}")
    
    # Verify they have 2 bills, combined amount, and latest due date
    unique_custs = database.get_unique_customers()
    test_cust = next(c for c in unique_custs if c['bill_no'] == 9999)
    print(f"Customer 9999 state: {test_cust}")
    assert test_cust['total_bills'] == 2
    assert test_cust['total_amount'] == 3300
    assert test_cust['latest_due_date'] == "2026-06-15"
    
    # Test 4: Update customer profile details (cascade update)
    print("\nTest 4: Updating customer profile details...")
    database.update_customer_profile(9999, "Test User (Updated)", "2222222222", 9999)
    
    # Verify all records are updated
    unique_custs = database.get_unique_customers()
    test_cust = next(c for c in unique_custs if c['bill_no'] == 9999)
    print(f"Updated Customer details: {test_cust}")
    assert test_cust['name'] == "Test User (Updated)"
    assert test_cust['phone'] == "2222222222"
    
    all_bills = database.get_all_bills()
    test_bills = [b for b in all_bills if b['bill_no'] == 9999]
    print(f"All bills for updated customer: {test_bills}")
    assert len(test_bills) == 2
    for b in test_bills:
        assert b['name'] == "Test User (Updated)"
        assert b['phone'] == "2222222222"

    # Test 5: Delete one of the bills
    print("\nTest 5: Deleting second bill...")
    database.delete_bill(b2_id)
    
    unique_custs = database.get_unique_customers()
    test_cust = next(c for c in unique_custs if c['bill_no'] == 9999)
    print(f"Customer 9999 state after deleting one bill: {test_cust}")
    assert test_cust['total_bills'] == 1
    assert test_cust['total_amount'] == 1500
    assert test_cust['latest_due_date'] == "2026-05-15"
    
    print("\nAll database flow tests passed successfully!")

if __name__ == "__main__":
    run_tests()
