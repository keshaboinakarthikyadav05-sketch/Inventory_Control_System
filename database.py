import sqlite3
import os
import hashlib
from datetime import datetime, timedelta
import random

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inventory.db")

def create_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    conn = create_connection()
    cursor = conn.cursor()
    
    # Users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            password_hash TEXT,
            role TEXT DEFAULT 'Admin'
        )
    """)
    
    # Items table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            category TEXT,
            quantity INTEGER,
            price REAL,
            threshold INTEGER,
            sku TEXT,
            description TEXT
        )
    """)
    
    # Check if sku/description exist in items for legacy schemas
    cursor.execute("PRAGMA table_info(items)")
    columns = [col["name"] for col in cursor.fetchall()]
    if "sku" not in columns:
        cursor.execute("ALTER TABLE items ADD COLUMN sku TEXT")
    if "description" not in columns:
        cursor.execute("ALTER TABLE items ADD COLUMN description TEXT")
        
    # Transactions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER,
            quantity_sold INTEGER,
            timestamp TEXT,
            user_id INTEGER,
            total_price REAL,
            payment_method TEXT DEFAULT 'Card',
            receipt_id TEXT,
            customer_name TEXT,
            FOREIGN KEY(item_id) REFERENCES items(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)
    
    # Check if extra fields exist in transactions
    cursor.execute("PRAGMA table_info(transactions)")
    txn_cols = [col["name"] for col in cursor.fetchall()]
    if "total_price" not in txn_cols:
        cursor.execute("ALTER TABLE transactions ADD COLUMN total_price REAL")
    if "payment_method" not in txn_cols:
        cursor.execute("ALTER TABLE transactions ADD COLUMN payment_method TEXT DEFAULT 'Card'")
    if "receipt_id" not in txn_cols:
        cursor.execute("ALTER TABLE transactions ADD COLUMN receipt_id TEXT")
    if "customer_name" not in txn_cols:
        cursor.execute("ALTER TABLE transactions ADD COLUMN customer_name TEXT")

    # Default Admin User
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    if not cursor.fetchone():
        pwd_hash = hashlib.sha256("admin123".encode()).hexdigest()
        cursor.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            ("admin", pwd_hash, "Admin")
        )

    conn.commit()
    conn.close()
    print("Database and tables initialized successfully!")

def seed_demo_data(force=False):
    """Seed rich demo data if inventory is sparse or force=True."""
    conn = create_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as count FROM items")
    item_count = cursor.fetchone()["count"]
    
    if item_count > 4 and not force:
        conn.close()
        return "Database already has sufficient data."
        
    if force:
        cursor.execute("DELETE FROM transactions")
        cursor.execute("DELETE FROM items")
        
    demo_items = [
        ("Espresso Roast Coffee Beans (1kg)", "Beverages", 45, 24.99, 15, "SKU-BEV-001", "Artisan whole bean dark roast"),
        ("Organic Matcha Green Tea Powder", "Beverages", 12, 18.50, 15, "SKU-BEV-002", "Ceremonial grade pure Japanese matcha"),
        ("Noise-Cancelling Wireless Headphones", "Electronics", 28, 149.99, 10, "SKU-ELE-101", "High fidelity Bluetooth ANC over-ear headphones"),
        ("Ergonomic Mechanical Keyboard RGB", "Electronics", 8, 89.99, 10, "SKU-ELE-102", "Hot-swappable tactile mechanical keyboard"),
        ("Ultra-Fast 65W GaN USB-C Charger", "Electronics", 5, 34.99, 12, "SKU-ELE-103", "Compact triple port high speed fast wall adapter"),
        ("Artisan Sourdough Loaf", "Bakery & Food", 18, 6.50, 10, "SKU-BAK-201", "Slow fermented naturally leavened bread"),
        ("Organic Extra Virgin Olive Oil (750ml)", "Bakery & Food", 32, 16.75, 12, "SKU-BAK-202", "Cold pressed single-origin Mediterranean olive oil"),
        ("Aromatherapy Lavender Body Lotion", "Health & Wellness", 4, 14.50, 8, "SKU-HLT-301", "Calming botanical lavender extract hydrating lotion"),
        ("Vitamin C Glow Serum (30ml)", "Health & Wellness", 2, 28.00, 6, "SKU-HLT-302", "Brightening anti-aging facial antioxidant serum"),
        ("Bamboo Charcoal Air Purifier Bag", "Home & Living", 50, 11.99, 15, "SKU-HOM-401", "Natural odor absorbing activated bamboo charcoal"),
        ("Minimalist Stainless Steel Water Bottle", "Home & Living", 38, 22.00, 10, "SKU-HOM-402", "Double-wall vacuum insulated 24-hr cold flask"),
        ("Premium Cotton Crewneck T-Shirt", "Apparel", 65, 29.50, 20, "SKU-APP-501", "100% combed ringspun heavy cotton tee"),
    ]
    
    for item in demo_items:
        cursor.execute("""
            INSERT INTO items (name, category, quantity, price, threshold, sku, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, item)
        
    conn.commit()
    
    # Generate realistic historical transactions over the past 14 days
    cursor.execute("SELECT id, price FROM items")
    created_items = cursor.fetchall()
    
    payment_modes = ["Card", "Cash", "UPI / QR", "Apple Pay", "Online Transfer"]
    customer_names = ["Alex Turner", "Sophia Chen", "Liam Miller", "Emma Watson", "Noah Davis", "Olivia Brown", "Ethan Hunt", "Lucas Taylor"]
    
    now = datetime.now()
    for day_offset in range(14, -1, -1):
        # 3 to 8 sales per day
        num_sales = random.randint(3, 8)
        day_date = now - timedelta(days=day_offset, hours=random.randint(1, 10), minutes=random.randint(5, 55))
        
        for _ in range(num_sales):
            selected_item = random.choice(created_items)
            qty = random.randint(1, 4)
            total = round(qty * selected_item["price"], 2)
            rcpt_id = f"REC-{day_date.strftime('%y%m%d')}-{random.randint(1000, 9999)}"
            
            cursor.execute("""
                INSERT INTO transactions (item_id, quantity_sold, timestamp, user_id, total_price, payment_method, receipt_id, customer_name)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                selected_item["id"],
                qty,
                day_date.strftime("%Y-%m-%d %H:%M:%S"),
                1,
                total,
                random.choice(payment_modes),
                rcpt_id,
                random.choice(customer_names)
            ))
            
    conn.commit()
    conn.close()
    return "Demo inventory and sales history seeded successfully!"

if __name__ == "__main__":
    create_tables()
    seed_demo_data(force=False)