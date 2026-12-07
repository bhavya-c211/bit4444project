import os
import unittest
from pathlib import Path

import pymysql

from app import app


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
            "Set a dedicated MySQL test database before running customer tests: "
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


class CustomerHTTPTests(unittest.TestCase):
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

    def create_customer(self, name="Avery Signs", instagram_handle="@averysigns"):
        response = self.client.post(
            "/customers/new",
            data={
                "name": name,
                "instagram_handle": instagram_handle,
                "phone": "",
                "email": "",
            },
        )
        self.assertEqual(response.status_code, 302)
        return int(response.headers["Location"].rsplit("/", 1)[-1])

    def test_created_customer_can_be_viewed(self):
        response = self.client.post(
            "/customers/new",
            data={
                "name": "Avery Signs",
                "instagram_handle": "@averysigns",
                "phone": "",
                "email": "",
            },
            follow_redirects=True,
        )

        customer_list = self.client.get("/customers").data
        self.assertEqual(
            (
                response.status_code,
                b"Avery Signs" in response.data,
                b"@averysigns" in response.data,
                b"/customers" in customer_list,
            ),
            (200, True, True, True),
        )

    def test_missing_instagram_handle_is_rejected_without_losing_form_values(self):
        response = self.client.post(
            "/customers/new",
            data={
                "name": "  Avery Signs  ",
                "instagram_handle": " ",
                "phone": "555-0123",
                "email": "avery@example.com",
            },
        )

        self.assertEqual(
            (
                response.status_code,
                b"Instagram handle is required." in response.data,
                b'value="  Avery Signs  "' in response.data,
                b'value=" "' in response.data,
                b'value="555-0123"' in response.data,
                b'value="avery@example.com"' in response.data,
            ),
            (400, True, True, True, True, True),
        )

    def test_missing_customer_name_is_rejected_without_losing_instagram_handle(self):
        response = self.client.post(
            "/customers/new",
            data={
                "name": "",
                "instagram_handle": "@averysigns",
                "phone": "",
                "email": "",
            },
        )

        self.assertEqual(
            (
                response.status_code,
                b"Name is required." in response.data,
                b'value="@averysigns"' in response.data,
            ),
            (400, True, True),
        )

    def test_customer_can_be_edited_and_viewed_with_updated_details(self):
        customer_id = self.create_customer(
            name="Edit Target Customer",
            instagram_handle="@edit-target",
        )

        response = self.client.post(
            f"/customers/{customer_id}/edit",
            data={
                "name": "Avery Banner Studio",
                "instagram_handle": "@averybanners",
                "phone": "555-0199",
                "email": "hello@averybanners.example",
            },
            follow_redirects=True,
        )

        customer_list = self.client.get("/customers").data
        self.assertEqual(
            (
                response.status_code,
                all(
                    value in response.data
                    for value in (
                        b"Avery Banner Studio",
                        b"@averybanners",
                        b"555-0199",
                        b"hello@averybanners.example",
                    )
                ),
                b"Avery Banner Studio" in customer_list,
                b"Edit Target Customer" not in customer_list,
            ),
            (200, True, True, True),
        )

    def test_saving_unchanged_customer_details_succeeds(self):
        customer_id = self.create_customer()

        response = self.client.post(
            f"/customers/{customer_id}/edit",
            data={
                "name": "Avery Signs",
                "instagram_handle": "@averysigns",
                "phone": "",
                "email": "",
            },
            follow_redirects=True,
        )

        self.assertEqual(
            (response.status_code, b"Customer updated." in response.data),
            (200, True),
        )

    def test_customer_without_orders_can_be_deleted(self):
        customer_id = self.create_customer(
            name="Delete Target Customer",
            instagram_handle="@delete-target",
        )

        response = self.client.post(
            f"/customers/{customer_id}/delete",
            follow_redirects=True,
        )

        self.assertEqual(
            (
                response.status_code,
                b"Customer deleted." in response.data,
                b"Delete Target Customer" in self.client.get("/customers").data,
            ),
            (200, True, False),
        )

    def test_customer_with_orders_cannot_be_deleted(self):
        customer_id = self.create_customer(
            name="Retained Customer",
            instagram_handle="@retained-customer",
        )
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
                    "INSERT INTO orders (customer_id, due_date) VALUES (%s, CURRENT_DATE)",
                    (customer_id,),
                )
            connection.commit()
        finally:
            connection.close()

        response = self.client.post(
            f"/customers/{customer_id}/delete",
            follow_redirects=True,
        )

        self.assertEqual(
            (
                response.status_code,
                b"Customers with orders cannot be deleted." in response.data,
                b"Retained Customer" in response.data,
            ),
            (200, True, True),
        )


if __name__ == "__main__":
    unittest.main()
