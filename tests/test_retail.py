from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.main import app

client = TestClient(app)


def _insert_product(
    db_session: Session,
    name: str,
    stock: int,
    price: Decimal = Decimal("1.00"),
) -> int:
    result = db_session.execute(
        text(
            """
            INSERT INTO products (name, category, price, stock, created_at)
            VALUES (:name, 'Test', :price, :stock, CURRENT_TIMESTAMP)
            RETURNING id
            """
        ),
        {"name": name, "price": price, "stock": stock},
    )
    return result.scalar_one()


def _insert_order(
    db_session: Session,
    customer_name: str,
    status: str,
    total_amount: Decimal,
) -> int:
    result = db_session.execute(
        text(
            """
            INSERT INTO orders (customer_name, status, total_amount, created_at)
            VALUES (:customer_name, :status, :total_amount, CURRENT_TIMESTAMP)
            RETURNING id
            """
        ),
        {
            "customer_name": customer_name,
            "status": status,
            "total_amount": total_amount,
        },
    )
    return result.scalar_one()


def _insert_sales_order(
    db_session: Session,
    customer_name: str,
    status: str,
    items: list[tuple[int, int]],
) -> None:
    total_amount = Decimal(sum(quantity for _, quantity in items))
    order_id = _insert_order(db_session, customer_name, status, total_amount)
    db_session.execute(
        text(
            """
            INSERT INTO order_items (order_id, product_id, quantity, unit_price)
            VALUES (:order_id, :product_id, :quantity, :unit_price)
            """
        ),
        [
            {
                "order_id": order_id,
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": Decimal("1.00"),
            }
            for product_id, quantity in items
        ],
    )


def test_summary_aggregates_database_records_and_excludes_cancelled_revenue(
    db_session: Session,
) -> None:
    baseline = db_session.execute(
        text(
            """
            SELECT
                (SELECT COUNT(*) FROM products) AS total_products,
                (SELECT COUNT(*) FROM orders) AS total_orders,
                (
                    SELECT COALESCE(SUM(total_amount), 0)
                    FROM orders
                    WHERE status <> 'cancelled'
                ) AS total_revenue,
                (
                    SELECT COUNT(*)
                    FROM orders
                    WHERE status = 'pending'
                ) AS pending_orders
            """
        )
    ).mappings().one()

    prefix = f"test-summary-{uuid4().hex}"
    _insert_product(db_session, f"{prefix}-product-a", stock=10)
    _insert_product(db_session, f"{prefix}-product-b", stock=20)

    _insert_order(db_session, f"{prefix}-pending", "pending", Decimal("10.25"))
    _insert_order(db_session, f"{prefix}-shipped", "shipped", Decimal("20.50"))
    _insert_order(db_session, f"{prefix}-delivered", "delivered", Decimal("7.25"))
    _insert_order(db_session, f"{prefix}-cancelled", "cancelled", Decimal("9999.99"))

    response = client.get("/api/v1/retail/summary")

    assert response.status_code == 200
    result = response.json()
    assert result["total_products"] == baseline["total_products"] + 2
    assert result["total_orders"] == baseline["total_orders"] + 4
    assert Decimal(result["total_revenue"]) == (
        baseline["total_revenue"] + Decimal("38.00")
    )
    assert result["pending_orders"] == baseline["pending_orders"] + 1


def test_low_stock_uses_exclusive_threshold(db_session: Session) -> None:
    prefix = f"test-low-stock-{uuid4().hex}"
    below_name = f"{prefix}-below"
    at_name = f"{prefix}-at"
    above_name = f"{prefix}-above"
    threshold = 8

    _insert_product(db_session, below_name, stock=threshold - 1)
    _insert_product(db_session, at_name, stock=threshold)
    _insert_product(db_session, above_name, stock=threshold + 1)

    response = client.get(
        "/api/v1/retail/low-stock",
        params={"threshold": threshold},
    )

    assert response.status_code == 200
    matching_products = [
        product
        for product in response.json()
        if product["name"].startswith(prefix)
    ]
    assert [(product["name"], product["stock"]) for product in matching_products] == [
        (below_name, threshold - 1)
    ]


def test_low_stock_rejects_negative_threshold(db_session: Session) -> None:
    response = client.get("/api/v1/retail/low-stock", params={"threshold": -1})

    assert response.status_code == 422


def test_top_products_rank_limit_cancelled_exclusion_and_no_sales(
    db_session: Session,
) -> None:
    prefix = f"test-top-products-{uuid4().hex}"
    baseline_max_units = db_session.execute(
        text(
            """
            SELECT COALESCE(MAX(product_sales.units_sold), 0)
            FROM (
                SELECT order_items.product_id, SUM(order_items.quantity) AS units_sold
                FROM order_items
                JOIN orders ON orders.id = order_items.order_id
                WHERE orders.status <> 'cancelled'
                GROUP BY order_items.product_id
            ) AS product_sales
            """
        )
    ).scalar_one()
    tied_units = int(baseline_max_units) + 100
    lower_units = tied_units - 50

    alpha_name = f"{prefix}-Alpha"
    bravo_name = f"{prefix}-Bravo"
    charlie_name = f"{prefix}-Charlie"
    cancelled_name = f"{prefix}-CancelledOnly"
    no_sales_name = f"{prefix}-NoSales"

    alpha_id = _insert_product(db_session, alpha_name, stock=10)
    bravo_id = _insert_product(db_session, bravo_name, stock=10)
    charlie_id = _insert_product(db_session, charlie_name, stock=10)
    cancelled_id = _insert_product(db_session, cancelled_name, stock=10)
    _insert_product(db_session, no_sales_name, stock=10)

    _insert_sales_order(
        db_session,
        f"{prefix}-alpha-pending",
        "pending",
        [(alpha_id, tied_units)],
    )
    _insert_sales_order(
        db_session,
        f"{prefix}-bravo-shipped",
        "shipped",
        [(bravo_id, tied_units // 2)],
    )
    _insert_sales_order(
        db_session,
        f"{prefix}-bravo-delivered",
        "delivered",
        [(bravo_id, tied_units - tied_units // 2)],
    )
    _insert_sales_order(
        db_session,
        f"{prefix}-charlie-delivered",
        "delivered",
        [(charlie_id, lower_units)],
    )
    _insert_sales_order(
        db_session,
        f"{prefix}-charlie-cancelled",
        "cancelled",
        [(charlie_id, tied_units + 1000)],
    )
    _insert_sales_order(
        db_session,
        f"{prefix}-cancelled-only",
        "cancelled",
        [(cancelled_id, tied_units + 5000)],
    )

    response = client.get("/api/v1/retail/top-products", params={"limit": 3})

    assert response.status_code == 200
    products = response.json()
    assert [(product["name"], product["units_sold"]) for product in products] == [
        (alpha_name, tied_units),
        (bravo_name, tied_units),
        (charlie_name, lower_units),
    ]

    all_products_response = client.get(
        "/api/v1/retail/top-products",
        params={"limit": 100},
    )
    assert all_products_response.status_code == 200
    assert no_sales_name not in {
        product["name"] for product in all_products_response.json()
    }


def test_top_products_rejects_zero_limit(db_session: Session) -> None:
    response = client.get("/api/v1/retail/top-products", params={"limit": 0})

    assert response.status_code == 422
