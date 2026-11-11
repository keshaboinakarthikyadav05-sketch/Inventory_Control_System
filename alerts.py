from database import create_connection
from inventory import find_item_dict, adjust_item_quantity

def check_low_stock():
    """Tuple return for legacy CLI/GUI."""
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, name, category, quantity, price, threshold 
        FROM items 
        WHERE quantity <= threshold
        ORDER BY quantity ASC
    """)
    items = cursor.fetchall()
    conn.close()
    return [tuple(i) for i in items]

def get_low_stock_alerts():
    """Rich structured alert objects for Web UI."""
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM items 
        WHERE quantity <= threshold 
        ORDER BY (CAST(quantity AS FLOAT) / CASE WHEN threshold = 0 THEN 1 ELSE threshold END) ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    
    alerts = []
    for r in rows:
        item = dict(r)
        qty = item["quantity"]
        thresh = max(1, item["threshold"])
        ratio = qty / thresh
        
        if qty == 0:
            urgency = "out_of_stock"
            urgency_label = "Depleted / Out of Stock"
            severity = 1
        elif ratio <= 0.4:
            urgency = "critical"
            urgency_label = "Critical Low"
            severity = 2
        else:
            urgency = "warning"
            urgency_label = "Warning Low"
            severity = 3
            
        suggested_reorder = max(10, thresh * 2 - qty)
        
        item["urgency"] = urgency
        item["urgency_label"] = urgency_label
        item["severity"] = severity
        item["percent_of_threshold"] = min(100, round((qty / thresh) * 100))
        item["suggested_reorder"] = suggested_reorder
        alerts.append(item)
        
    return alerts

def quick_restock_item(item_id, quantity):
    if quantity <= 0:
        return {"success": False, "message": "Restock quantity must be positive."}
        
    new_qty, msg = adjust_item_quantity(item_id, quantity)
    if new_qty is None:
        return {"success": False, "message": msg}
        
    updated = find_item_dict(item_id)
    return {
        "success": True,
        "message": f"Successfully replenished {quantity} units. New stock: {new_qty}",
        "item": updated
    }
