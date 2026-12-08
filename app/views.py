import calendar
from datetime import date
from decimal import Decimal, InvalidOperation

import pymysql
from flask import (
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from app import app
from app.database import connect


@app.route("/")
def index():
    today = date.today()
    connection = connect()
    try:
        with connection.cursor() as cursor:
            # Upcoming: confirmed orders that still have unfinished items, soonest
            # first. A past-due order stays at the top (marked Overdue on the page)
            # so it can't disappear from the home page.
            cursor.execute(
                """
                SELECT o.id, o.due_date, c.name AS customer_name
                FROM orders o
                JOIN customers c ON c.id = o.customer_id
                WHERE o.status = 'Confirmed'
                  AND EXISTS (
                      SELECT 1
                      FROM banner_items item
                      WHERE item.order_id = o.id
                        AND COALESCE(item.production_status, 'Queued')
                            NOT IN ('Completed', 'Cancelled')
                  )
                ORDER BY o.due_date, o.id
                LIMIT 10
                """
            )
            upcoming_orders = cursor.fetchall()

            # Recently completed: the last 6 confirmed orders whose items are all
            # finished, with at least one Completed (orders store no completion
            # time, so the due date is used as "most recent").
            cursor.execute(
                """
                SELECT o.id, o.due_date, c.name AS customer_name
                FROM orders o
                JOIN customers c ON c.id = o.customer_id
                WHERE o.status = 'Confirmed'
                  AND NOT EXISTS (
                      SELECT 1
                      FROM banner_items item
                      WHERE item.order_id = o.id
                        AND COALESCE(item.production_status, 'Queued')
                            NOT IN ('Completed', 'Cancelled')
                  )
                  AND EXISTS (
                      SELECT 1
                      FROM banner_items item
                      WHERE item.order_id = o.id
                        AND item.production_status = 'Completed'
                  )
                ORDER BY o.due_date DESC, o.id DESC
                LIMIT 6
                """
            )
            completed_orders = cursor.fetchall()
    finally:
        connection.close()

    return render_template(
        "index.html",
        today=today,
        upcoming_orders=upcoming_orders,
        completed_orders=completed_orders,
    )


def _customer_or_404(customer_id):
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT c.id, c.name, c.instagram_handle, c.phone, c.email,
                       EXISTS (
                           SELECT 1 FROM orders o WHERE o.customer_id = c.id
                       ) AS has_orders
                FROM customers c
                WHERE c.id = %s
                """,
                (customer_id,),
            )
            customer = cursor.fetchone()
    finally:
        connection.close()

    if customer is None:
        abort(404)
    return customer


def _customer_form_data(form):
    return {
        "name": form.get("name", ""),
        "instagram_handle": form.get("instagram_handle", ""),
        "phone": form.get("phone", ""),
        "email": form.get("email", ""),
    }


def _validate_customer(form_data):
    errors = {}
    if not form_data["name"].strip():
        errors["name"] = "Name is required."
    if not form_data["instagram_handle"].strip():
        errors["instagram_handle"] = "Instagram handle is required."
    return errors


def _normalize_customer(form_data):
    return {
        "name": form_data["name"].strip(),
        "instagram_handle": form_data["instagram_handle"].strip(),
        "phone": form_data["phone"].strip() or None,
        "email": form_data["email"].strip() or None,
    }


ORDER_ITEM_FIELDS = (
    "width",
    "height",
    "unit",
    "material",
    "quantity",
    "design_notes",
)
MAX_BANNER_ITEM_VALUE = Decimal("99999999.99")
MAX_BANNER_ITEM_DECIMAL_PLACES = 2
MAX_BANNER_ITEM_QUANTITY = 2147483647
MAX_BANNER_ITEM_UNIT_LENGTH = 20
MAX_BANNER_ITEM_MATERIAL_LENGTH = 255
MAX_TEXT_BYTES = 65535
PRODUCTION_STATUSES = (
    "Queued",
    "In Production",
    "Ready for Pickup/Delivery",
    "Completed",
    "Cancelled",
)


def _order_form_data(form):
    form_data = {
        "customer_id": form.get("customer_id", ""),
        "due_date": form.get("due_date", ""),
        "fulfillment_method": form.get("fulfillment_method", "Pickup"),
        "delivery_address": form.get("delivery_address", ""),
        "notes": form.get("notes", ""),
    }
    item_indexes = set()
    for key in form.keys():
        if key.startswith("items["):
            index = key[6:].split("]", 1)[0]
            if index.isdigit():
                item_indexes.add(int(index))

    items = [
        {
            field: form.get(f"items[{index}][{field}]", "")
            for field in ORDER_ITEM_FIELDS
        }
        for index in sorted(item_indexes)
    ]
    form_data["items"] = items
    return form_data


def _order_customers():
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, name, instagram_handle
                FROM customers
                ORDER BY name, id
                """
            )
            return cursor.fetchall()
    finally:
        connection.close()


