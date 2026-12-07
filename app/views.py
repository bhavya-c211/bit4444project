import pymysql
from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from app.database import connect


bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/about")
def about():
    return render_template("about.html")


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


def _save_customer(form_data):
    return {
        "name": form_data["name"].strip(),
        "instagram_handle": form_data["instagram_handle"].strip(),
        "phone": form_data["phone"].strip() or None,
        "email": form_data["email"].strip() or None,
    }


@bp.route("/customers")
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


@bp.route("/customers/new", methods=["GET", "POST"])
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

    customer = _save_customer(form_data)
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
    return redirect(url_for("main.customer_detail", customer_id=customer_id))


@bp.route("/customers/<int:customer_id>")
def customer_detail(customer_id):
    customer = _customer_or_404(customer_id)
    return render_template("customers/detail.html", customer=customer)


@bp.route("/customers/<int:customer_id>/edit", methods=["GET", "POST"])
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

    updated_customer = _save_customer(form_data)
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
            if cursor.rowcount == 0:
                abort(404)
        connection.commit()
    finally:
        connection.close()

    flash("Customer updated.", "success")
    return redirect(url_for("main.customer_detail", customer_id=customer_id))


@bp.route("/customers/<int:customer_id>/delete", methods=["POST"])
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
                    url_for("main.customer_detail", customer_id=customer_id)
                )
            if cursor.rowcount == 0:
                abort(404)
        connection.commit()
    finally:
        connection.close()

    flash("Customer deleted.", "success")
    return redirect(url_for("main.customers_index"))
