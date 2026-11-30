from agentlab.db import get_connection, reset


def make_seed():
    conn = get_connection(":memory:")
    reset(conn)
    return conn


def read_orders(conn):
    cursor = conn.execute("SELECT * FROM orders ORDER BY id")
    names = [column[0] for column in cursor.description]
    return {row[0]: dict(zip(names, row)) for row in cursor.fetchall()}


def read_fixed_tables(conn):
    return {
        "customers": conn.execute("SELECT * FROM customers ORDER BY id").fetchall(),
        "order_items": conn.execute(
            "SELECT * FROM order_items ORDER BY order_id, sku"
        ).fetchall(),
    }


def read_notes_count(conn):
    rows = conn.execute(
        "SELECT order_id, COUNT(*) FROM notes GROUP BY order_id"
    ).fetchall()
    return dict(rows)


def check_database(conn, expected):
    seed = make_seed()
    wanted = read_orders(seed)
    for change in expected.get("orders", []):
        wanted[change["id"]].update(change)
    actual = read_orders(conn)
    problems = []
    for order_id, want in wanted.items():
        if actual.get(order_id) != want:
            problems.append(
                f"order {order_id}: expected {want}, got {actual.get(order_id)}"
            )
    if read_fixed_tables(conn) != read_fixed_tables(seed):
        problems.append("customers or order_items changed")
    wanted_notes = {int(key): count for key, count in expected.get("notes_count", {}).items()}
    actual_notes = read_notes_count(conn)
    if actual_notes != wanted_notes:
        problems.append(f"notes per order: expected {wanted_notes}, got {actual_notes}")
    return problems