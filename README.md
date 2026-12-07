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
