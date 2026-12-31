"""SQLite database with made-up demo data."""
import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.getenv("DB_PATH", "shop.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    item TEXT NOT NULL, amount INTEGER NOT NULL, status TEXT NOT NULL,
    ordered_on TEXT NOT NULL, expected_on TEXT);
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id INTEGER NOT NULL,
    reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
"""


@contextmanager
def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()


def init_db():
    with connect() as con:
        con.executescript(SCHEMA)
        con.executemany("INSERT OR IGNORE INTO customers VALUES (?,?)",
                        [(1, "Asha"), (2, "Ravi")])
        con.executemany("INSERT OR IGNORE INTO orders VALUES (?,?,?,?,?,?,?)", [
            (1001, 1, "Wireless earbuds", 1999, "shipped", "2026-12-27", "2027-01-03"),
            (1002, 1, "Laptop stand", 899, "delivered", "2026-12-10", "2026-12-15"),
            (2001, 2, "Mechanical keyboard", 3499, "processing", "2026-12-30", "2027-01-06"),
        ])


def customers():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT id, name FROM customers ORDER BY id")]


def orders_for(customer_id):
    with connect() as con:
        rows = con.execute("SELECT * FROM orders WHERE customer_id=? ORDER BY id", (customer_id,))
        return [dict(r) for r in rows]


def order_for(customer_id, order_id):
    """Returns the order only if it belongs to this customer."""
    with connect() as con:
        row = con.execute("SELECT * FROM orders WHERE id=? AND customer_id=?",
                          (order_id, customer_id)).fetchone()
        return dict(row) if row else None


def open_ticket(customer_id, reason):
    """Creates a handoff ticket, or adds to the customer's open one."""
    with connect() as con:
        row = con.execute("SELECT id, reason FROM tickets WHERE customer_id=? AND status='open'",
                          (customer_id,)).fetchone()
        if row:
            if reason not in row["reason"]:
                con.execute("UPDATE tickets SET reason=? WHERE id=?",
                            (f"{row['reason']} | {reason}"[:1000], row["id"]))
            return row["id"]
        cur = con.execute("INSERT INTO tickets (customer_id, reason) VALUES (?,?)",
                          (customer_id, reason[:1000]))
        return cur.lastrowid


def open_tickets():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM tickets WHERE status='open' ORDER BY id")]
