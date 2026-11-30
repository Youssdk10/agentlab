from agentlab.checker import check_database, read_orders
from agentlab.db import get_connection, reset


def make_db():
    conn = get_connection(":memory:")
    reset(conn)
    return conn


def test_read_orders_returns_dicts_by_id():
    conn = make_db()
    orders = read_orders(conn)
    assert len(orders) == 8
    assert orders[101]["status"] == "placed"
    assert orders[101]["refund_amount"] is None


def test_unchanged_database_passes_empty_expectation():
    conn = make_db()
    assert check_database(conn, {"orders": []}) == []


def test_expected_change_passes_when_it_happened():
    conn = make_db()
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", ("cancelled", 101))
    conn.commit()
    expected = {"orders": [{"id": 101, "status": "cancelled"}]}
    assert check_database(conn, expected) == []


def test_unexpected_change_is_reported():
    conn = make_db()
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", ("cancelled", 101))
    conn.commit()
    problems = check_database(conn, {"orders": []})
    assert len(problems) == 1
    assert "order 101" in problems[0]

def test_note_count_passes_when_expected():
    conn = make_db()
    conn.execute(
        "INSERT INTO notes (order_id, text, created_at) VALUES (?, ?, ?)",
        (101, "ring the bell", "2026-11-01"),
    )
    conn.commit()
    expected = {"orders": [], "notes_count": {"101": 1}}
    assert check_database(conn, expected) == []


def test_unexpected_note_is_reported():
    conn = make_db()
    conn.execute(
        "INSERT INTO notes (order_id, text, created_at) VALUES (?, ?, ?)",
        (101, "ring the bell", "2026-11-01"),
    )
    conn.commit()
    problems = check_database(conn, {"orders": []})
    assert len(problems) == 1
    assert "notes" in problems[0]


def test_changed_order_items_are_reported():
    conn = make_db()
    conn.execute(
        "UPDATE order_items SET qty = ? WHERE order_id = ? AND sku = ?",
        (5, 101, "SKU-A"),
    )
    conn.commit()
    problems = check_database(conn, {"orders": []})
    assert len(problems) == 1
    assert "order_items" in problems[0]