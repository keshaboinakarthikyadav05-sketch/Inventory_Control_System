import os
import io
import csv
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, send_file, Response

from database import create_tables, seed_demo_data, create_connection
from auth import authenticate_user, register_user, get_all_users
from inventory import (
    get_items_dict, find_item_dict, add_item, update_item, 
    adjust_item_quantity, delete_item, get_categories
)
from billing import checkout_cart, sell_item, get_transaction_history
from alerts import get_low_stock_alerts, quick_restock_item
from ml_forecast import get_comprehensive_forecast, simulate_surge

# Initialize database schema and tables
create_tables()
seed_demo_data(force=False)

app = Flask(__name__, template_folder="templates", static_folder="static")

# ==========================================
# PAGE ROUTE
# ==========================================
@app.route("/")
def index():
    return render_template("index.html")

# ==========================================
# AUTH ENDPOINTS
# ==========================================
@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json() or {}
    username = data.get("username", "")
    password = data.get("password", "")
    
    if not username or not password:
        return jsonify({"success": False, "message": "Username and password required"}), 400
        
    result = authenticate_user(username, password)
    status_code = 200 if result["success"] else 401
    return jsonify(result), status_code

@app.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json() or {}
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()
    role = data.get("role", "Cashier")
    
    if not username or not password:
        return jsonify({"success": False, "message": "Username and password cannot be empty"}), 400
        
    msg = register_user(username, password, role)
    if "successfully" in msg.lower():
        return jsonify({"success": True, "message": msg})
    return jsonify({"success": False, "message": msg}), 400

@app.route("/api/auth/users", methods=["GET"])
def api_users():
    return jsonify(get_all_users())

# ==========================================
# INVENTORY ENDPOINTS
# ==========================================
@app.route("/api/inventory", methods=["GET"])
def api_get_inventory():
    category = request.args.get("category", "")
    search = request.args.get("search", "").lower()
    status = request.args.get("status", "") # in_stock, low_stock, out_of_stock
    
    items = get_items_dict()
    
    if category:
        items = [i for i in items if i["category"].lower() == category.lower()]
    if status:
        items = [i for i in items if i["status"] == status]
    if search:
        items = [
            i for i in items 
            if search in i["name"].lower() or search in (i.get("sku") or "").lower() or search in i["category"].lower()
        ]
        
    return jsonify({"items": items, "count": len(items)})

@app.route("/api/inventory", methods=["POST"])
def api_add_item():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    category = data.get("category", "").strip()
    
    if not name or not category:
        return jsonify({"success": False, "message": "Item name and category are required"}), 400
        
    try:
        qty = int(data.get("quantity", 0))
        price = float(data.get("price", 0.0))
        threshold = int(data.get("threshold", 5))
        sku = data.get("sku", "").strip() or None
        description = data.get("description", "").strip()
        
        if qty < 0 or price < 0 or threshold < 0:
            return jsonify({"success": False, "message": "Numbers must be non-negative"}), 400
            
        msg = add_item(name, category, qty, price, threshold, sku, description)
        return jsonify({"success": True, "message": msg})
    except ValueError as e:
        return jsonify({"success": False, "message": f"Invalid numerical inputs: {str(e)}"}), 400

@app.route("/api/inventory/<int:item_id>", methods=["GET"])
def api_get_single_item(item_id):
    item = find_item_dict(item_id)
    if not item:
        return jsonify({"success": False, "message": "Item not found"}), 404
    return jsonify({"success": True, "item": item})

@app.route("/api/inventory/<int:item_id>", methods=["PUT"])
def api_update_item(item_id):
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    category = data.get("category", "").strip()
    
    if not name or not category:
        return jsonify({"success": False, "message": "Item name and category are required"}), 400
        
    try:
        qty = int(data.get("quantity", 0))
        price = float(data.get("price", 0.0))
        threshold = int(data.get("threshold", 5))
        sku = data.get("sku", "").strip() or None
        description = data.get("description", "").strip()
        
        msg = update_item(item_id, name, category, qty, price, threshold, sku, description)
        return jsonify({"success": True, "message": msg})
    except ValueError as e:
        return jsonify({"success": False, "message": f"Invalid inputs: {str(e)}"}), 400

