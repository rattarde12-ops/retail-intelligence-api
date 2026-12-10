BEGIN;

CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    category VARCHAR(100) NOT NULL,
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    customer_name VARCHAR(150) NOT NULL,
    status VARCHAR(30) NOT NULL
        CHECK (status IN ('pending', 'shipped', 'delivered', 'cancelled')),
    total_amount NUMERIC(10, 2) NOT NULL CHECK (total_amount >= 0),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE order_items (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0),
    PRIMARY KEY (order_id, product_id)
);

INSERT INTO products (id, name, category, price, stock) VALUES
    (1, 'Organic Arabica Coffee', 'Grocery', 18.99, 7),
    (2, 'Stainless Travel Mug', 'Kitchen', 24.50, 3),
    (3, 'Cotton Tote Bag', 'Accessories', 8.00, 42),
    (4, 'Ceramic Pour-Over Set', 'Kitchen', 36.00, 9),
    (5, 'Dark Chocolate Bar', 'Grocery', 5.50, 120),
    (6, 'Reusable Water Bottle', 'Outdoors', 16.75, 18);

INSERT INTO orders (id, customer_name, status, total_amount) VALUES
    (1, 'Sample Customer 1', 'delivered', 62.48),
    (2, 'Sample Customer 2', 'pending', 46.00),
    (3, 'Sample Customer 3', 'shipped', 54.99),
    (4, 'Sample Customer 4', 'pending', 58.00),
    (5, 'Sample Customer 5', 'cancelled', 55.00);

INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES
    (1, 1, 2, 18.99),
    (1, 2, 1, 24.50),
    (2, 3, 3, 8.00),
    (2, 5, 4, 5.50),
    (3, 1, 1, 18.99),
    (3, 4, 1, 36.00),
    (4, 6, 2, 16.75),
    (4, 2, 1, 24.50),
    (5, 5, 10, 5.50);

SELECT setval(
    pg_get_serial_sequence('products', 'id'),
    (SELECT MAX(id) FROM products),
    true
);
SELECT setval(
    pg_get_serial_sequence('orders', 'id'),
    (SELECT MAX(id) FROM orders),
    true
);

DO $$
BEGIN
    IF (SELECT COUNT(*) FROM products) <> 6 THEN
        RAISE EXCEPTION 'Expected 6 sample products';
    END IF;
    IF (SELECT COUNT(*) FROM orders) <> 5 THEN
        RAISE EXCEPTION 'Expected 5 sample orders';
    END IF;
    IF (SELECT COUNT(*) FROM order_items) <> 9 THEN
        RAISE EXCEPTION 'Expected 9 sample order items';
    END IF;
    IF (
        SELECT COALESCE(SUM(total_amount), 0)
        FROM orders
        WHERE status <> 'cancelled'
    ) <> 221.47 THEN
        RAISE EXCEPTION 'Expected non-cancelled revenue of 221.47';
    END IF;
    IF (SELECT COUNT(*) FROM orders WHERE status = 'pending') <> 2 THEN
        RAISE EXCEPTION 'Expected 2 pending sample orders';
    END IF;
END;
$$;

COMMIT;
