import sqlite3

DB_FILE = "food.db"


def get_connection(path=DB_FILE):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    create_tables(conn)
    return conn


def create_tables(conn):
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL UNIQUE,
        lat REAL, lng REAL
    );
    CREATE TABLE IF NOT EXISTS restaurants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        lat REAL, lng REAL,
        is_open INTEGER DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS menu_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
        name TEXT NOT NULL,
        price REAL NOT NULL
    );
    CREATE TABLE IF NOT EXISTS riders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        lat REAL, lng REAL,
        status TEXT DEFAULT 'OFFLINE'
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER NOT NULL REFERENCES customers(id),
        restaurant_id INTEGER NOT NULL REFERENCES restaurants(id),
        rider_id INTEGER REFERENCES riders(id),
        status TEXT NOT NULL,
        total REAL NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL REFERENCES orders(id),
        menu_item_id INTEGER NOT NULL REFERENCES menu_items(id),
        quantity INTEGER NOT NULL,
        price REAL NOT NULL
    );
    """)
    conn.commit()


def seed_data(conn):
    """Put some sample data in so the app isn't empty on first run."""
    if conn.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0] > 0:
        return
    conn.execute("INSERT INTO customers (name, phone, lat, lng) VALUES ('Asha', '9800000001', 18.5204, 73.8567)")
    conn.execute("INSERT INTO restaurants (name, lat, lng) VALUES ('Spice Hub', 18.5300, 73.8445)")
    conn.execute("INSERT INTO restaurants (name, lat, lng) VALUES ('Pizza Point', 18.5100, 73.8700)")
    items = [
        (1, "Chicken Biryani", 250), (1, "Paneer Tikka", 180), (1, "Sweet Lassi", 80),
        (2, "Margherita Pizza", 220), (2, "Garlic Bread", 90),
    ]
    conn.executemany("INSERT INTO menu_items (restaurant_id, name, price) VALUES (?,?,?)", items)
    conn.execute("INSERT INTO riders (name, lat, lng, status) VALUES ('Ravi', 18.5310, 73.8450, 'AVAILABLE')")
    conn.execute("INSERT INTO riders (name, lat, lng, status) VALUES ('Meena', 18.5600, 73.9000, 'AVAILABLE')")
    conn.commit()
