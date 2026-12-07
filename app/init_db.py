from pathlib import Path

from app import app
from app.database import connect


ORDER_COLUMNS = {
    "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
    "due_date": "DATE NULL",
    "status": "ENUM('Draft', 'Confirmed') NOT NULL DEFAULT 'Draft'",
    "fulfillment_method": "ENUM('Pickup', 'Delivery') NOT NULL DEFAULT 'Pickup'",
    "delivery_address": "TEXT NULL",
    "notes": "TEXT NULL",
}


def initialize_schema():
    schema_path = Path(app.root_path).parent / "db" / "schema.sql"
    with open(schema_path, encoding="utf-8") as schema_file:
        statements = [statement.strip() for statement in schema_file.read().split(";")]

    with app.app_context():
        connection = connect()
        try:
            with connection.cursor() as cursor:
                for statement in statements:
                    if statement:
                        cursor.execute(statement)

                cursor.execute(
                    """
                    SELECT COLUMN_NAME
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'orders'
                    """
                )
                existing_columns = {
                    row["COLUMN_NAME"] for row in cursor.fetchall()
                }
                for column_name, definition in ORDER_COLUMNS.items():
                    if column_name not in existing_columns:
                        cursor.execute(
                            f"ALTER TABLE orders ADD COLUMN `{column_name}` {definition}"
                        )

                cursor.execute(
                    "UPDATE orders SET due_date = CURRENT_DATE WHERE due_date IS NULL"
                )
                cursor.execute(
                    "ALTER TABLE orders MODIFY due_date DATE NOT NULL"
                )
            connection.commit()
        finally:
            connection.close()


if __name__ == "__main__":
    initialize_schema()
