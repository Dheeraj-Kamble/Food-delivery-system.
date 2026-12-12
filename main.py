import database
import delivery

MENU = """
===== Food Delivery System =====
1. Show restaurants and menus
2. Place an order
3. Update order status
4. Track an order
5. Show all orders
6. Rider: go online / offline
0. Exit
"""


def ask_int(prompt):
    try:
        return int(input(prompt).strip())
    except ValueError:
        print("Please enter a number.")
        return None


def show_restaurants(conn):
    for r in delivery.get_restaurants(conn):
        print(f"\n[{r['id']}] {r['name']}")
        for item in delivery.get_menu(conn, r["id"]):
            print(f"    {item['id']}. {item['name']:<20} Rs {item['price']:.0f}")


def place_order(conn):
    customer_id = ask_int("Your customer id: ")
    restaurant_id = ask_int("Restaurant id: ")
    if customer_id is None or restaurant_id is None:
        return
    print("Enter items as 'item_id quantity'. Blank line to finish.")
    cart = {}
    while True:
        line = input("  item> ").strip()
        if not line:
            break
        try:
            item_id, qty = map(int, line.split())
            cart[item_id] = cart.get(item_id, 0) + qty
        except ValueError:
            print("  Format: item_id quantity  (e.g. 1 2)")
    try:
        order_id = delivery.place_order(conn, customer_id, restaurant_id, cart)
        print(f"Order #{order_id} placed! Total: Rs {delivery.get_order(conn, order_id)['total']:.0f}")
    except delivery.DeliveryError as e:
        print("Could not place order:", e)


def update_status(conn):
    order_id = ask_int("Order id: ")
    if order_id is None:
        return
    try:
        order = delivery.get_order(conn, order_id)
        options = delivery.NEXT_STATUS[order["status"]]
        if not options:
            print(f"Order is already {order['status']}.")
            return
        print("Current status:", order["status"])
        print("Next options:", ", ".join(options))
        new_status = input("Move to: ").strip().upper()
        delivery.update_status(conn, order_id, new_status)
        print("Updated to", new_status)
    except delivery.DeliveryError as e:
        print("Error:", e)


def track_order(conn):
    order_id = ask_int("Order id: ")
    if order_id is None:
        return
    try:
        order = delivery.get_order(conn, order_id)
        print(f"Order #{order['id']} - {order['status']}")
        if order["rider_id"]:
            rider = conn.execute("SELECT name FROM riders WHERE id = ?", (order["rider_id"],)).fetchone()
            print("Rider:", rider["name"])
        else:
            print("Rider: not assigned yet")
        if order["status"] not in ("DELIVERED", "CANCELLED"):
            print("Estimated time:", delivery.estimate_minutes(conn, order_id), "minutes")
    except delivery.DeliveryError as e:
        print("Error:", e)


def show_orders(conn):
    orders = delivery.get_all_orders(conn)
    if not orders:
        print("No orders yet.")
        return
    print(f"{'ID':<4}{'Customer':<10}{'Restaurant':<13}{'Status':<11}{'Total':<8}Rider")
    for o in orders:
        print(f"{o['id']:<4}{o['customer']:<10}{o['restaurant']:<13}{o['status']:<11}{o['total']:<8.0f}{o['rider']}")


def rider_status(conn):
    rider_id = ask_int("Rider id: ")
    if rider_id is None:
        return
    status = input("AVAILABLE or OFFLINE: ").strip().upper()
    try:
        delivery.set_rider_status(conn, rider_id, status)
        print("Rider status is now", status)
    except delivery.DeliveryError as e:
        print("Error:", e)


def main():
    conn = database.get_connection()
    database.seed_data(conn)
    actions = {
        "1": show_restaurants, "2": place_order, "3": update_status,
        "4": track_order, "5": show_orders, "6": rider_status,
    }
    while True:
        print(MENU)
        choice = input("Choose: ").strip()
        if choice == "0":
            print("Bye!")
            break
        action = actions.get(choice)
        if action:
            action(conn)
        else:
            print("Invalid choice, try again.")


if __name__ == "__main__":
    main()
