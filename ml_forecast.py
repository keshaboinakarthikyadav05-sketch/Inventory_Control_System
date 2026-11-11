from database import create_connection
from datetime import datetime, timedelta
from inventory import find_item_dict, get_items_dict

def get_avg_daily_sales(item_id, days=14):
    conn = create_connection()
    cursor = conn.cursor()
    start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute("""
        SELECT SUM(quantity_sold) as total_sold
        FROM transactions
        WHERE item_id = ?
        AND timestamp >= ?
    """, (item_id, start_date))
    result = cursor.fetchone()
    conn.close()
    
    if result is None or result["total_sold"] is None:
        return 0.0
    return round(result["total_sold"] / max(1, days), 2)

def predict_days_remaining(item_id):
    item = find_item_dict(item_id)
    if not item:
        return "Item not found"
    current_quantity = item["quantity"]
    average_sales = get_avg_daily_sales(item_id, days=14)
    
    if average_sales <= 0:
        return "Not enough sales data"
    days_left = current_quantity / average_sales
    return round(days_left, 1)

def get_comprehensive_forecast(days_window=14):
    """
    Generates rich predictive analytics for all items:
    - Daily velocity
    - Predicted days left (Runway)
    - 30-day projected demand
    - Restock recommendation
    - Risk rating
    """
    items = get_items_dict()
    conn = create_connection()
    cursor = conn.cursor()
    
    start_date = (datetime.now() - timedelta(days=days_window)).strftime("%Y-%m-%d %H:%M:%S")
    
    # Query aggregated sales
    cursor.execute("""
        SELECT item_id, SUM(quantity_sold) as total_sold, COUNT(id) as sale_count, SUM(total_price) as total_rev
        FROM transactions
        WHERE timestamp >= ?
        GROUP BY item_id
    """, (start_date,))
    
    sales_map = {}
    for r in cursor.fetchall():
        sales_map[r["item_id"]] = {
            "total_sold": r["total_sold"] or 0,
            "sale_count": r["sale_count"] or 0,
            "total_rev": r["total_rev"] or 0.0
        }
    conn.close()
    
    forecast_results = []
    total_reorder_units_needed = 0
    total_reorder_est_cost = 0.0
    stockout_risk_count = 0
    
    for item in items:
        item_id = item["id"]
        qty = item["quantity"]
        price = item["price"]
        threshold = item["threshold"]
        sales_data = sales_map.get(item_id, {"total_sold": 0, "sale_count": 0, "total_rev": 0.0})
        
        sold_in_window = sales_data["total_sold"]
        daily_velocity = round(sold_in_window / max(1, days_window), 2)
        
        # In case new item with 0 past transactions, provide realistic baseline estimation
        effective_velocity = daily_velocity if daily_velocity > 0 else 0.1
        
        runway_days = round(qty / effective_velocity, 1) if qty > 0 else 0.0
        projected_30d_demand = int(round(effective_velocity * 30))
        
        # Risk assessment
        if qty == 0:
            risk_level = "depleted"
            risk_badge = "Stockout"
            stockout_risk_count += 1
            urgency_score = 100
        elif runway_days <= 3.0:
            risk_level = "critical"
            risk_badge = "Critical (< 3d)"
            stockout_risk_count += 1
            urgency_score = 90
        elif runway_days <= 7.0:
            risk_level = "high"
            risk_badge = "Warning (< 7d)"
            urgency_score = 70
        elif runway_days <= 14.0:
            risk_level = "moderate"
            risk_badge = "Moderate (< 14d)"
            urgency_score = 40
        else:
            risk_level = "healthy"
            risk_badge = "Healthy (> 14d)"
            urgency_score = 10
            
        # Optimal reorder quantity (cover 30 days buffer + threshold safety buffer - current qty)
        target_stock = max(threshold * 2, projected_30d_demand + threshold)
        recommended_reorder = max(0, target_stock - qty)
        est_reorder_cost = round(recommended_reorder * price, 2)
        
        if recommended_reorder > 0 and runway_days <= 14:
            total_reorder_units_needed += recommended_reorder
            total_reorder_est_cost += est_reorder_cost
            
        forecast_results.append({
            "id": item_id,
            "name": item["name"],
            "category": item["category"],
            "sku": item.get("sku", f"SKU-{item_id:03d}"),
            "current_stock": qty,
            "threshold": threshold,
            "price": price,
            "daily_velocity": daily_velocity,
            "effective_velocity": effective_velocity,
            "runway_days": runway_days,
            "projected_30d_demand": projected_30d_demand,
            "recommended_reorder": recommended_reorder,
            "est_reorder_cost": est_reorder_cost,
            "risk_level": risk_level,
            "risk_badge": risk_badge,
            "urgency_score": urgency_score
        })
        
    # Sort by urgency score descending
    forecast_results.sort(key=lambda x: x["urgency_score"], reverse=True)
    
    return {
        "items": forecast_results,
        "summary": {
            "total_items_analyzed": len(items),
            "stockout_risk_count": stockout_risk_count,
            "total_reorder_units_needed": total_reorder_units_needed,
            "total_reorder_est_cost": round(total_reorder_est_cost, 2),
            "analysis_window_days": days_window
        }
    }

def simulate_surge(multiplier=1.5):
    """Calculates impacted runways under simulated demand multipliers (e.g. 0.5x, 1.5x, 2.0x)."""
    base_data = get_comprehensive_forecast(days_window=14)
    simulated_items = []
    
    for item in base_data["items"]:
        orig_velocity = item["effective_velocity"]
        surge_velocity = max(0.05, round(orig_velocity * multiplier, 2))
        qty = item["current_stock"]
        new_runway = round(qty / surge_velocity, 1) if qty > 0 else 0.0
        
        simulated_items.append({
            "id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "current_stock": qty,
            "base_velocity": orig_velocity,
            "surge_velocity": surge_velocity,
            "base_runway": item["runway_days"],
            "surge_runway": new_runway,
            "impact_days": round(item["runway_days"] - new_runway, 1)
        })
        
    return {
        "multiplier": multiplier,
        "items": simulated_items
    }