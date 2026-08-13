import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).parent / "mail.db"

def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    # Table users
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        username TEXT,
        balance INTEGER DEFAULT 0
    )""")
    # Table domain prices
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS domains (
        domain TEXT PRIMARY KEY,
        is_premium INTEGER DEFAULT 0,
        price_daily INTEGER,
        price_weekly INTEGER,
        price_monthly INTEGER
    )""")
    # Table active custom emails
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS active_emails (
        address TEXT PRIMARY KEY,
        user_id INTEGER,
        password TEXT,
        expires_at INTEGER
    )""")
    # Table received emails
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        recipient TEXT,
        sender TEXT,
        subject TEXT,
        body TEXT,
        received_at INTEGER
    )""")
    
    # Insert default domains
    default_domains = [
        ("eshapandya.com", 1, 5000, 25000, 80000),
        ("clumo.my.id", 1, 4000, 20000, 70000),
        ("pixmo.my.id", 0, 1000, 5000, 15000),
        ("snico.my.id", 1, 4000, 20000, 70000),
        ("zuico.my.id", 0, 1000, 5000, 15000),
        ("abest.my.id", 1, 5000, 25000, 80000),
        ("gesis.my.id", 0, 1500, 7000, 20000),
        ("doalam.com", 1, 4000, 20000, 70000),
        ("rayob.com", 1, 4000, 20000, 70000),
        ("skywhare.com", 0, 1000, 5000, 15000),
        ("daoseed.com", 1, 6000, 30000, 100000),
        ("dineram.com", 0, 1500, 7000, 20000)
    ]
    for d, prem, daily, weekly, monthly in default_domains:
        cursor.execute("INSERT OR IGNORE INTO domains VALUES (?,?,?,?,?)", (d, prem, daily, weekly, monthly))
        
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
