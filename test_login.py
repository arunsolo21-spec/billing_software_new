import hashlib
import sqlite3
import os

print("Testing login system...")

# Create data directory if needed
os.makedirs("data", exist_ok=True)

# Connect to database
conn = sqlite3.connect("data/retailpro.db")
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Check if admin exists
cursor.execute("SELECT * FROM users WHERE username = 'admin'")
admin = cursor.fetchone()

if admin:
    print(f"✅ Admin user found:")
    print(f"   Username: {admin['username']}")
    print(f"   Password hash: {admin['password_hash']}")
    print(f"   Role: {admin['role']}")
    
    # Test password hash
    test_password = "admin123"
    test_hash = hashlib.sha256(test_password.encode()).hexdigest()
    
    if test_hash == admin['password_hash']:
        print("✅ Password hash matches!")
    else:
        print("❌ Password hash does NOT match!")
        print(f"   Expected: {admin['password_hash']}")
        print(f"   Got: {test_hash}")
else:
    print("❌ Admin user not found!")
    
    # Create admin user
    password_hash = hashlib.sha256("admin123".encode()).hexdigest()
    cursor.execute(
        "INSERT INTO users (username, password_hash, full_name, role) VALUES (?, ?, ?, ?)",
        ("admin", password_hash, "Administrator", "admin")
    )
    conn.commit()
    print("✅ Admin user created!")

conn.close()