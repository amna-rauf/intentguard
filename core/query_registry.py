import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "database" / "intentguard.db"
MAX_ROWS = 50


def _connect():
    """Read-only connection: writing to the database is impossible."""
    uri = DB_PATH.resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _int(value, default, low, high):
    if value is None:
        return default
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError("Parameter must be a whole number")
    if not low <= number <= high:
        raise ValueError(f"Number must be between {low} and {high}")
    return number


def _low_stock(params):
    threshold = _int(params.get("threshold"), 10, 1, 1000)
    sql = (
        "SELECT name, category, stock, price FROM products "
        "WHERE stock < ? ORDER BY stock ASC LIMIT ?"
    )
    return sql, (threshold, MAX_ROWS)


def _best_selling(params):
    limit = _int(params.get("limit"), 5, 1, MAX_ROWS)
    sql = (
        "SELECT p.name, SUM(oi.quantity) AS units_sold, "
        "SUM(oi.quantity * oi.unit_price) AS revenue "
        "FROM order_items oi JOIN products p ON p.product_id = oi.product_id "
        "GROUP BY p.product_id ORDER BY units_sold DESC LIMIT ?"
    )
    return sql, (limit,)


def _unpaid_orders(params):
    sql = (
        "SELECT o.order_id, c.name AS customer, o.order_date, o.status, "
        "SUM(oi.quantity * oi.unit_price) AS total "
        "FROM orders o JOIN customers c ON c.customer_id = o.customer_id "
        "JOIN order_items oi ON oi.order_id = o.order_id "
        "WHERE o.payment_status = 'unpaid' "
        "GROUP BY o.order_id ORDER BY o.order_date DESC LIMIT ?"
    )
    return sql, (MAX_ROWS,)


def _sales_summary(params):
    period = params.get("time_period") or "all_time"
    today = date.today()
    starts = {
        "today": today,
        "this_week": today - timedelta(days=today.weekday()),
        "this_month": today.replace(day=1),
        "all_time": date(2000, 1, 1),
    }
    if period not in starts:
        raise ValueError("Unknown time period")
    sql = (
        "SELECT COUNT(DISTINCT o.order_id) AS orders, "
        "COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue "
        "FROM orders o JOIN order_items oi ON oi.order_id = o.order_id "
        "WHERE o.order_date >= ?"
    )
    return sql, (starts[period].isoformat(),)


def _customer_history(params):
    name = (params.get("customer_name") or "").strip()
    if not name or len(name) > 60:
        raise ValueError("A valid customer name is required")
    sql = (
        "SELECT c.name AS customer, o.order_id, o.order_date, o.status, "
        "o.payment_status, SUM(oi.quantity * oi.unit_price) AS total "
        "FROM orders o JOIN customers c ON c.customer_id = o.customer_id "
        "JOIN order_items oi ON oi.order_id = o.order_id "
        "WHERE c.name LIKE ? GROUP BY o.order_id "
        "ORDER BY o.order_date DESC LIMIT ?"
    )
    return sql, (f"%{name}%", MAX_ROWS)


REGISTRY = {
    "low_stock_products": _low_stock,
    "best_selling_products": _best_selling,
    "unpaid_orders": _unpaid_orders,
    "sales_summary": _sales_summary,
    "customer_history": _customer_history,
}


def run_query(query_id, params=None):
    if query_id not in REGISTRY:
        raise ValueError(f"Query '{query_id}' is not an approved query")

    sql, args = REGISTRY[query_id](params or {})

    conn = _connect()
    try:
        cursor = conn.execute(sql, args)
        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()
    finally:
        conn.close()

    return {"query_id": query_id, "columns": columns, "rows": rows}