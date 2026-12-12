import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database
import delivery


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        self.conn = database.get_connection(":memory:")
        database.seed_data(self.conn)

    def test_order_total(self):
        order_id = delivery.place_order(self.conn, 1, 1, {1: 2, 3: 1})  # 2 biryani + 1 lassi
        self.assertEqual(delivery.get_order(self.conn, order_id)["total"], 580)

    def test_empty_cart_rejected(self):
        with self.assertRaises(delivery.DeliveryError):
            delivery.place_order(self.conn, 1, 1, {})

    def test_item_from_other_restaurant_rejected(self):
        with self.assertRaises(delivery.DeliveryError):
            delivery.place_order(self.conn, 1, 1, {4: 1})  # pizza isn't at Spice Hub

    def test_bad_status_jump(self):
        order_id = delivery.place_order(self.conn, 1, 1, {1: 1})
        with self.assertRaises(delivery.DeliveryError):
            delivery.update_status(self.conn, order_id, "DELIVERED")

    def test_closest_rider_gets_order(self):
        order_id = delivery.place_order(self.conn, 1, 1, {1: 1})
        delivery.update_status(self.conn, order_id, "ACCEPTED")
        self.assertEqual(delivery.get_order(self.conn, order_id)["rider_id"], 1)  # Ravi

    def test_waiting_order_gets_rider_when_one_frees_up(self):
        delivery.set_rider_status(self.conn, 2, "OFFLINE")  # only Ravi online
        first = delivery.place_order(self.conn, 1, 1, {1: 1})
        second = delivery.place_order(self.conn, 1, 1, {2: 1})
        delivery.update_status(self.conn, first, "ACCEPTED")
        delivery.update_status(self.conn, second, "ACCEPTED")
        self.assertIsNone(delivery.get_order(self.conn, second)["rider_id"])
        delivery.update_status(self.conn, first, "CANCELLED")
        self.assertEqual(delivery.get_order(self.conn, second)["rider_id"], 1)


if __name__ == "__main__":
    unittest.main()
