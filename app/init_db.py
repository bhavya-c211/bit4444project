from pathlib import Path

from app import app
from app.database import connect


ORDER_COLUMNS = {
    "created_at": "TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP",
    "due_date": "DATE NULL",
    "status": "ENUM('Draft', 'Confirmed', 'Cancelled') NOT NULL DEFAULT 'Draft'",
    "fulfillment_method": "ENUM('Pickup', 'Delivery') NOT NULL DEFAULT 'Pickup'",
    "delivery_address": "TEXT NULL",
    "notes": "TEXT NULL",
}
BANNER_ITEM_COLUMNS = {
    "production_status": (
        "ENUM('Queued', 'In Production', 'Ready for Pickup/Delivery', "
        "'Completed', 'Cancelled') NULL DEFAULT NULL"
    ),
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
                    """
                    SELECT COLUMN_TYPE
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE()
                      AND TABLE_NAME = 'orders'
                      AND COLUMN_NAME = 'status'
                    """
                )
                order_status_column = cursor.fetchone()
                if (
                    order_status_column is not None
                    and "'cancelled'" not in order_status_column["COLUMN_TYPE"].lower()
                ):
                    cursor.execute(
                        """
                        ALTER TABLE orders
                        MODIFY status
                            ENUM('Draft', 'Confirmed', 'Cancelled')
                            NOT NULL DEFAULT 'Draft'
                        """
                    )

                cursor.execute(
                    "UPDATE orders SET due_date = CURRENT_DATE WHERE due_date IS NULL"
                )
                cursor.execute(
                    "ALTER TABLE orders MODIFY due_date DATE NOT NULL"
                )

                cursor.execute(
                    """
                    SELECT COLUMN_NAME
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE()
                      AND TABLE_NAME = 'banner_items'
                    """
                )
                existing_item_columns = {
                    row["COLUMN_NAME"] for row in cursor.fetchall()
                }
                for column_name, definition in BANNER_ITEM_COLUMNS.items():
                    if column_name not in existing_item_columns:
                        cursor.execute(
                            f"ALTER TABLE banner_items ADD COLUMN "
                            f"`{column_name}` {definition}"
                        )

                cursor.execute(
                    """
                    UPDATE banner_items AS item
                    JOIN orders AS order_record
                      ON order_record.id = item.order_id
                    SET item.production_status = 'Queued'
                    WHERE order_record.status = 'Confirmed'
                      AND item.production_status IS NULL
                    """
                )

                cursor.execute(
                    """
                    SELECT DATA_TYPE
                    FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE()
                      AND TABLE_NAME = 'banner_items'
                      AND COLUMN_NAME = 'quantity'
                    """
                )
                quantity_column = cursor.fetchone()
                if (
                    quantity_column is not None
                    and quantity_column["DATA_TYPE"] != "int"
                ):
                    cursor.execute(
                        """
                        SELECT COUNT(*) AS fractional_count
                        FROM banner_items
                        WHERE quantity <> FLOOR(quantity)
                        """
                    )
                    fractional_count = cursor.fetchone()["fractional_count"]
                    if fractional_count:
                        raise RuntimeError(
                            "Cannot change banner item quantity to INT while "
                            f"{fractional_count} fractional quantity value(s) exist."
                        )
                    cursor.execute(
                        "ALTER TABLE banner_items MODIFY quantity INT NOT NULL"
                    )
            connection.commit()
        finally:
            connection.close()


if __name__ == "__main__":
    initialize_schema()
