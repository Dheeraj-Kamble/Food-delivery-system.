import math

# which status can follow which
NEXT_STATUS = {
    "PLACED": ["ACCEPTED", "CANCELLED"],
    "ACCEPTED": ["PREPARING", "CANCELLED"],
    "PREPARING": ["READY"],
    "READY": ["PICKED_UP"],
    "PICKED_UP": ["DELIVERED"],
    "DELIVERED": [],
    "CANCELLED": [],
}


class DeliveryError(Exception):
    pass


def distance_km(lat1, lng1, lat2, lng2):
    # haversine formula
    r = 6371
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2)
    return 2 * r * math.asin(math.sqrt(a))


def get_restaurants(conn):
    return conn.execute("SELECT * FROM restaurants").fetchall()


def get_menu(conn, restaurant_id):
    return conn.execute("SELECT * FROM menu_items WHERE restaurant_id = ?", (restaurant_id,)).fetchall()


def place_order(conn, customer_id, restaurant_id, cart):
    """cart is a dict like {menu_item_id: quantity}"""
    if not cart:
        raise DeliveryError("Cart is empty")

    restaurant = conn.execute("SELECT * FROM restaurants WHERE id = ?", (restaurant_id,)).fetchone()
    if restaurant is None:
        raise DeliveryError("Restaurant not found")
    if not restaurant["is_open"]:
        raise DeliveryError("Restaurant is closed right now")

    total = 0
    lines = []
    for item_id, qty in cart.items():
        item = conn.execute(
            "SELECT * FROM menu_items WHERE id = ? AND restaurant_id = ?", (item_id, restaurant_id)
        ).fetchone()
        if item is None:
            raise DeliveryError(f"Item {item_id} is not on this restaurant's menu")
        if qty < 1:
            raise DeliveryError("Quantity must be at least 1")
        total += item["price"] * qty
        lines.append((item_id, qty, item["price"]))

    cur = conn.execute(
        "INSERT INTO orders (customer_id, restaurant_id, status, total) VALUES (?, ?, 'PLACED', ?)",
        (customer_id, restaurant_id, total),
    )
    order_id = cur.lastrowid
    for item_id, qty, price in lines:
        conn.execute(
            "INSERT INTO order_items (order_id, menu_item_id, quantity, price) VALUES (?, ?, ?, ?)",
            (order_id, item_id, qty, price),
        )
    conn.commit()
    return order_id


def get_order(conn, order_id):
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        raise DeliveryError("Order not found")
    return order


def assign_rider(conn, order_id):
    """Pick the closest available rider to the restaurant. Returns rider id or None."""
    order = get_order(conn, order_id)
    if order["rider_id"] is not None:
        return order["rider_id"]

    rest = conn.execute("SELECT * FROM restaurants WHERE id = ?", (order["restaurant_id"],)).fetchone()
    riders = conn.execute("SELECT * FROM riders WHERE status = 'AVAILABLE'").fetchall()
    if not riders:
        return None  # will be picked up later when a rider frees up

    closest = min(riders, key=lambda r: distance_km(r["lat"], r["lng"], rest["lat"], rest["lng"]))
    conn.execute("UPDATE orders SET rider_id = ? WHERE id = ?", (closest["id"], order_id))
    conn.execute("UPDATE riders SET status = 'BUSY' WHERE id = ?", (closest["id"],))
    conn.commit()
    return closest["id"]


def assign_waiting_orders(conn):
    waiting = conn.execute(
        "SELECT id FROM orders WHERE rider_id IS NULL "
        "AND status IN ('ACCEPTED', 'PREPARING', 'READY') ORDER BY id"
    ).fetchall()
    for row in waiting:
        if assign_rider(conn, row["id"]) is None:
            break


def update_status(conn, order_id, new_status):
    order = get_order(conn, order_id)
    if new_status not in NEXT_STATUS[order["status"]]:
        raise DeliveryError(f"Can't move order from {order['status']} to {new_status}")

    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))

    # free up the rider once the order is finished
    if new_status in ("DELIVERED", "CANCELLED") and order["rider_id"] is not None:
        conn.execute("UPDATE riders SET status = 'AVAILABLE' WHERE id = ?", (order["rider_id"],))
    conn.commit()

    if new_status == "ACCEPTED":
        assign_rider(conn, order_id)
    elif new_status in ("DELIVERED", "CANCELLED"):
        assign_waiting_orders(conn)


def set_rider_status(conn, rider_id, status):
    if status not in ("AVAILABLE", "OFFLINE"):
        raise DeliveryError("Status must be AVAILABLE or OFFLINE")
    rider = conn.execute("SELECT * FROM riders WHERE id = ?", (rider_id,)).fetchone()
    if rider is None:
        raise DeliveryError("Rider not found")
    if rider["status"] == "BUSY":
        raise DeliveryError("Rider is on a delivery right now")
    conn.execute("UPDATE riders SET status = ? WHERE id = ?", (status, rider_id))
    conn.commit()
    if status == "AVAILABLE":
        assign_waiting_orders(conn)


def estimate_minutes(conn, order_id, speed_kmph=20, prep_minutes=15):
    order = get_order(conn, order_id)
    rest = conn.execute("SELECT * FROM restaurants WHERE id = ?", (order["restaurant_id"],)).fetchone()
    cust = conn.execute("SELECT * FROM customers WHERE id = ?", (order["customer_id"],)).fetchone()
    km = distance_km(rest["lat"], rest["lng"], cust["lat"], cust["lng"])
    if order["rider_id"] is not None:
        rider = conn.execute("SELECT * FROM riders WHERE id = ?", (order["rider_id"],)).fetchone()
        km += distance_km(rider["lat"], rider["lng"], rest["lat"], rest["lng"])
    return round(prep_minutes + km / speed_kmph * 60)


def get_all_orders(conn):
    return conn.execute(
        "SELECT o.id, c.name AS customer, r.name AS restaurant, o.status, o.total, "
        "COALESCE(d.name, '-') AS rider "
        "FROM orders o JOIN customers c ON c.id = o.customer_id "
        "JOIN restaurants r ON r.id = o.restaurant_id "
        "LEFT JOIN riders d ON d.id = o.rider_id ORDER BY o.id"
    ).fetchall()
