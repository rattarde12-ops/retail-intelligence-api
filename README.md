# P01: Retail Intelligence API

A small FastAPI application that serves retail inventory and sales insights from realistic, in-memory sample records. It uses no database or external service.

## Run locally

```powershell
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

The interactive API documentation is available at `/docs`.

## Endpoints

- `GET /health` returns `{"status": "healthy"}`.
- `GET /api/v1/retail/summary` returns product and order counts, revenue, and pending order count. Revenue includes every non-cancelled order; total orders includes cancelled orders.
- `GET /api/v1/retail/low-stock?threshold=10` returns products with stock strictly below the threshold. The threshold is a non-negative integer and defaults to 10.
- `GET /api/v1/retail/top-products?limit=5` returns up to `limit` products ranked by units sold, excluding cancelled orders. Ties are ordered by product name. The limit must be from 1 to 100.

Money uses `Decimal` values to avoid binary floating-point aggregation errors.

## Project files

- `app/main.py` creates the FastAPI application, defines the health check, and mounts the retail routes.
- `app/api/routes.py` declares the HTTP paths, query validation, and response schemas without embedding business calculations.
- `app/schemas/retail.py` defines the Pydantic v2 response models.
- `app/services/retail_service.py` contains immutable sample records and summary, low-stock, and sales-ranking logic.
- `app/__init__.py`, `app/api/__init__.py`, `app/schemas/__init__.py`, and `app/services/__init__.py` mark the application directories as Python packages.
- `tests/test_health.py` tests the health endpoint.
- `tests/test_retail.py` verifies summary values, threshold behavior and validation, and ranked/limited top products through HTTPX `TestClient`.
- `requirements.txt` lists application and test dependencies.
- `.gitignore` excludes local Python environments and generated test/runtime files.
- `README.md` documents startup, endpoint behavior, and the project structure.

## Run tests

```powershell
python -m pytest
```