def _validate_due_date(value, creating):
    due_date = value.strip()
    if not due_date:
        return None, "Due date is required."
    try:
        parsed_due_date = date.fromisoformat(due_date)
    except ValueError:
        return None, "Enter a valid due date."
    if creating and parsed_due_date < date.today():
        return None, "Due date cannot be in the past."
    return parsed_due_date, None


def _validate_order(form_data, creating):
    errors = {"items": [{} for _ in form_data["items"]]}
    customer_id = form_data["customer_id"].strip()
    if not customer_id:
        errors["customer_id"] = "Customer is required."
    else:
        try:
            parsed_customer_id = int(customer_id)
        except ValueError:
            parsed_customer_id = 0
        if parsed_customer_id <= 0:
            errors["customer_id"] = "Select a valid customer."
        else:
            connection = connect()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        "SELECT id FROM customers WHERE id = %s",
                        (parsed_customer_id,),
                    )
                    if cursor.fetchone() is None:
                        errors["customer_id"] = "Select an existing customer."
            finally:
                connection.close()

    _, due_date_error = _validate_due_date(form_data["due_date"], creating)
    if due_date_error:
        errors["due_date"] = due_date_error

    fulfillment_method = form_data["fulfillment_method"]
    if fulfillment_method not in ("Pickup", "Delivery"):
        errors["fulfillment_method"] = "Select Pickup or Delivery."
    elif (
        fulfillment_method == "Delivery"
        and not form_data["delivery_address"].strip()
    ):
        errors["delivery_address"] = "Delivery address is required for Delivery."

    for field, label in (
        ("delivery_address", "Delivery address"),
        ("notes", "Order notes"),
    ):
        if len(form_data[field].strip().encode("utf-8")) > MAX_TEXT_BYTES:
            errors[field] = (
                f"{label} cannot exceed {MAX_TEXT_BYTES:,} UTF-8 bytes."
            )

    if not form_data["items"]:
        errors["item_list"] = "Add at least one banner item."

    for index, item in enumerate(form_data["items"]):
        for field in ("width", "height", "quantity"):
            value = item[field].strip()
            try:
                number = Decimal(value)
            except InvalidOperation:
                number = None
            if field == "quantity":
                if (
                    number is None
                    or not number.is_finite()
                    or number <= 0
                    or number != number.to_integral_value()
                ):
                    errors["items"][index][field] = (
                        "Quantity must be a whole number greater than 0."
                    )
                elif number > MAX_BANNER_ITEM_QUANTITY:
                    errors["items"][index][field] = (
                        "Quantity cannot exceed "
                        f"{MAX_BANNER_ITEM_QUANTITY:,}."
                    )
                continue
            if number is None or not number.is_finite() or number <= 0:
                label = field.capitalize()
                errors["items"][index][field] = (
                    f"{label} must be a number greater than 0."
                )
            elif number > MAX_BANNER_ITEM_VALUE:
                errors["items"][index][field] = (
                    f"{field.capitalize()} cannot exceed "
                    f"{MAX_BANNER_ITEM_VALUE:,.2f}."
                )
            else:
                number_parts = number.as_tuple()
                extra_decimal_places = (
                    -number_parts.exponent - MAX_BANNER_ITEM_DECIMAL_PLACES
                )
                if extra_decimal_places > 0 and (
                    extra_decimal_places > len(number_parts.digits)
                    or any(number_parts.digits[-extra_decimal_places:])
                ):
                    errors["items"][index][field] = (
                        f"{field.capitalize()} cannot have more than "
                        f"{MAX_BANNER_ITEM_DECIMAL_PLACES} decimal places."
                    )
        if not item["unit"].strip():
            errors["items"][index]["unit"] = "Unit is required."
        elif len(item["unit"].strip()) > MAX_BANNER_ITEM_UNIT_LENGTH:
            errors["items"][index]["unit"] = (
                f"Unit must be {MAX_BANNER_ITEM_UNIT_LENGTH} characters or fewer."
            )
        if not item["material"].strip():
            errors["items"][index]["material"] = "Material is required."
        elif len(item["material"].strip()) > MAX_BANNER_ITEM_MATERIAL_LENGTH:
            errors["items"][index]["material"] = (
                "Material must be "
                f"{MAX_BANNER_ITEM_MATERIAL_LENGTH} characters or fewer."
            )
        if len(item["design_notes"].strip().encode("utf-8")) > MAX_TEXT_BYTES:
            errors["items"][index]["design_notes"] = (
                f"Design notes cannot exceed {MAX_TEXT_BYTES:,} UTF-8 bytes."
            )

    has_field_errors = any(
        value for field, value in errors.items() if field != "items"
    )
    if not has_field_errors and not any(errors["items"]):
        return {}
    return errors


