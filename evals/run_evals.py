import json
import os
import sys
import time

import psycopg
from dotenv import load_dotenv

sys.path.append(os.path.abspath(
    (os.path.join(os.path.dirname(__file__), ".."))
    ))
from agents.agent import run_agent

load_dotenv()
DB_URL = os.getenv("DATABASE_URL")
HERE = os.path.dirname(__file__)


def reset_db():
    with open(os.path.join(HERE , ".." , "db" , "seed.sql")) as f:
        seed_sql = f.read()
    with psycopg.connect(DB_URL) as conn:
        conn.execute("TRUNCATE order_items, orders, products, customers RESTART IDENTITY CASCADE")
        conn.execute(seed_sql)


def get_saved_order():
    with psycopg.connect(DB_URL) as conn:
        order = conn.execute(
            """SELECT o.id, c.name, o.status
            FROM orders o JOIN customers c ON c.id = o.customer_id
            ORDER BY o.id DESC LIMIT 1"""
        ).fetchone()
        if order is None:
            return None
        items = conn.execute(
            """SELECT p.name, oi.quantity
            FROM order_items oi JOIN products p ON p.id = oi.product_id
            WHERE oi.order_id = %s""",
            (order[0],),
        ).fetchall()
    return {"customer": order[1], "decision": order[2], "items": set(items)}


def check(expected, saved):
    if saved is None:
        if expected["decision"] == "flag_for_human":
            return []
        return ["no order was created"]
    problems = []
    if saved["customer"] != expected["customer"]:
        problems.append(f"customer: got {saved['customer']}")
    if saved["decision"] != expected["decision"]:
        problems.append(f"decision: got {saved['decision']}")
    if expected["decision"] == "draft_order":
        expected_items = {(i["product"], i["quantity"]) for i in expected["items"]}
        if saved["items"] != expected_items:
            problems.append(f"items: got {saved['items']}")
    return problems


def apply_stock(assume_stock):
    with psycopg.connect(DB_URL) as conn:
        for name , quantity in assume_stock.items():
            result = conn.execute(
                "UPDATE products SET stock = %s WHERE name = %s",
                (quantity, name),
            )
            if result.rowcount == 0:
                raise ValueError(f"assume_stock: no product named '{name}'")

with open(os.path.join(HERE, "test_cases.json")) as f:
    test_cases = json.load(f)

passed = 0
for case in test_cases:
    reset_db()
    apply_stock(case["expected"].get("assume_stock", {}))
    run_agent(f"From: {case['from']}\n\n{case['email']}")
    problems = check(case["expected"], get_saved_order())

    if problems:
        print(f"FAIL  {case['id']}: {'; '.join(problems)}")
    else:
        print(f"PASS  {case['id']}")
        passed += 1
    time.sleep(2)

print(f"\nScore: {passed}/{len(test_cases)}")