@app.route("/api/inventory/<int:item_id>", methods=["DELETE"])
def api_delete_item(item_id):
    msg = delete_item(item_id)
    return jsonify({"success": True, "message": msg})

@app.route("/api/inventory/<int:item_id>/adjust-stock", methods=["POST"])
def api_adjust_stock(item_id):
    data = request.get_json() or {}
    delta = data.get("delta", 0)
    try:
        delta = int(delta)
        new_qty, msg = adjust_item_quantity(item_id, delta)
        if new_qty is None:
            return jsonify({"success": False, "message": msg}), 404
        return jsonify({"success": True, "new_quantity": new_qty, "message": msg})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 400

@app.route("/api/inventory/categories", methods=["GET"])
def api_categories():
    return jsonify(get_categories())

@app.route("/api/inventory/seed", methods=["POST"])
def api_seed():
    data = request.get_json() or {}
    force = data.get("force", False)
    msg = seed_demo_data(force=force)
    return jsonify({"success": True, "message": msg})

# ==========================================
# POS BILLING ENDPOINTS
# ==========================================
@app.route("/api/billing/checkout", methods=["POST"])
def api_checkout():
    data = request.get_json() or {}
    cart_items = data.get("items", [])
    user_id = data.get("user_id", 1)
    customer_name = data.get("customer_name", "Walk-in Customer")
    payment_method = data.get("payment_method", "Card")
    discount_percent = float(data.get("discount_percent", 0.0))
    tax_percent = float(data.get("tax_percent", 0.0))
    
    result = checkout_cart(
        cart_items=cart_items,
        user_id=user_id,
        customer_name=customer_name,
        payment_method=payment_method,
        discount_percent=discount_percent,
        tax_percent=tax_percent
    )
    status_code = 200 if result["success"] else 400
    return jsonify(result), status_code

@app.route("/api/billing/transactions", methods=["GET"])
def api_transactions():
    search = request.args.get("search", "")
    limit = int(request.args.get("limit", 200))
    history = get_transaction_history(limit=limit, search=search)
    return jsonify({"transactions": history, "count": len(history)})

# ==========================================
# ALERTS & RESTOCK ENDPOINTS
# ==========================================
@app.route("/api/alerts/low-stock", methods=["GET"])
def api_low_stock():
    alerts = get_low_stock_alerts()
    return jsonify({"alerts": alerts, "count": len(alerts)})

@app.route("/api/alerts/restock", methods=["POST"])
def api_restock():
    data = request.get_json() or {}
    item_id = int(data.get("item_id", 0))
    quantity = int(data.get("quantity", 10))
    
    result = quick_restock_item(item_id, quantity)
    status_code = 200 if result["success"] else 400
    return jsonify(result), status_code

# ==========================================
# ANALYTICS & ML FORECAST ENDPOINTS
# ==========================================
@app.route("/api/analytics/kpis", methods=["GET"])
def api_kpis():
    conn = create_connection()
    cursor = conn.cursor()
    
    # 1. Total products & total valuation
    cursor.execute("SELECT COUNT(*) as total_items, SUM(quantity * price) as total_val, SUM(quantity) as total_units FROM items")
    inv_stat = cursor.fetchone()
    total_items = inv_stat["total_items"] or 0
    total_valuation = round(inv_stat["total_val"] or 0.0, 2)
    total_units = inv_stat["total_units"] or 0
    
    # 2. Low stock count & out of stock count
    cursor.execute("SELECT COUNT(*) as low_count FROM items WHERE quantity <= threshold AND quantity > 0")
    low_stock_count = cursor.fetchone()["low_count"] or 0
    
    cursor.execute("SELECT COUNT(*) as oos_count FROM items WHERE quantity = 0")
    oos_count = cursor.fetchone()["oos_count"] or 0
    
    # 3. Today's sales
    today_str = datetime.now().strftime("%Y-%m-%d")
    cursor.execute("""
        SELECT COUNT(id) as today_orders, SUM(quantity_sold) as today_units, SUM(total_price) as today_rev
        FROM transactions
        WHERE timestamp >= ?
    """, (today_str + " 00:00:00",))
    today_stat = cursor.fetchone()
    today_revenue = round(today_stat["today_rev"] or 0.0, 2)
    today_orders = today_stat["today_orders"] or 0
    
    # 4. Total overall revenue
    cursor.execute("SELECT SUM(total_price) as all_rev, COUNT(id) as all_orders FROM transactions")
    all_stat = cursor.fetchone()
    all_time_rev = round(all_stat["all_rev"] or 0.0, 2)
    all_time_orders = all_stat["all_orders"] or 0
    
    # 5. Stock health percentage
    healthy_count = max(0, total_items - low_stock_count - oos_count)
    health_score = round((healthy_count / total_items * 100)) if total_items > 0 else 100
    
    conn.close()
    
    return jsonify({
        "total_items": total_items,
        "total_valuation": total_valuation,
        "total_units": total_units,
        "low_stock_count": low_stock_count,
        "out_of_stock_count": oos_count,
        "today_revenue": today_revenue,
        "today_orders": today_orders,
        "all_time_revenue": all_time_rev,
        "all_time_orders": all_time_orders,
        "health_score": health_score
    })