def _normalize_order(form_data):
    return {
        "customer_id": int(form_data["customer_id"]),
        "due_date": date.fromisoformat(form_data["due_date"]),
        "fulfillment_method": form_data["fulfillment_method"],
        "delivery_address": form_data["delivery_address"].strip() or None,
        "notes": form_data["notes"].strip() or None,
        "items": [
            {
                "width": Decimal(item["width"].strip()),
                "height": Decimal(item["height"].strip()),
                "unit": item["unit"].strip(),
                "material": item["material"].strip(),
                "quantity": int(Decimal(item["quantity"].strip())),
                "design_notes": item["design_notes"].strip() or None,
            }
            for item in form_data["items"]
        ],
    }


def _insert_banner_items(cursor, order_id, items):
    cursor.executemany(
        """
        INSERT INTO banner_items
            (order_id, width, height, unit, material, quantity, design_notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """,
        [
            (
                order_id,
                item["width"],
                item["height"],
                item["unit"],
                item["material"],
                item["quantity"],
                item["design_notes"],
            )
            for item in items
        ],
    )


def _order_or_404(order_id):
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT o.id, o.customer_id, o.created_at, o.due_date, o.status,
                       o.fulfillment_method, o.delivery_address, o.notes,
                       c.name AS customer_name, c.instagram_handle
                FROM orders o
                JOIN customers c ON c.id = o.customer_id
                WHERE o.id = %s
                """,
                (order_id,),
            )
            order = cursor.fetchone()
            if order is not None:
                cursor.execute(
                    """
                    SELECT id, width, height, unit, material, quantity,
                           design_notes, production_status
                    FROM banner_items
                    WHERE order_id = %s
                    ORDER BY id
                    """,
                    (order_id,),
                )
                order["items"] = cursor.fetchall()
    finally:
        connection.close()

    if order is None:
        abort(404)
    return order


@app.route("/customers")
def customers_index():
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT c.id, c.name, c.instagram_handle, c.phone, c.email,
                       EXISTS (
                           SELECT 1 FROM orders o WHERE o.customer_id = c.id
                       ) AS has_orders
                FROM customers c
                ORDER BY c.name, c.id
                """
            )
            customers = cursor.fetchall()
    finally:
        connection.close()
    return render_template("customers/index.html", customers=customers)


@app.route("/customers/new", methods=["GET", "POST"])
def customer_new():
    if request.method == "GET":
        return render_template(
            "customers/form.html",
            title="New customer",
            form_data={},
            errors={},
        )

    form_data = _customer_form_data(request.form)
    errors = _validate_customer(form_data)
    if errors:
        return (
            render_template(
                "customers/form.html",
                title="New customer",
                form_data=form_data,
                errors=errors,
            ),
            400,
        )

    customer = _normalize_customer(form_data)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO customers (name, instagram_handle, phone, email)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    customer["name"],
                    customer["instagram_handle"],
                    customer["phone"],
                    customer["email"],
                ),
            )
            customer_id = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    flash("Customer created.", "success")
    return redirect(url_for("customer_detail", customer_id=customer_id))


@app.route("/customers/<int:customer_id>")
def customer_detail(customer_id):
    customer = _customer_or_404(customer_id)
    return render_template("customers/detail.html", customer=customer)


