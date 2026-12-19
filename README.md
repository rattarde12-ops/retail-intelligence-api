# Retail Intelligence API

A containerized REST API for querying retail inventory and sales data. This project demonstrates a small, layered FastAPI service backed by PostgreSQL, with request validation, SQLAlchemy queries, repeatable database initialization, and isolated API tests.

## Live Deployment

The application is deployed on Render and uses a PostgreSQL database.

- Live API: [https://retail-intelligence-api-yuhv.onrender.com](https://retail-intelligence-api-yuhv.onrender.com)
- Interactive Swagger Documentation: [https://retail-intelligence-api-yuhv.onrender.com/docs](https://retail-intelligence-api-yuhv.onrender.com/docs)

## Features

- Retail summary: product/order counts, non-cancelled revenue, and pending-order count.
- Low-stock reporting with a configurable exclusive stock threshold.
- Top-product rankings based on order-item quantities, excluding cancelled orders.
- Pydantic response validation and interactive OpenAPI documentation.
- PostgreSQL initialization through Docker Compose and rollback-isolated test fixtures.

## Technology

- Python 3.13
- FastAPI and Pydantic v2
- PostgreSQL 17
- SQLAlchemy 2.x with the synchronous `psycopg` 3 driver
- Docker and Docker Compose
- Pytest and HTTPX

## Project structure

```text
.
├── app/
│   ├── __init__.py
│   ├── api/
│   │   ├── __init__.py
│   │   └── routes.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── retail.py
│   ├── services/
│   │   ├── __init__.py
│   │   └── retail_service.py
│   ├── database.py
│   └── main.py
├── database/init.sql
├── tests/
│   ├── conftest.py
│   ├── test_health.py
│   └── test_retail.py
├── Dockerfile
├── compose.yaml
├── .dockerignore
├── .gitignore
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

- `app/api/routes.py` declares the HTTP routes and injects a request-scoped database session.
- `app/schemas/retail.py` defines the Pydantic response models.
- `app/services/retail_service.py` contains the SQLAlchemy queries and retail calculations.
- `app/database.py` loads `DATABASE_URL`, creates the engine/session factory, and provides the session dependency.
- `database/init.sql` creates the PostgreSQL tables and inserts the sample products, orders, and order items.
- `tests/conftest.py` configures the separate test database and rolls back fixture data after each test.
- `requirements.txt` contains runtime dependencies; `requirements-dev.txt` adds test dependencies.

## Run with Docker Compose

### Prerequisites

- Docker Desktop installed and running, with the `docker compose` command available.
- Host ports `8000` and `5433` available.

From the project root in Windows PowerShell, generate a password for this run and start the services:

```powershell
$env:POSTGRES_PASSWORD = [guid]::NewGuid().ToString("N")
docker compose up --build -d
```

Keep the password in your environment; do not commit it to source control. For an existing `postgres_data` volume, use the same password that was set when that database was initialized.

Check the containers:

```powershell
docker compose ps
```

The API waits for PostgreSQL's health check before starting. The Compose database runs on host port `5433` and the API on host port `8000`. On the first initialization of an empty database volume, the official PostgreSQL image executes `database/init.sql`.

Open the interactive Swagger UI at [http://localhost:8000/docs](http://localhost:8000/docs).

## API endpoints

All endpoints use `GET`. Successful requests return HTTP `200`; invalid query parameters return HTTP `422`.

### `GET /health`

Returns the API health response:

```json
{
  "status": "healthy"
}
```

This endpoint reports API health; it does not perform a database connectivity check.

### `GET /api/v1/retail/summary`

Returns all product and order counts, revenue excluding cancelled orders, and the number of pending orders. The sample data response is:

```json
{
  "total_products": 6,
  "total_orders": 5,
  "total_revenue": "221.47",
  "pending_orders": 2
}
```

`total_orders` includes cancelled orders; cancelled orders are excluded from `total_revenue`.

### `GET /api/v1/retail/low-stock`

Optional query parameter:

| Parameter | Default | Constraint | Meaning |
|---|---:|---|---|
| `threshold` | `10` | Integer, `>= 0` | Return products with `stock < threshold`. |

Example: `GET /api/v1/retail/low-stock?threshold=10`

With the included sample data, the response is:

```json
[
  {
    "id": 1,
    "name": "Organic Arabica Coffee",
    "category": "Grocery",
    "price": "18.99",
    "stock": 7
  },
  {
    "id": 2,
    "name": "Stainless Travel Mug",
    "category": "Kitchen",
    "price": "24.50",
    "stock": 3
  },
  {
    "id": 4,
    "name": "Ceramic Pour-Over Set",
    "category": "Kitchen",
    "price": "36.00",
    "stock": 9
  }
]
```

Results are ordered by product ID ascending.

### `GET /api/v1/retail/top-products`

Optional query parameter:

| Parameter | Default | Constraint | Meaning |
|---|---:|---|---|
| `limit` | `5` | Integer, `1`–`100` | Maximum number of products to return. |

Example: `GET /api/v1/retail/top-products?limit=5`

The sample data response is:

```json
[
  {
    "id": 5,
    "name": "Dark Chocolate Bar",
    "category": "Grocery",
    "price": "5.50",
    "stock": 120,
    "units_sold": 4
  },
  {
    "id": 3,
    "name": "Cotton Tote Bag",
    "category": "Accessories",
    "price": "8.00",
    "stock": 42,
    "units_sold": 3
  },
  {
    "id": 1,
    "name": "Organic Arabica Coffee",
    "category": "Grocery",
    "price": "18.99",
    "stock": 7,
    "units_sold": 3
  },
  {
    "id": 6,
    "name": "Reusable Water Bottle",
    "category": "Outdoors",
    "price": "16.75",
    "stock": 18,
    "units_sold": 2
  },
  {
    "id": 2,
    "name": "Stainless Travel Mug",
    "category": "Kitchen",
    "price": "24.50",
    "stock": 3,
    "units_sold": 2
  }
]
```

Cancelled orders are excluded. Results are ordered by units sold descending, then product name ascending; products with no sales are omitted.

## Run automated tests locally

The tests require Python 3.13, the development dependencies, and a **separate, empty** PostgreSQL database named `retail_intelligence_test`, accessible as user `postgres` at `localhost:5432`. Do not point tests at the Compose application database or another development database; Compose maps its database to host port `5433`.

### Create and initialize the test database

The following Windows PowerShell commands use the installed PostgreSQL client. If PostgreSQL is installed in a different directory, update `$psql` to the location of your `psql.exe`.

```powershell
$psql = 'C:\Program Files\PostgreSQL\19\bin\psql.exe'

& $psql -h localhost -p 5432 -U postgres -d postgres -W -v ON_ERROR_STOP=1 `
  -c "CREATE DATABASE retail_intelligence_test;"
if ($LASTEXITCODE -ne 0) { throw "Could not create the test database." }

& $psql -h localhost -p 5432 -U postgres -d retail_intelligence_test -W `
  -v ON_ERROR_STOP=1 -f .\database\test_schema.sql
if ($LASTEXITCODE -ne 0) { throw "Could not create the test schema." }
```

`psql -W` prompts for the PostgreSQL password without echoing it. Use `database/test_schema.sql` for the test database: it creates the required empty tables and does not insert the development sample data.

### Set the test password and run Pytest

The test fixture reads the `postgres` password from `TEST_DB_PASSWORD`. Set it with a hidden PowerShell prompt; this does not display the password:

```powershell
$securePassword = Read-Host "PostgreSQL test database password" -AsSecureString
$passwordBstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($securePassword)
try {
  $env:TEST_DB_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($passwordBstr)
}
finally {
  [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($passwordBstr)
  $securePassword.Dispose()
}
```

Install the test dependencies and run the suite:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

The test fixture inserts uniquely named records and rolls back database changes after each test. Keep `TEST_DB_PASSWORD` set in the PowerShell session while running Pytest; do not print it or commit it to source control.

## Stop the application

Stop and remove the Compose containers and network while preserving the database volume:

```powershell
docker compose down
```

**Warning:** `docker compose down -v` also deletes the `postgres_data` volume, including the PostgreSQL data stored in it. That data cannot be recovered unless you have a backup.
