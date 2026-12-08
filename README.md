# Custom Banner Order Management

**Video demo:** TBD

## Prerequisites

- Docker Desktop with Docker Compose enabled.

No Python dependencies are installed on the host. The Flask application and its dependencies run in the Python container.

## Run

Build and start the Flask application with its MySQL database:

```powershell
docker compose up --build -d app
```

Open [http://localhost:5005](http://localhost:5005). The customer directory is available at [http://localhost:5005/customers](http://localhost:5005/customers).

## Demo data

After the app is running, load the demo customers, orders, and banner items from `db/seed.sql`. This replaces any existing data. Due dates are relative to today, so the home page and calendar always show overdue, due-today, and upcoming orders.

```powershell
Get-Content db/seed.sql -Raw | docker compose exec -T database mysql -ubanner_orders -pbanner_orders_dev banner_orders
```

On macOS, Linux, or Git Bash:

```bash
docker compose exec -T database mysql -ubanner_orders -pbanner_orders_dev banner_orders < db/seed.sql
```

The database schema is in `db/schema.sql` (customers, orders, and banner items).

## Stop

Stop the application and database while keeping the local database volume:

```powershell
docker compose stop app database
```

## Tests

Run the Flask HTTP integration tests against a separate, isolated MySQL test database:

```powershell
docker compose --profile test run --build --rm tests
```

The test database is separate from the application database. Test setup recreates only its schema.