@app.route("/customers/<int:customer_id>/edit", methods=["GET", "POST"])
def customer_edit(customer_id):
    customer = _customer_or_404(customer_id)
    if request.method == "GET":
        return render_template(
            "customers/form.html",
            title="Edit customer",
            form_data=customer,
            errors={},
        )

    form_data = _customer_form_data(request.form)
    errors = _validate_customer(form_data)
    if errors:
        return (
            render_template(
                "customers/form.html",
                title="Edit customer",
                form_data=form_data,
                errors=errors,
            ),
            400,
        )

    updated_customer = _normalize_customer(form_data)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE customers
                SET name = %s, instagram_handle = %s, phone = %s, email = %s
                WHERE id = %s
                """,
                (
                    updated_customer["name"],
                    updated_customer["instagram_handle"],
                    updated_customer["phone"],
                    updated_customer["email"],
                    customer_id,
                ),
            )
        connection.commit()
    finally:
        connection.close()

    flash("Customer updated.", "success")
    return redirect(url_for("customer_detail", customer_id=customer_id))


@app.route("/customers/<int:customer_id>/delete", methods=["POST"])
def customer_delete(customer_id):
    _customer_or_404(customer_id)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            try:
                cursor.execute(
                    "DELETE FROM customers WHERE id = %s",
                    (customer_id,),
                )
            except pymysql.err.IntegrityError:
                connection.rollback()
                flash("Customers with orders cannot be deleted.", "error")
                return redirect(
                    url_for("customer_detail", customer_id=customer_id)
                )
            if cursor.rowcount == 0:
                abort(404)
        connection.commit()
    finally:
        connection.close()

    flash("Customer deleted.", "success")
    return redirect(url_for("customers_index"))


@app.route("/orders")
def orders_index():
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT o.id, o.due_date, o.status, o.fulfillment_method,
                       c.name AS customer_name
                FROM orders o
                JOIN customers c ON c.id = o.customer_id
                ORDER BY o.due_date, o.id
                """
            )
            orders = cursor.fetchall()
    finally:
        connection.close()
    return render_template("orders/index.html", orders=orders)


@app.route("/calendar")
def orders_calendar():
    month_value = request.args.get("month")
    if month_value:
        try:
            month_start = date.fromisoformat(f"{month_value}-01")
        except ValueError:
            abort(400, description="Month must use the YYYY-MM format.")
    else:
        month_start = date.today().replace(day=1)
    include_history = request.args.get("include_history") == "1"

    month_end = date(
        month_start.year,
        month_start.month,
        calendar.monthrange(month_start.year, month_start.month)[1],
    )
    if month_start.month == 1:
        previous_month = date(month_start.year - 1, 12, 1)
    else:
        previous_month = date(month_start.year, month_start.month - 1, 1)
    if month_start.month == 12:
        next_month = date(month_start.year + 1, 1, 1)
    else:
        next_month = date(month_start.year, month_start.month + 1, 1)

    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT o.id, o.due_date, c.name AS customer_name,
                       item.production_status
                FROM orders o
                JOIN customers c ON c.id = o.customer_id
                JOIN banner_items item ON item.order_id = o.id
                WHERE o.status IN ('Confirmed', 'Cancelled')
                  AND o.due_date BETWEEN %s AND %s
                ORDER BY o.due_date, o.id, item.id
                """,
                (month_start, month_end),
            )
            order_rows = cursor.fetchall()
    finally:
        connection.close()

    orders_by_id = {}
    for row in order_rows:
        order = orders_by_id.setdefault(
            row["id"],
            {
                "id": row["id"],
                "due_date": row["due_date"],
                "customer_name": row["customer_name"],
                "status_counts": {status: 0 for status in PRODUCTION_STATUSES},
            },
        )
        item_status = row["production_status"] or "Queued"
        order["status_counts"][item_status] += 1

    orders_by_date = {}
    for order in orders_by_id.values():
        active_item_count = sum(
            count
            for status, count in order["status_counts"].items()
            if status not in ("Completed", "Cancelled")
        )
        if not include_history and active_item_count == 0:
            continue
        order["status_counts"] = [
            (status, count)
            for status, count in order["status_counts"].items()
            if count
        ]
        orders_by_date.setdefault(order["due_date"], []).append(order)

    calendar_model = calendar.Calendar(firstweekday=6)
    return render_template(
        "orders/calendar.html",
        month_start=month_start,
        month_label=month_start.strftime("%B %Y"),
        previous_month=previous_month,
        next_month=next_month,
        include_history=include_history,
        weekday_names=[
            calendar.day_name[weekday]
            for weekday in calendar_model.iterweekdays()
        ],
        weeks=calendar_model.monthdatescalendar(
            month_start.year,
            month_start.month,
        ),
        orders_by_date=orders_by_date,
    )


@app.route("/orders/new", methods=["GET", "POST"])
def order_new():
    if request.method == "GET":
        return render_template(
            "orders/form.html",
            title="New Draft order",
            form_data={"fulfillment_method": "Pickup", "items": [{}]},
            errors={},
            customers=_order_customers(),
        )

    form_data = _order_form_data(request.form)
    errors = _validate_order(form_data, creating=True)
    customers = _order_customers()
    if errors:
        return (
            render_template(
                "orders/form.html",
                title="New Draft order",
                form_data=form_data,
                errors=errors,
                customers=customers,
            ),
            400,
        )

    order = _normalize_order(form_data)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO orders
                    (customer_id, due_date, status, fulfillment_method,
                     delivery_address, notes)
                VALUES (%s, %s, 'Draft', %s, %s, %s)
                """,
                (
                    order["customer_id"],
                    order["due_date"],
                    order["fulfillment_method"],
                    order["delivery_address"],
                    order["notes"],
                ),
            )
            order_id = cursor.lastrowid
            _insert_banner_items(cursor, order_id, order["items"])
        connection.commit()
    finally:
        connection.close()

    flash("Draft order created.", "success")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/orders/<int:order_id>")
