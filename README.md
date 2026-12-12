# 🍔 Food Delivery Management System

A command-line-based Food Delivery Management System developed using Python and SQLite. This project simplifies the food ordering and delivery process by providing restaurant browsing, menu selection, order placement, delivery tracking, and automatic delivery rider assignment.

The system uses the Haversine formula to calculate geographical distances and assign the nearest available delivery rider. It also includes an order status management workflow, estimated delivery time calculation, and automated unit testing.

## Technologies Used
- Python
- SQLite
- SQL
- Unittest Framework

A command-line food delivery system written in Python using SQLite (no external dependencies).

Food Delivery Management System built with Python and SQLite. Features include restaurant browsing, menu management, customer orders, automatic nearest-rider assignment using the Haversine formula, delivery tracking, estimated delivery time, and automated unit testing.

## Features
- Browse restaurants and menus
- Place orders (validates cart, restaurant open status, and menu items)
- Order status workflow: `PLACED → ACCEPTED → PREPARING → READY → PICKED_UP → DELIVERED` (or `CANCELLED`)
- Automatic assignment of the closest available rider (haversine distance)
- Orders waiting for a rider are auto-assigned when a rider becomes free
- Order tracking with estimated delivery time
- Rider online/offline control

## Project structure
```
food-delivery-system/
├── main.py            # CLI menu
├── delivery.py        # business logic (orders, rider assignment, ETA)
├── database.py        # SQLite schema and sample data
├── tests/
│   └── test_delivery.py
└── screenshots/       # sample output
```

## Requirements
Python 3.8+ (standard library only).

## Run
```bash
python main.py
```
A `food.db` SQLite file is created on first run and seeded with sample data.

## Run tests
```bash
python -m unittest discover -s tests -v
```

## Sample output

**Browse menus and place an order**

![Menu and order](screenshots/output_1_menu_and_order.png)

**Update status, track, and list orders**

![Status and tracking](screenshots/output_2_status_track_orders.png)

**Unit tests**

![Unit tests](screenshots/output_3_unit_tests.png)
