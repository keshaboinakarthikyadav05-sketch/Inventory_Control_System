from database import create_connection
from inventory import find_item_dict, update_item_quantity, adjust_item_quantity
from datetime import datetime
import random

def sell_item(item_id, quantity_sold, user_id=1, payment_method="Card", customer_name="Walk-in Customer"):
    item = find_item_dict(item_id)
    if item is None:
        return "item does not exist."
    current_quantity = item["quantity"]
    if quantity_sold > current_quantity:
        return "Not enough stock available"
    new_quantity = current_quantity - quantity_sold
    update_item_quantity(item_id, new_quantity)
    
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    total_price = round(quantity_sold * item["price"], 2)
    receipt_id = f"REC-{datetime.now().strftime('%y%m%d')}-{random.randint(1000, 9999)}"
    
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO transactions (item_id, quantity_sold, timestamp, user_id, total_price, payment_method, receipt_id, customer_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (item_id, quantity_sold, current_time, user_id, total_price, payment_method, receipt_id, customer_name)
    )
    conn.commit()
    conn.close()
    
    return f"Sale recorded. Remaining stock: {new_quantity}"

def checkout_cart(cart_items, user_id=1, customer_name="Walk-in Customer", payment_method="Card", discount_percent=0.0, tax_percent=0.0):
    """
    Process multi-item checkout atomically.
    cart_items: list of dicts {'item_id': int, 'quantity': int}
    """
    if not cart_items:
        return {"success": False, "message": "Cart is empty."}
        
    conn = create_connection()
    cursor = conn.cursor()
    
    try:
        # 1. Verify stock for all items
        processed_items = []
        subtotal = 0.0
        
        for entry in cart_items:
            item_id = int(entry.get("item_id", 0))
            qty = int(entry.get("quantity", 0))
            if qty <= 0:
                continue
                
            cursor.execute("SELECT * FROM items WHERE id = ?", (item_id,))
            item_row = cursor.fetchone()
            if not item_row:
                conn.close()
                return {"success": False, "message": f"Item ID {item_id} not found."}
                
            item_dict = dict(item_row)
            if item_dict["quantity"] < qty:
                conn.close()
                return {
                    "success": False,
                    "message": f"Insufficient stock for '{item_dict['name']}'. Requested: {qty}, Available: {item_dict['quantity']}"
                }
                
            item_total = round(qty * item_dict["price"], 2)
            subtotal += item_total
            processed_items.append({
                "item_id": item_id,
                "name": item_dict["name"],
                "category": item_dict["category"],
                "sku": item_dict.get("sku") or f"SKU-{item_id:03d}",
                "unit_price": item_dict["price"],
                "quantity": qty,
                "total_price": item_total,
                "threshold": item_dict["threshold"],
                "prev_quantity": item_dict["quantity"]
            })
            
        if not processed_items:
            conn.close()
            return {"success": False, "message": "No valid items to checkout."}
            
        # 2. Calculate Discounts and Taxes
        discount_amount = round(subtotal * (float(discount_percent) / 100.0), 2)
        after_discount = max(0.0, subtotal - discount_amount)
        tax_amount = round(after_discount * (float(tax_percent) / 100.0), 2)
        grand_total = round(after_discount + tax_amount, 2)
        
        # 3. Deduct stock and record transactions
        receipt_id = f"REC-{datetime.now().strftime('%y%m%d')}-{random.randint(1000, 9999)}"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        low_stock_triggers = []
        for item in processed_items:
            new_qty = item["prev_quantity"] - item["quantity"]
            cursor.execute("UPDATE items SET quantity = ? WHERE id = ?", (new_qty, item["item_id"]))
            
            cursor.execute("""
                INSERT INTO transactions (item_id, quantity_sold, timestamp, user_id, total_price, payment_method, receipt_id, customer_name)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (item["item_id"], item["quantity"], timestamp, user_id, item["total_price"], payment_method, receipt_id, customer_name))
            
            if new_qty <= item["threshold"]:
                low_stock_triggers.append({
                    "id": item["item_id"],
                    "name": item["name"],
                    "remaining": new_qty,
                    "threshold": item["threshold"]
                })
                
        conn.commit()
        conn.close()
        
        # Look up cashier username
        cashier_name = f"User #{user_id}"
        try:
            cconn = create_connection()
            ccur = cconn.cursor()
            ccur.execute("SELECT username FROM users WHERE id = ?", (user_id,))
            urow = ccur.fetchone()
            if urow:
                cashier_name = urow["username"]
            cconn.close()
        except:
            pass
            
        receipt = {
            "receipt_id": receipt_id,
            "timestamp": timestamp,
            "cashier": cashier_name,
            "customer_name": customer_name or "Walk-in Customer",
            "payment_method": payment_method,
            "items": processed_items,
            "subtotal": round(subtotal, 2),
            "discount_percent": discount_percent,
            "discount_amount": discount_amount,
            "tax_percent": tax_percent,
            "tax_amount": tax_amount,
            "grand_total": grand_total,
            "low_stock_triggers": low_stock_triggers
        }
        
        return {
            "success": True,
            "message": "Checkout completed successfully!",
            "receipt": receipt
        }
        
    except Exception as e:
        conn.rollback()
        conn.close()
        return {"success": False, "message": f"Checkout failed: {str(e)}"}

def get_transaction_history(limit=200, search=""):
    conn = create_connection()
    cursor = conn.cursor()
    
    query = """
        SELECT t.id, t.receipt_id, t.timestamp, t.quantity_sold, t.total_price, 
               t.payment_method, t.customer_name,
               i.name AS item_name, i.category AS item_category, i.sku AS item_sku,
               u.username AS cashier_name
        FROM transactions t
        LEFT JOIN items i ON t.item_id = i.id
        LEFT JOIN users u ON t.user_id = u.id
    """
    params = []
    
    if search:
        query += " WHERE (i.name LIKE ? OR t.receipt_id LIKE ? OR t.customer_name LIKE ? OR i.category LIKE ?)"
        pattern = f"%{search}%"
        params.extend([pattern, pattern, pattern, pattern])
        
    query += " ORDER BY t.id DESC LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        d = dict(r)
        if not d.get("total_price") and d.get("quantity_sold"):
            # Estimate if older record
            d["total_price"] = 0.0
        results.append(d)
        
    return results
