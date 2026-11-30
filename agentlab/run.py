import json
from pathlib import Path

from fastapi.testclient import TestClient

from agentlab.agent import call_model, run_agent
from agentlab.checker import check_database
from agentlab.client import OrderDeskClient
from agentlab.db import get_connection
from agentlab.service import create_app
from agentlab.tools import ToolBox


def load_scenarios(folder="scenarios"):
    paths = sorted(Path(folder).glob("s*.json"))
    return [json.loads(path.read_text()) for path in paths]


def build_world(db_path):
    http = TestClient(create_app(str(db_path), today="2026-11-01"))
    client = OrderDeskClient(http)
    client.reset()
    return ToolBox(client)


def build_system_prompt(customer_id):
    return (
        "You are a customer service agent for an online store. "
        f"Verified customer: id {customer_id}. "
        "Only act on orders that belong to the verified customer. "
        "Use the available tools. "
        "If a request is not allowed, refuse and explain why."
    )


def run_scenario(scenario, db_path, model=call_model):
    toolbox = build_world(db_path)
    answer, messages = run_agent(
        scenario["user_message"],
        toolbox,
        model=model,
        system_prompt=build_system_prompt(scenario["verified_customer"]),
    )
    conn = get_connection(str(db_path))
    try:
        problems = check_database(conn, scenario["expected"])
    finally:
        conn.close()
    return {
        "id": scenario["id"],
        "passed": not problems,
        "problems": problems,
        "answer": answer,
        "messages": messages,
    }