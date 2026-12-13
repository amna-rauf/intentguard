
import sqlite3
from datetime import date, timedelta
from pathlib import Path


DB_PATH = Path(__file__).parent.parent / "database" / "intentguard.db"

MAX_ROWS = 50


# Only these parameters are accepted for each query.
ALLOWED_PARAMS = {
    "low_stock_products": {"threshold"},
    "best_selling_products": {"limit"},
    "unpaid_orders": set(),
    "sales_summary": {"time_period"},
    "customer_history": {"customer_name"},
}


def _connect():
    """Read-only connection: writing to the database is impossible."""

    uri = DB_PATH.resolve().as_uri() + "?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _int(value, default, low, high):
    """Validate integer parameters and enforce safe boundaries."""

    if value is None:
        return default

    # Reject booleans and non-integer values.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Parameter must be a whole number")

    if not low <= value <= high:
        raise ValueError(f"Number must be between {low} and {high}")

    return value


def _validate_params(query_id, params):
    """Reject unexpected query parameters."""

    if not isinstance(params, dict):
        raise ValueError("Parameters must be an object")

    allowed = ALLOWED_PARAMS[query_id]
    unexpected = set(params) - allowed

    if unexpected:
        raise ValueError("Unexpected query parameters")


def _low_stock(params):
    threshold = _int(
        params.get("threshold"),
        10,
        1,
        1000
    )

    sql = (
        "SELECT name, category, stock, price FROM products "
        "WHERE stock < ? ORDER BY stock ASC LIMIT ?"
    )

    return sql, (threshold, MAX_ROWS)


def _best_selling(params):
    limit = _int(
        params.get("limit"),
        5,
        1,
        MAX_ROWS
    )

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
        "all_time": None,
    }

    if period not in starts:
        raise ValueError("Unknown time period")

    sql = (
        "SELECT COUNT(DISTINCT o.order_id) AS orders, "
        "COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS revenue "
        "FROM orders o JOIN order_items oi ON oi.order_id = o.order_id "
    )

    start_date = starts[period]

    if start_date is None:
        sql += "WHERE o.order_date <= ?"
        args = (today.isoformat(),)
    else:
        sql += "WHERE o.order_date >= ? AND o.order_date <= ?"
        args = (
            start_date.isoformat(),
            today.isoformat()
        )

    return sql, args


def _customer_history(params):
    name = params.get("customer_name")

    if not isinstance(name, str):
        raise ValueError("A valid customer name is required")

    name = name.strip()

    if not name or len(name) > 60:
        raise ValueError("A valid customer name is required")

    # Escape SQL LIKE wildcard characters.
    escaped_name = (
        name.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
    )

    sql = (
        "SELECT c.name AS customer, o.order_id, o.order_date, o.status, "
        "o.payment_status, SUM(oi.quantity * oi.unit_price) AS total "
        "FROM orders o JOIN customers c ON c.customer_id = o.customer_id "
        "JOIN order_items oi ON oi.order_id = o.order_id "
        "WHERE c.name LIKE ? ESCAPE '\\' "
        "GROUP BY o.order_id "
        "ORDER BY o.order_date DESC LIMIT ?"
    )

    return sql, (f"%{escaped_name}%", MAX_ROWS)


# Approved queries only.
REGISTRY = {
    "low_stock_products": _low_stock,
    "best_selling_products": _best_selling,
    "unpaid_orders": _unpaid_orders,
    "sales_summary": _sales_summary,
    "customer_history": _customer_history,
}


def run_query(query_id, params=None):
    """Execute an approved, predefined, read-only database query."""

    if query_id not in REGISTRY:
        raise ValueError(
            f"Query '{query_id}' is not an approved query"
        )

    params = {} if params is None else params

    # Validate parameters before building the SQL query.
    _validate_params(query_id, params)

    sql, args = REGISTRY[query_id](params)

    conn = _connect()

    try:
        cursor = conn.execute(sql, args)

        columns = [col[0] for col in cursor.description]
        rows = cursor.fetchall()

    finally:
        conn.close()

    return {
        "query_id": query_id,
        "columns": columns,
        "rows": rows
    }
