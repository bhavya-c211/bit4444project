import os

from flask import Flask


app = Flask(__name__)
app.config.from_mapping(
    SECRET_KEY=os.environ.get("SECRET_KEY", "local-development-key"),
    MYSQL_HOST=os.environ.get("MYSQL_HOST", "127.0.0.1"),
    MYSQL_PORT=int(os.environ.get("MYSQL_PORT", "3306")),
    MYSQL_USER=os.environ.get("MYSQL_USER", "banner_orders"),
    MYSQL_PASSWORD=os.environ.get("MYSQL_PASSWORD", "banner_orders_dev"),
    MYSQL_DATABASE=os.environ.get("MYSQL_DATABASE", "banner_orders"),
)

from app import views
