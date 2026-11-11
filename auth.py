import hashlib
from database import create_connection

def hash_password(password):
    password_bytes = password.encode()
    hashed = hashlib.sha256(password_bytes)
    return hashed.hexdigest()

def register_user(username, password, role="Cashier"):
    if not username or not password:
        return "Username and password cannot be empty."
        
    hashed_password = hash_password(password)
    
    conn = create_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
            (username.strip(), hashed_password, role)
        )
        conn.commit()
        conn.close()
        return "User registered successfully!!"
    except Exception as e:
        conn.close()
        return "Username is already taken."

def login_user(username, password):
    entered_hash = hash_password(password)
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, password_hash, role, username FROM users WHERE username = ?",
        (username.strip(),)
    )
    user = cursor.fetchone()
    conn.close()
    
    if user is None:
        return "User not found"
        
    user_id = user["id"]
    stored_hash = user["password_hash"]
    role = user["role"] if "role" in user.keys() and user["role"] else "Cashier"
    user_name = user["username"]
    
    if stored_hash == entered_hash:
        return f"Login Successful! User ID = {user_id}"
    else:
        return "Incorrect password."

def authenticate_user(username, password):
    """Detailed dict auth for API."""
    entered_hash = hash_password(password)
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, password_hash, role, username FROM users WHERE username = ?",
        (username.strip(),)
    )
    user = cursor.fetchone()
    conn.close()
    
    if user is None:
        return {"success": False, "message": "User not found"}
        
    if user["password_hash"] == entered_hash:
        return {
            "success": True,
            "message": "Login successful",
            "user": {
                "id": user["id"],
                "username": user["username"],
                "role": user["role"] if user["role"] else "Cashier"
            }
        }
    else:
        return {"success": False, "message": "Incorrect password"}

def get_all_users():
    conn = create_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, role FROM users")
    users = [dict(u) for u in cursor.fetchall()]
    conn.close()
    return users