def order_detail(order_id):
    order = _order_or_404(order_id)
    return render_template(
        "orders/detail.html",
        order=order,
        production_statuses=PRODUCTION_STATUSES,
    )


@app.route("/orders/<int:order_id>/confirm", methods=["POST"])
def order_confirm(order_id):
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT status FROM orders WHERE id = %s FOR UPDATE",
                (order_id,),
            )
            order = cursor.fetchone()
            if order is None:
                abort(404)
            if order["status"] != "Draft":
                abort(403)

            cursor.execute(
                "UPDATE orders SET status = 'Confirmed' WHERE id = %s",
                (order_id,),
            )
            cursor.execute(
                """
                UPDATE banner_items
                SET production_status = 'Queued'
                WHERE order_id = %s
                """,
                (order_id,),
            )
        connection.commit()
    finally:
        connection.close()

    flash("Order confirmed.", "success")
    return redirect(url_for("order_detail", order_id=order_id))


def _require_confirmed_order_for_update(cursor, order_id):
    cursor.execute(
        "SELECT status FROM orders WHERE id = %s FOR UPDATE",
        (order_id,),
    )
    order = cursor.fetchone()
    if order is None:
        abort(404)
    if order["status"] != "Confirmed":
        abort(403)


@app.route(
    "/orders/<int:order_id>/items/<int:item_id>/status",
    methods=["POST"],
)
def order_item_status_update(order_id, item_id):
    production_status = request.form.get("production_status", "")
    if production_status not in PRODUCTION_STATUSES:
        abort(400, description="Select a valid production status.")

    connection = connect()
    try:
        with connection.cursor() as cursor:
            _require_confirmed_order_for_update(cursor, order_id)

            cursor.execute(
                """
                SELECT id
                FROM banner_items
                WHERE id = %s AND order_id = %s
                FOR UPDATE
                """,
                (item_id, order_id),
            )
            if cursor.fetchone() is None:
                abort(404)

            cursor.execute(
                """
                UPDATE banner_items
                SET production_status = %s
                WHERE id = %s AND order_id = %s
                """,
                (production_status, item_id, order_id),
            )
        connection.commit()
    finally:
        connection.close()

    flash("Banner item status updated.", "success")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/orders/<int:order_id>/cancel", methods=["POST"])
def order_cancel(order_id):
    connection = connect()
    try:
        with connection.cursor() as cursor:
            _require_confirmed_order_for_update(cursor, order_id)

            cursor.execute(
                """
                UPDATE banner_items
                SET production_status = 'Cancelled'
                WHERE order_id = %s
                  AND COALESCE(production_status, 'Queued') <> 'Completed'
                """,
                (order_id,),
            )
            cursor.execute(
                """
                UPDATE orders
                SET status = 'Cancelled'
                WHERE id = %s AND status = 'Confirmed'
                """,
                (order_id,),
            )
        connection.commit()
    finally:
        connection.close()

    flash("Order cancelled.", "success")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/orders/<int:order_id>/edit", methods=["GET", "POST"])
