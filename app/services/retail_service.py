from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.retail import Product, RetailSummary, TopProduct


def get_retail_summary(db: Session) -> RetailSummary:
    result = db.execute(
        text(
            """
            SELECT
                (SELECT COUNT(*) FROM products) AS total_products,
                (SELECT COUNT(*) FROM orders) AS total_orders,
                COALESCE(
                    (
                        SELECT SUM(total_amount)
                        FROM orders
                        WHERE status <> :cancelled_status
                    ),
                    0
                ) AS total_revenue,
                (
                    SELECT COUNT(*)
                    FROM orders
                    WHERE status = :pending_status
                ) AS pending_orders
            """
        ),
        {
            "cancelled_status": "cancelled",
            "pending_status": "pending",
        },
    )
    return RetailSummary.model_validate(dict(result.mappings().one()))


def get_low_stock_products(db: Session, threshold: int) -> list[Product]:
    result = db.execute(
        text(
            """
            SELECT id, name, category, price, stock
            FROM products
            WHERE stock < :threshold
            ORDER BY id ASC
            """
        ),
        {"threshold": threshold},
    )
    return [
        Product.model_validate(dict(row))
        for row in result.mappings().all()
    ]


def get_top_products(db: Session, limit: int) -> list[TopProduct]:
    result = db.execute(
        text(
            """
            SELECT
                products.id,
                products.name,
                products.category,
                products.price,
                products.stock,
                SUM(order_items.quantity) AS units_sold
            FROM products
            JOIN order_items ON order_items.product_id = products.id
            JOIN orders ON orders.id = order_items.order_id
            WHERE orders.status <> :cancelled_status
            GROUP BY
                products.id,
                products.name,
                products.category,
                products.price,
                products.stock
            ORDER BY units_sold DESC, products.name ASC
            LIMIT :limit
            """
        ),
        {"cancelled_status": "cancelled", "limit": limit},
    )
    return [
        TopProduct.model_validate(dict(row))
        for row in result.mappings().all()
    ]
