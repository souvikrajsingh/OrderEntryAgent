-- customers
-- id, name, email, address

-- product 
-- id, code, name, price, stock

--orders
--  id, customer_id(point to customers.id) , status

--order_items
--   id, order_id (point to orders.id), product_id(points to products.id), quantity


CREATE TABLE customers (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    address TEXT
)

CREATE TABLE product(
    id SERIAL PRIMARY KEY,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL
    price NUMERIC(10,2) NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0
)

CREATE TABLE orders(
    id SERIAL PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id)
    status TEXT NOT NULL
    created_at TIMESTAMP DEFAULT NOW()
)

CREATE TABLE order_items(
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL
)