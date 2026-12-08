import os
import re
import unittest
from datetime import date, timedelta
from pathlib import Path

import pymysql

from app import app
from app.init_db import initialize_schema


ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_ENV = {
    "MYSQL_HOST": "TEST_MYSQL_HOST",
    "MYSQL_PORT": "TEST_MYSQL_PORT",
    "MYSQL_USER": "TEST_MYSQL_USER",
    "MYSQL_PASSWORD": "TEST_MYSQL_PASSWORD",
    "MYSQL_DATABASE": "TEST_MYSQL_DATABASE",
}


def test_database_config():
    missing = [env_name for env_name in TEST_DATABASE_ENV.values() if env_name not in os.environ]
    if missing:
        raise RuntimeError(
            "Set a dedicated MySQL test database before running order tests: "
            + ", ".join(missing)
        )

    config = {
        config_name: os.environ[env_name]
        for config_name, env_name in TEST_DATABASE_ENV.items()
    }
    config["MYSQL_PORT"] = int(config["MYSQL_PORT"])
    if not config["MYSQL_DATABASE"].lower().startswith("test_"):
        raise RuntimeError("TEST_MYSQL_DATABASE must start with 'test_' to protect other databases")
    return config


class OrderHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mysql_config = test_database_config()
        cls.app = app
        cls.app.config.update(cls.mysql_config, TESTING=True)
        cls.reset_test_schema()

    @classmethod
    def reset_test_schema(cls):
        connection = pymysql.connect(
            host=cls.mysql_config["MYSQL_HOST"],
            port=cls.mysql_config["MYSQL_PORT"],
            user=cls.mysql_config["MYSQL_USER"],
            password=cls.mysql_config["MYSQL_PASSWORD"],
            database=cls.mysql_config["MYSQL_DATABASE"],
            charset="utf8mb4",
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
                cursor.execute("DROP TABLE IF EXISTS banner_items")
                cursor.execute("DROP TABLE IF EXISTS orders")
                cursor.execute("DROP TABLE IF EXISTS customers")
                cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
                schema = (ROOT / "db" / "schema.sql").read_text(encoding="utf-8")
                for statement in schema.split(";"):
                    if statement.strip():
                        cursor.execute(statement)
            connection.commit()
        finally:
            connection.close()

    def setUp(self):
        self.client = self.app.test_client()

    def create_customer(self):
        response = self.client.post(
            "/customers/new",
            data={
                "name": "Order Test Customer",
                "instagram_handle": "@order-test",
                "phone": "",
                "email": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        return int(response.headers["Location"].rsplit("/", 1)[-1])

    def valid_order_data(self, customer_id):
        return {
            "customer_id": str(customer_id),
            "due_date": "2099-12-31",
            "fulfillment_method": "Pickup",
            "delivery_address": "",
            "notes": "Call when the order is ready.",
            "items[0][width]": "36.5",
            "items[0][height]": "18",
            "items[0][unit]": "in",
            "items[0][material]": "13oz vinyl",
            "items[0][quantity]": "2",
            "items[0][design_notes]": "Use the supplied logo.",
        }

    def create_order(self, customer_id, **overrides):
        data = self.valid_order_data(customer_id)
        data.update(overrides)
        response = self.client.post("/orders/new", data=data)
        self.assertEqual(response.status_code, 302)
        return int(response.headers["Location"].rsplit("/", 1)[-1])

    def create_order_with_item_count(self, customer_id, item_count):
        data = self.valid_order_data(customer_id)
        for index in range(1, item_count):
            data.update(
                {
                    f"items[{index}][width]": str(24 * index),
                    f"items[{index}][height]": str(12 * index),
                    f"items[{index}][unit]": "in",
                    f"items[{index}][material]": f"Test material {index}",
                    f"items[{index}][quantity]": "1",
                    f"items[{index}][design_notes]": f"Item {index} design.",
                }
            )
        response = self.client.post("/orders/new", data=data)
        self.assertEqual(response.status_code, 302)
        return int(response.headers["Location"].rsplit("/", 1)[-1])

    def confirm_order(self, order_id):
        response = self.client.post(f"/orders/{order_id}/confirm")
        self.assertEqual(response.status_code, 302)

    def set_confirmed_order_due_date(self, order_id, due_date):
        response = self.client.post(
            f"/orders/{order_id}/edit",
            data={"due_date": due_date},
        )
        self.assertEqual(response.status_code, 302)

    def set_order_item_status(self, order_id, status):
        self.set_order_item_statuses(order_id, [status])

    def set_order_item_statuses(self, order_id, statuses):
        connection = pymysql.connect(
            host=self.mysql_config["MYSQL_HOST"],
            port=self.mysql_config["MYSQL_PORT"],
            user=self.mysql_config["MYSQL_USER"],
            password=self.mysql_config["MYSQL_PASSWORD"],
            database=self.mysql_config["MYSQL_DATABASE"],
            charset="utf8mb4",
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM banner_items WHERE order_id = %s ORDER BY id",
                    (order_id,),
                )
                item_ids = [row[0] for row in cursor.fetchall()]
                self.assertEqual(len(item_ids), len(statuses))
                cursor.execute(
                    """
                    UPDATE banner_items
                    SET production_status = %s
                    WHERE id = %s
                    """,
                    (statuses[0], item_ids[0]),
                )
                for item_id, status in zip(item_ids[1:], statuses[1:]):
                    cursor.execute(
                        """
                        UPDATE banner_items
                        SET production_status = %s
                        WHERE id = %s
                        """,
                        (status, item_id),
                    )
            connection.commit()
        finally:
            connection.close()

    def read_order_state(self, order_id):
        connection = pymysql.connect(
            host=self.mysql_config["MYSQL_HOST"],
            port=self.mysql_config["MYSQL_PORT"],
            user=self.mysql_config["MYSQL_USER"],
            password=self.mysql_config["MYSQL_PASSWORD"],
            database=self.mysql_config["MYSQL_DATABASE"],
            charset="utf8mb4",
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT status FROM orders WHERE id = %s",
                    (order_id,),
                )
                order_status = cursor.fetchone()[0]
                cursor.execute(
                    """
                    SELECT id, production_status
                    FROM banner_items
                    WHERE order_id = %s
                    ORDER BY id
                    """,
                    (order_id,),
                )
                item_states = cursor.fetchall()
            return order_status, item_states
        finally:
            connection.close()

    def test_existing_order_database_is_migrated_to_production_queue(self):
        customer_id = self.create_customer()
        order_id = self.create_order(customer_id)
        connection = pymysql.connect(
            host=self.mysql_config["MYSQL_HOST"],
            port=self.mysql_config["MYSQL_PORT"],
            user=self.mysql_config["MYSQL_USER"],
            password=self.mysql_config["MYSQL_PASSWORD"],
            database=self.mysql_config["MYSQL_DATABASE"],
            charset="utf8mb4",
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE orders SET status = 'Confirmed' WHERE id = %s",
                    (order_id,),
                )
                cursor.execute(
                    "ALTER TABLE orders "
                    "MODIFY status ENUM('Draft', 'Confirmed') NOT NULL DEFAULT 'Draft'"
                )
                cursor.execute(
                    "ALTER TABLE banner_items "
                    "MODIFY quantity DECIMAL(10, 2) NOT NULL"
                )
                cursor.execute(
                    "ALTER TABLE banner_items DROP COLUMN production_status"
                )
            connection.commit()
        finally:
            connection.close()

        initialize_schema()

        connection = pymysql.connect(
            host=self.mysql_config["MYSQL_HOST"],
            port=self.mysql_config["MYSQL_PORT"],
            user=self.mysql_config["MYSQL_USER"],
            password=self.mysql_config["MYSQL_PASSWORD"],
            database=self.mysql_config["MYSQL_DATABASE"],
            charset="utf8mb4",
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT DATA_TYPE
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE()
                      AND TABLE_NAME = 'banner_items'
                      AND COLUMN_NAME = 'quantity'
                    """
                )
                quantity_type = cursor.fetchone()[0]
                cursor.execute(
                    """
                    SELECT COLUMN_TYPE
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE()
                      AND TABLE_NAME = 'orders'
                      AND COLUMN_NAME = 'status'
                    """
                )
                order_status_type = cursor.fetchone()[0]
                cursor.execute(
                    """
                    SELECT quantity, production_status
                    FROM banner_items
                    WHERE order_id = %s
                    """,
                    (order_id,),
                )
                quantity, production_status = cursor.fetchone()
        finally:
            connection.close()

        self.assertEqual(
            (quantity_type, quantity, production_status),
            ("int", 2, "Queued"),
        )
        self.assertIn("'Cancelled'", order_status_type)

    def test_owner_can_create_draft_order_with_existing_customer_and_multiple_items(self):
        customer_id = self.create_customer()
        data = self.valid_order_data(customer_id)
        data.update(
            {
                "items[1][width]": "24",
                "items[1][height]": "12",
                "items[1][unit]": "cm",
                "items[1][material]": "mesh",
                "items[1][quantity]": "1",
                "items[1][design_notes]": "Second banner design.",
            }
        )

        response = self.client.post("/orders/new", data=data, follow_redirects=True)

        self.assertEqual(
            (
                response.status_code,
                b"Order Test Customer" in response.data,
                b"Draft" in response.data,
                b"36.5" in response.data,
                b"13oz vinyl" in response.data,
                b"Second banner design." in response.data,
                b"Call when the order is ready." in response.data,
            ),
            (200, True, True, True, True, True, True),
        )

    def test_owner_can_confirm_draft_order_and_queue_all_items(self):
        customer_id = self.create_customer()
        data = self.valid_order_data(customer_id)
        data.update(
            {
                "items[1][width]": "24",
                "items[1][height]": "12",
                "items[1][unit]": "cm",
                "items[1][material]": "mesh",
                "items[1][quantity]": "1",
                "items[1][design_notes]": "Second banner design.",
            }
        )
        create_response = self.client.post("/orders/new", data=data)
        order_id = int(create_response.headers["Location"].rsplit("/", 1)[-1])

        response = self.client.post(
            f"/orders/{order_id}/confirm",
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Status: Confirmed", response.data)
        order_status, item_states = self.read_order_state(order_id)
        self.assertEqual(order_status, "Confirmed")
        self.assertEqual(
            [status for _, status in item_states],
            ["Queued", "Queued"],
        )

    def test_confirmed_items_can_skip_forward_and_move_backward_independently(self):
        customer_id = self.create_customer()
        order_id = self.create_order_with_item_count(customer_id, item_count=2)
        draft_detail = self.client.get(f"/orders/{order_id}")
        self.confirm_order(order_id)
        _, item_states = self.read_order_state(order_id)
        item_ids = [item_id for item_id, _ in item_states]
        confirmed_detail = self.client.get(f"/orders/{order_id}")

        self.assertNotIn(b'name="production_status"', draft_detail.data)
        for status in (
            "Queued",
            "In Production",
            "Ready for Pickup/Delivery",
            "Completed",
            "Cancelled",
        ):
            self.assertIn(
                f'value="{status}"'.encode(),
                confirmed_detail.data,
            )

        skip_response = self.client.post(
            f"/orders/{order_id}/items/{item_ids[0]}/status",
            data={"production_status": "Ready for Pickup/Delivery"},
        )
        self.assertEqual(skip_response.status_code, 302)
        _, item_states = self.read_order_state(order_id)
        self.assertEqual(
            [status for _, status in item_states],
            ["Ready for Pickup/Delivery", "Queued"],
        )

        complete_response = self.client.post(
            f"/orders/{order_id}/items/{item_ids[0]}/status",
            data={"production_status": "Completed"},
        )
        self.assertEqual(complete_response.status_code, 302)
        _, item_states = self.read_order_state(order_id)
        self.assertEqual(
            [status for _, status in item_states],
            ["Completed", "Queued"],
        )

        reverse_response = self.client.post(
            f"/orders/{order_id}/items/{item_ids[0]}/status",
            data={"production_status": "In Production"},
        )
        self.assertEqual(reverse_response.status_code, 302)
        cancel_item_response = self.client.post(
            f"/orders/{order_id}/items/{item_ids[1]}/status",
            data={"production_status": "Cancelled"},
        )
        self.assertEqual(cancel_item_response.status_code, 302)
        _, item_states = self.read_order_state(order_id)
        self.assertEqual(
            [status for _, status in item_states],
            ["In Production", "Cancelled"],
        )

        invalid_response = self.client.post(
            f"/orders/{order_id}/items/{item_ids[0]}/status",
            data={"production_status": "Invalid"},
        )
        self.assertEqual(invalid_response.status_code, 400)
        self.assertIn(b"Select a valid production status.", invalid_response.data)

    def test_order_cancellation_preserves_completed_items_and_retains_history(self):
        customer_id = self.create_customer()
        order_id = self.create_order_with_item_count(customer_id, item_count=3)
        self.confirm_order(order_id)
        self.set_order_item_statuses(
            order_id,
            ["Completed", "In Production", "Cancelled"],
        )
        detail_before_cancel = self.client.get(f"/orders/{order_id}")

        response = self.client.post(
            f"/orders/{order_id}/cancel",
            follow_redirects=True,
        )

        self.assertIn(b"Cancel order", detail_before_cancel.data)
        self.assertIn(b"confirm(", detail_before_cancel.data)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Status: Cancelled", response.data)
        order_status, item_states = self.read_order_state(order_id)
        self.assertEqual(order_status, "Cancelled")
        self.assertEqual(
            [status for _, status in item_states],
            ["Completed", "Cancelled", "Cancelled"],
        )

        home_response = self.client.get("/")
        calendar_response = self.client.get("/calendar?month=2099-12")
        history_response = self.client.get(
            "/calendar?month=2099-12&include_history=1"
        )
        self.assertEqual(home_response.status_code, 200)
        self.assertNotIn(
            f'href="/orders/{order_id}"'.encode(),
            home_response.data,
        )
        self.assertEqual(calendar_response.status_code, 200)
        self.assertNotIn(
            f'href="/orders/{order_id}"'.encode(),
            calendar_response.data,
        )
        self.assertEqual(history_response.status_code, 200)
        self.assertIn(
            f'href="/orders/{order_id}"'.encode(),
            history_response.data,
        )

        delete_response = self.client.post(
            f"/orders/{order_id}/delete",
            follow_redirects=True,
        )
        self.assertIn(
            b"Only Draft orders can be deleted.",
            delete_response.data,
        )
        self.assertEqual(self.read_order_state(order_id)[0], "Cancelled")

    def test_calendar_shows_confirmed_orders_for_selected_month_and_links_to_details(self):
        customer_id = self.create_customer()
        active_order_id = self.create_order(
            customer_id,
            due_date="2099-12-15",
        )
        self.confirm_order(active_order_id)
        draft_order_id = self.create_order(
            customer_id,
            due_date="2099-12-20",
        )
        outside_order_id = self.create_order(
            customer_id,
            due_date="2099-11-30",
        )
        self.confirm_order(outside_order_id)

        orders_page = self.client.get("/orders")
        response = self.client.get("/calendar?month=2099-12")

        self.assertIn(b'href="/calendar"', orders_page.data)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"December 2099", response.data)
        self.assertIn(f'href="/orders/{active_order_id}"'.encode(), response.data)
        self.assertNotIn(f'href="/orders/{draft_order_id}"'.encode(), response.data)
        self.assertNotIn(f'href="/orders/{outside_order_id}"'.encode(), response.data)
        details_response = self.client.get(f"/orders/{active_order_id}")
        self.assertEqual(details_response.status_code, 200)

    def test_calendar_hides_completed_and_cancelled_history_by_default(self):
        customer_id = self.create_customer()
        completed_order_id = self.create_order(
            customer_id,
            due_date="2099-12-10",
        )
        self.confirm_order(completed_order_id)
        self.set_order_item_status(completed_order_id, "Completed")
        cancelled_order_id = self.create_order(
            customer_id,
            due_date="2099-12-11",
        )
        self.confirm_order(cancelled_order_id)
        self.set_order_item_status(cancelled_order_id, "Cancelled")

        active_response = self.client.get("/calendar?month=2099-12")
        history_response = self.client.get(
            "/calendar?month=2099-12&include_history=1"
        )

        self.assertEqual(active_response.status_code, 200)
        self.assertNotIn(
            f'href="/orders/{completed_order_id}"'.encode(),
            active_response.data,
        )
        self.assertNotIn(
            f'href="/orders/{cancelled_order_id}"'.encode(),
            active_response.data,
        )
        self.assertIn(
            f'href="/orders/{completed_order_id}"'.encode(),
            history_response.data,
        )
        self.assertIn(
            f'href="/orders/{cancelled_order_id}"'.encode(),
            history_response.data,
        )
        self.assertIn(b"include_history=1", history_response.data)

    def test_calendar_summarizes_mixed_item_statuses_once_per_order(self):
        customer_id = self.create_customer()
        data = self.valid_order_data(customer_id)
        data.update(
            {
                "due_date": "2099-12-12",
                "items[1][width]": "24",
                "items[1][height]": "12",
                "items[1][unit]": "cm",
                "items[1][material]": "mesh",
                "items[1][quantity]": "1",
                "items[1][design_notes]": "Second banner design.",
                "items[2][width]": "48",
                "items[2][height]": "24",
                "items[2][unit]": "in",
                "items[2][material]": "blockout vinyl",
                "items[2][quantity]": "1",
                "items[2][design_notes]": "Third banner design.",
            }
        )
        create_response = self.client.post("/orders/new", data=data)
        order_id = int(create_response.headers["Location"].rsplit("/", 1)[-1])
        self.confirm_order(order_id)
        self.set_order_item_statuses(
            order_id,
            ["Queued", "In Production", "Completed"],
        )

        response = self.client.get("/calendar?month=2099-12")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.count(f'href="/orders/{order_id}"'.encode()), 1)
        self.assertIn(b"Queued: 1", response.data)
        self.assertIn(b"In Production: 1", response.data)
        self.assertIn(b"Completed: 1", response.data)

    def home_section_order_ids(self, response, section_id, next_section_id=None):
        section = response.data.split(f'id="{section_id}"'.encode(), 1)[1]
        if next_section_id:
            section = section.split(f'id="{next_section_id}"'.encode(), 1)[0]
        return [
            int(order_id)
            for order_id in re.findall(rb'href="/orders/(\d+)"', section)
        ]

    def test_home_keeps_past_due_open_orders_at_top_of_upcoming(self):
        # The home page lists every order, so start from an empty database.
        self.reset_test_schema()
        customer_id = self.create_customer()
        yesterday = (date.today() - timedelta(days=1)).isoformat()

        queued_order_id = self.create_order(customer_id)
        self.confirm_order(queued_order_id)
        self.set_confirmed_order_due_date(queued_order_id, yesterday)
        self.set_order_item_status(queued_order_id, None)

        cancelled_order_id = self.create_order(customer_id)
        self.confirm_order(cancelled_order_id)
        self.set_confirmed_order_due_date(cancelled_order_id, yesterday)
        self.set_order_item_status(cancelled_order_id, "Cancelled")

        response = self.client.get("/")
        upcoming_ids = self.home_section_order_ids(
            response, "upcoming-orders", "completed-orders"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(upcoming_ids[0], queued_order_id)
        self.assertNotIn(cancelled_order_id, upcoming_ids)
        self.assertIn(b"Overdue", response.data)
        self.assertNotIn(b'id="overdue-orders"', response.data)
        self.assertNotIn(b"Fresh Coffee", response.data)

    def test_home_lists_last_six_completed_orders_most_recent_first(self):
        # The home page lists every order, so start from an empty database.
        self.reset_test_schema()
        customer_id = self.create_customer()
        today = date.today()

        completed_order_ids = []
        for days_ago in range(8, 0, -1):
            order_id = self.create_order(customer_id)
            self.confirm_order(order_id)
            self.set_confirmed_order_due_date(
                order_id,
                (today - timedelta(days=days_ago)).isoformat(),
            )
            self.set_order_item_status(order_id, "Completed")
            completed_order_ids.append(order_id)

        partly_done_order_id = self.create_order_with_item_count(customer_id, 2)
        self.confirm_order(partly_done_order_id)
        self.set_order_item_statuses(partly_done_order_id, ["Completed", "Queued"])

        all_cancelled_order_id = self.create_order(customer_id)
        self.confirm_order(all_cancelled_order_id)
        self.set_order_item_status(all_cancelled_order_id, "Cancelled")

        response = self.client.get("/")
        completed_ids = self.home_section_order_ids(response, "completed-orders")
        upcoming_ids = self.home_section_order_ids(
            response, "upcoming-orders", "completed-orders"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(completed_ids, list(reversed(completed_order_ids))[:6])
        self.assertNotIn(partly_done_order_id, completed_ids)
        self.assertIn(partly_done_order_id, upcoming_ids)
        self.assertNotIn(all_cancelled_order_id, completed_ids)
        for order_id in completed_order_ids:
            self.assertNotIn(order_id, upcoming_ids)

    def test_home_lists_ten_open_orders_in_due_date_order(self):
        # The home page lists every order, so start from an empty database.
        self.reset_test_schema()
        customer_id = self.create_customer()
        today = date.today()

        overdue_order_id = self.create_order(customer_id)
        self.confirm_order(overdue_order_id)
        self.set_confirmed_order_due_date(
            overdue_order_id,
            (today - timedelta(days=1)).isoformat(),
        )
        due_today_id = self.create_order(
            customer_id,
            due_date=today.isoformat(),
        )
        self.confirm_order(due_today_id)
        expected_order_ids = [overdue_order_id, due_today_id]

        for day_offset in range(1, 13):
            order_id = self.create_order(
                customer_id,
                due_date=(today + timedelta(days=day_offset)).isoformat(),
            )
            self.confirm_order(order_id)
            if day_offset <= 8:
                expected_order_ids.append(order_id)

        draft_order_id = self.create_order(
            customer_id,
            due_date=(today + timedelta(days=1)).isoformat(),
        )

        response = self.client.get("/")
        listed_order_ids = self.home_section_order_ids(
            response, "upcoming-orders", "completed-orders"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(listed_order_ids, expected_order_ids)
        self.assertEqual(len(listed_order_ids), 10)
        self.assertNotIn(draft_order_id, listed_order_ids)
        self.assertIn(b"Due today", response.data)

    def test_owner_can_edit_a_draft_order_and_its_banner_items(self):
        customer_id = self.create_customer()
        order_id = self.create_order(customer_id)

        response = self.client.post(
            f"/orders/{order_id}/edit",
            data={
                **self.valid_order_data(customer_id),
                "due_date": "2099-11-30",
                "fulfillment_method": "Delivery",
                "delivery_address": "123 Banner Street",
                "notes": "Updated order notes.",
                "items[0][width]": "48",
                "items[0][height]": "24",
                "items[0][unit]": "in",
                "items[0][material]": "blockout vinyl",
                "items[0][quantity]": "3",
                "items[0][design_notes]": "Updated design.",
            },
            follow_redirects=True,
        )

        self.assertEqual(
            (
                response.status_code,
                b"2099-11-30" in response.data,
                b"Delivery" in response.data,
                b"123 Banner Street" in response.data,
                b"Updated order notes." in response.data,
                b"blockout vinyl" in response.data,
                b"Updated design." in response.data,
            ),
            (200, True, True, True, True, True, True),
        )

    def test_confirmed_order_due_date_can_be_changed_through_its_form(self):
        customer_id = self.create_customer()
        order_id = self.create_order(customer_id, due_date="2099-12-10")
        self.confirm_order(order_id)
        self.set_order_item_status(order_id, "In Production")

        details_response = self.client.get(f"/orders/{order_id}")
        form_response = self.client.get(f"/orders/{order_id}/edit")
        response = self.client.post(
            f"/orders/{order_id}/edit",
            data={"due_date": "2099-12-20"},
            follow_redirects=True,
        )

        self.assertIn(b"Change due date", details_response.data)
        self.assertEqual(form_response.status_code, 200)
        self.assertIn(b"Change due date", form_response.data)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Due: 2099-12-20", response.data)
        self.assertIn(b"In Production", response.data)

    def test_confirmed_order_due_date_form_rejects_invalid_date_and_retains_it(self):
        customer_id = self.create_customer()
        order_id = self.create_order(customer_id)
        self.confirm_order(order_id)

        response = self.client.post(
            f"/orders/{order_id}/edit",
            data={"due_date": "not-a-date"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Enter a valid due date.", response.data)
        self.assertIn(b'value="not-a-date"', response.data)

    def test_invalid_order_and_item_values_are_rejected_and_retained(self):
        customer_id = self.create_customer()
        data = self.valid_order_data(customer_id)
        data.update(
            {
                "fulfillment_method": "Delivery",
                "delivery_address": "",
                "items[0][width]": "0",
                "items[0][height]": "wide",
                "items[0][unit]": "",
                "items[0][material]": "",
                "items[0][quantity]": "-2",
            }
        )

        response = self.client.post("/orders/new", data=data)

        self.assertEqual(
            (
                response.status_code,
                b"Width must be a number greater than 0." in response.data,
                b"Height must be a number greater than 0." in response.data,
                b"Unit is required." in response.data,
                b"Material is required." in response.data,
                b"Quantity must be a whole number greater than 0." in response.data,
                b"Delivery address is required for Delivery." in response.data,
                b'value="0"' in response.data,
                b'value="wide"' in response.data,
                b'value="-2"' in response.data,
                b"blockout vinyl" in response.data,
            ),
            (400, True, True, True, True, True, True, True, True, True, False),
        )

    def test_fractional_quantity_is_rejected_and_retained(self):
        customer_id = self.create_customer()
        data = self.valid_order_data(customer_id)
        data["items[0][quantity]"] = "2.5"

        response = self.client.post("/orders/new", data=data)

        self.assertEqual(
            (
                response.status_code,
                b"Quantity must be a whole number greater than 0." in response.data,
                b'value="2.5"' in response.data,
            ),
            (400, True, True),
        )

    def test_values_exceeding_database_limits_are_rejected_and_retained(self):
        customer_id = self.create_customer()
        unit = "u" * 21
        material = "m" * 256
        delivery_address = "a" * 65536
        order_notes = "n" * 65536
        design_notes = "d" * 65536
        data = self.valid_order_data(customer_id)
        data.update(
            {
                "fulfillment_method": "Delivery",
                "delivery_address": delivery_address,
                "notes": order_notes,
                "items[0][width]": "100000000",
                "items[0][height]": "1.234",
                "items[0][unit]": unit,
                "items[0][material]": material,
                "items[0][design_notes]": design_notes,
            }
        )

        response = self.client.post("/orders/new", data=data)

        self.assertEqual(
            (
                response.status_code,
                b"Width cannot exceed 99,999,999.99." in response.data,
                b"Height cannot have more than 2 decimal places." in response.data,
                b"Unit must be 20 characters or fewer." in response.data,
                b"Material must be 255 characters or fewer." in response.data,
                b"Delivery address cannot exceed 65,535 UTF-8 bytes." in response.data,
                b"Order notes cannot exceed 65,535 UTF-8 bytes." in response.data,
                b"Design notes cannot exceed 65,535 UTF-8 bytes." in response.data,
                b'value="100000000"' in response.data,
                b'value="1.234"' in response.data,
                unit.encode() in response.data,
                material.encode() in response.data,
                delivery_address.encode() in response.data,
                order_notes.encode() in response.data,
                design_notes.encode() in response.data,
            ),
            (
                400,
                True,
                True,
                True,
                True,
                True,
                True,
                True,
                True,
                True,
                True,
                True,
                True,
                True,
                True,
            ),
        )

    def test_customer_and_due_date_are_required_and_past_due_date_is_rejected(self):
        customer_id = self.create_customer()
        data = self.valid_order_data(customer_id)
        data.update({"customer_id": "", "due_date": ""})

        missing_fields_response = self.client.post("/orders/new", data=data)
        past_due_response = self.client.post(
            "/orders/new",
            data={
                **self.valid_order_data(customer_id),
                "due_date": "2000-01-01",
            },
        )

        self.assertEqual(
            (
                missing_fields_response.status_code,
                b"Customer is required." in missing_fields_response.data,
                b"Due date is required." in missing_fields_response.data,
                b' name="customer_id"' in missing_fields_response.data,
                b'value=""' in missing_fields_response.data,
                past_due_response.status_code,
                b"Due date cannot be in the past." in past_due_response.data,
                b'value="2000-01-01"' in past_due_response.data,
            ),
            (400, True, True, True, True, 400, True, True),
        )

    def test_order_requires_at_least_one_banner_item(self):
        customer_id = self.create_customer()
        data = self.valid_order_data(customer_id)
        data = {key: value for key, value in data.items() if not key.startswith("items[")}

        response = self.client.post("/orders/new", data=data)

        self.assertEqual(
            (
                response.status_code,
                b"Add at least one banner item." in response.data,
                b'value="2099-12-31"' in response.data,
            ),
            (400, True, True),
        )

    def test_draft_order_can_be_deleted(self):
        customer_id = self.create_customer()
        order_id = self.create_order(customer_id, notes="Delete this draft.")

        response = self.client.post(
            f"/orders/{order_id}/delete",
            follow_redirects=True,
        )

        self.assertEqual(
            (
                response.status_code,
                b"Draft order deleted." in response.data,
                b"Delete this draft." in self.client.get("/orders").data,
            ),
            (200, True, False),
        )

    def test_confirmed_order_cannot_be_deleted(self):
        customer_id = self.create_customer()
        order_id = self.create_order(customer_id, notes="Keep this order.")
        connection = pymysql.connect(
            host=self.mysql_config["MYSQL_HOST"],
            port=self.mysql_config["MYSQL_PORT"],
            user=self.mysql_config["MYSQL_USER"],
            password=self.mysql_config["MYSQL_PASSWORD"],
            database=self.mysql_config["MYSQL_DATABASE"],
            charset="utf8mb4",
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "UPDATE orders SET status = 'Confirmed' WHERE id = %s",
                    (order_id,),
                )
            connection.commit()
        finally:
            connection.close()

        response = self.client.post(
            f"/orders/{order_id}/delete",
            follow_redirects=True,
        )

        self.assertEqual(
            (
                response.status_code,
                b"Only Draft orders can be deleted." in response.data,
                b"Keep this order." in response.data,
            ),
            (200, True, True),
        )


if __name__ == "__main__":
    unittest.main()