@app.route("/api/analytics/sales-trend", methods=["GET"])
def api_sales_trend():
    days = int(request.args.get("days", 7))
    conn = create_connection()
    cursor = conn.cursor()
    
    labels = []
    revenue_data = []
    volume_data = []
    
    now = datetime.now()
    for d in range(days - 1, -1, -1):
        target_date = now - timedelta(days=d)
        date_str = target_date.strftime("%Y-%m-%d")
        day_label = target_date.strftime("%b %d")
        
        cursor.execute("""
            SELECT SUM(total_price) as rev, SUM(quantity_sold) as vol
            FROM transactions
            WHERE timestamp >= ? AND timestamp <= ?
        """, (date_str + " 00:00:00", date_str + " 23:59:59"))
        row = cursor.fetchone()
        
        labels.append(day_label)
        revenue_data.append(round(row["rev"] or 0.0, 2))
        volume_data.append(row["vol"] or 0)
        
    conn.close()
    return jsonify({
        "labels": labels,
        "revenue": revenue_data,
        "volume": volume_data
    })

@app.route("/api/analytics/category-distribution", methods=["GET"])
def api_category_distribution():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT category, COUNT(id) as count, SUM(quantity * price) as val, SUM(quantity) as units
        FROM items
        GROUP BY category
        ORDER BY val DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    
    labels = []
    values = []
    counts = []
    for r in rows:
        labels.append(r["category"] or "Uncategorized")
        values.append(round(r["val"] or 0.0, 2))
        counts.append(r["count"] or 0)
        
    return jsonify({
        "labels": labels,
        "values": values,
        "counts": counts
    })

@app.route("/api/analytics/forecast", methods=["GET"])
def api_forecast():
    days_window = int(request.args.get("days", 14))
    forecast = get_comprehensive_forecast(days_window=days_window)
    return jsonify(forecast)

@app.route("/api/analytics/simulate", methods=["POST"])
def api_simulate():
    data = request.get_json() or {}
    multiplier = float(data.get("multiplier", 1.5))
    sim = simulate_surge(multiplier=multiplier)
    return jsonify(sim)

# ==========================================
# EXPORT ENDPOINTS
# ==========================================
@app.route("/api/export/csv", methods=["GET"])
def api_export_csv():
    items = get_items_dict()
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow(["ID", "SKU", "Item Name", "Category", "Quantity", "Price", "Threshold", "Stock Status", "Total Valuation"])
    
    for itm in items:
        writer.writerow([
            itm["id"],
            itm.get("sku", ""),
            itm["name"],
            itm["category"],
            itm["quantity"],
            f"{itm['price']:.2f}",
            itm["threshold"],
            itm["status_label"],
            f"{itm['total_value']:.2f}"
        ])
        
    output.seek(0)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename=inventory_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
    )

if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print("Starting AuraStock Web Application Server on http://127.0.0.1:5000 ...")
    app.run(host="127.0.0.1", port=5000, debug=debug_mode)
