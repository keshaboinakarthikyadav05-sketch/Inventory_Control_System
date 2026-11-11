from database import create_connection
import random

def generate_sku(category, name):
    cat_code = (category[:3] if category else "GEN").upper()
    rand_id = random.randint(100, 999)
    return f"SKU-{cat_code}-{rand_id}"

def add_item(name, category, quantity, price, threshold, sku=None, description=None):
    if not sku:
        sku = generate_sku(category, name)
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO items (name, category, quantity, price, threshold, sku, description)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (name.strip(), category.strip(), int(quantity), float(price), int(threshold), sku.strip(), description or "")
    )
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return f"Item added Successfully!! (ID: {new_id})"

def view_all_items():
    """Returns items as tuple rows for backwards compatibility with GUI/CLI."""
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, category, quantity, price, threshold FROM items ORDER BY id DESC")
    items = cursor.fetchall()
    conn.close()
    return [tuple(row) for row in items]

def get_items_dict():
    """Returns rich items list formatted for Web API with calculated stock health."""
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM items ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    
    items = []
    for r in rows:
        item = dict(r)
        qty = item.get("quantity", 0)
        threshold = item.get("threshold", 0)
        price = item.get("price", 0.0)
        
        if qty <= 0:
            status = "out_of_stock"
            status_label = "Out of Stock"
        elif qty <= threshold:
            status = "low_stock"
            status_label = "Low Stock"
        else:
            status = "in_stock"
            status_label = "In Stock"
            
        item["status"] = status
        item["status_label"] = status_label
        item["total_value"] = round(qty * price, 2)
        if not item.get("sku"):
            item["sku"] = f"SKU-ITM-{item['id']:03d}"
        items.append(item)
    return items

def find_item(item_id):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM items WHERE id = ?", (item_id,))
    item = cursor.fetchone()
    conn.close()
    if item:
        return tuple(item)
    return None

def find_item_dict(item_id):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM items WHERE id = ?", (item_id,))
    item = cursor.fetchone()
    conn.close()
    if item:
        d = dict(item)
        if not d.get("sku"):
            d["sku"] = f"SKU-ITM-{d['id']:03d}"
        return d
    return None

def update_item(item_id, name, category, quantity, price, threshold, sku=None, description=None):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute(
        """UPDATE items 
           SET name=?, category=?, quantity=?, price=?, threshold=?, sku=?, description=?
           WHERE id=?""",
        (name.strip(), category.strip(), int(quantity), float(price), int(threshold), sku, description or "", item_id)
    )
    conn.commit()
    conn.close()
    return "Item updated successfully!"

def update_item_quantity(item_id, new_quantity):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE items SET quantity = ? WHERE id = ?", (max(0, int(new_quantity)), item_id))
    conn.commit()
    conn.close()
    return "Quantity updated successfully."

def adjust_item_quantity(item_id, delta):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT quantity FROM items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None, "Item not found"
    
    current_qty = row["quantity"]
    new_qty = max(0, current_qty + int(delta))
    cursor.execute("UPDATE items SET quantity = ? WHERE id = ?", (new_qty, item_id))
    conn.commit()
    conn.close()
    return new_qty, f"Stock updated to {new_qty}"

def delete_item(item_id):
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return "Item deleted successfully."

def get_categories():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM items WHERE category IS NOT NULL AND category != ''")
    categories = [r["category"] for r in cursor.fetchall()]
    conn.close()
    return sorted(categories)