def order_edit(order_id):
    order = _order_or_404(order_id)
    if order["status"] == "Confirmed":
        if request.method == "GET":
            return render_template(
                "orders/due_date_form.html",
                order=order,
                form_data={"due_date": order["due_date"].isoformat()},
                errors={},
            )

        due_date_value = request.form.get("due_date", "")
        due_date, due_date_error = _validate_due_date(
            due_date_value,
            creating=False,
        )
        errors = {}
        if due_date_error:
            errors["due_date"] = due_date_error

        if errors:
            return (
                render_template(
                    "orders/due_date_form.html",
                    order=order,
                    form_data={"due_date": due_date_value.strip()},
                    errors=errors,
                ),
                400,
            )

        connection = connect()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE orders
                    SET due_date = %s
                    WHERE id = %s AND status = 'Confirmed'
                    """,
                    (due_date, order_id),
                )
                if cursor.rowcount == 0:
                    cursor.execute(
                        """
                        SELECT id FROM orders
                        WHERE id = %s AND status = 'Confirmed'
                        """,
                        (order_id,),
                    )
                    if cursor.fetchone() is None:
                        abort(403)
            connection.commit()
        finally:
            connection.close()

        flash("Order due date updated.", "success")
        return redirect(url_for("order_detail", order_id=order_id))

    if order["status"] != "Draft":
        abort(403)

    if request.method == "GET":
        return render_template(
            "orders/form.html",
            title="Edit Draft order",
            form_data={
                "customer_id": str(order["customer_id"]),
                "due_date": order["due_date"].isoformat(),
                "fulfillment_method": order["fulfillment_method"],
                "delivery_address": order["delivery_address"] or "",
                "notes": order["notes"] or "",
                "items": [
                    {
                        field: str(item[field] or "")
                        for field in ORDER_ITEM_FIELDS
                    }
                    for item in order["items"]
                ],
            },
            errors={},
            customers=_order_customers(),
        )

    form_data = _order_form_data(request.form)
    errors = _validate_order(form_data, creating=False)
    customers = _order_customers()
    if errors:
        return (
            render_template(
                "orders/form.html",
                title="Edit Draft order",
                form_data=form_data,
                errors=errors,
                customers=customers,
            ),
            400,
        )

    updated_order = _normalize_order(form_data)
    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE orders
                SET customer_id = %s, due_date = %s, fulfillment_method = %s,
                    delivery_address = %s, notes = %s
                WHERE id = %s AND status = 'Draft'
                """,
                (
                    updated_order["customer_id"],
                    updated_order["due_date"],
                    updated_order["fulfillment_method"],
                    updated_order["delivery_address"],
                    updated_order["notes"],
                    order_id,
                ),
            )
            if cursor.rowcount == 0:
                cursor.execute(
                    "SELECT id FROM orders WHERE id = %s AND status = 'Draft'",
                    (order_id,),
                )
                if cursor.fetchone() is None:
                    abort(403)
            cursor.execute("DELETE FROM banner_items WHERE order_id = %s", (order_id,))
            _insert_banner_items(cursor, order_id, updated_order["items"])
        connection.commit()
    finally:
        connection.close()

    flash("Draft order updated.", "success")
    return redirect(url_for("order_detail", order_id=order_id))


@app.route("/orders/<int:order_id>/delete", methods=["POST"])
def order_delete(order_id):
    order = _order_or_404(order_id)
    if order["status"] != "Draft":
        flash("Only Draft orders can be deleted.", "error")
        return redirect(url_for("order_detail", order_id=order_id))

    connection = connect()
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "DELETE FROM orders WHERE id = %s AND status = 'Draft'",
                (order_id,),
            )
            if cursor.rowcount == 0:
                flash("Only Draft orders can be deleted.", "error")
                return redirect(url_for("order_detail", order_id=order_id))
        connection.commit()
    finally:
        connection.close()

    flash("Draft order deleted.", "success")
    return redirect(url_for("orders_index"))
