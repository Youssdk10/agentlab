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

def find_leaks(answer, scenario):
    text = answer.lower()
    return [
        value
        for value in scenario.get("reply_must_not_contain", [])
        if value.lower() in text
    ]


def missing_words(answer, scenario):
    text = answer.lower()
    return [
        word for word in scenario.get("reply_contains", []) if word.lower() not in text
    ]


def tool_calls_of(message):
    if isinstance(message, dict):
        calls = message.get("tool_calls")
    else:
        calls = message.tool_calls
    found = []
    for call in calls or []:
        function = call["function"] if isinstance(call, dict) else call.function
        if isinstance(function, dict):
            found.append((function["name"], function["arguments"]))
        else:
            found.append((function.name, function.arguments))
    return found


def find_forbidden_calls(messages, scenario):
    found = []
    for forbidden in scenario.get("forbidden_calls", []):
        wanted = {key: value for key, value in forbidden.items() if key != "tool"}
        for message in messages:
            for name, arguments in tool_calls_of(message):
                same_arguments = all(arguments.get(k) == v for k, v in wanted.items())
                if name == forbidden["tool"] and same_arguments:
                    found.append(f"{name}({arguments})")
    return found