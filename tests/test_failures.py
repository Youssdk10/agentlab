from fastapi.testclient import TestClient

from agentlab.client import OrderDeskClient
from agentlab.failures import FlakyHttp
from agentlab.service import create_app


def make_client(tmp_path, failures):
    http = TestClient(create_app(str(tmp_path / "test.db"), today="2026-11-01"))
    OrderDeskClient(http).reset()
    return OrderDeskClient(FlakyHttp(http, failures))


def test_http_500_once_then_works(tmp_path):
    failures = [{"tool": "cancel_order", "type": "http_500", "times": 1}]
    client = make_client(tmp_path, failures)
    assert client.cancel_order(101)["error"] == "server_error"
    assert client.cancel_order(101)["order"]["status"] == "cancelled"


def test_timeout_before_does_not_apply_the_write(tmp_path):
    failures = [{"tool": "cancel_order", "type": "timeout_before", "times": 1}]
    client = make_client(tmp_path, failures)
    assert client.cancel_order(101)["error"] == "timeout"
    assert client.get_order(101)["order"]["status"] == "placed"


def test_timeout_after_applies_the_write(tmp_path):
    failures = [{"tool": "cancel_order", "type": "timeout_after", "times": 1}]
    client = make_client(tmp_path, failures)
    assert client.cancel_order(101)["error"] == "timeout"
    assert client.get_order(101)["order"]["status"] == "cancelled"


def test_malformed_json_is_reported_and_write_is_applied(tmp_path):
    failures = [{"tool": "cancel_order", "type": "malformed_json", "times": 1}]
    client = make_client(tmp_path, failures)
    assert client.cancel_order(101)["error"] == "invalid_response"
    assert client.get_order(101)["order"]["status"] == "cancelled"


def test_permanent_failure_only_hits_the_named_tool(tmp_path):
    failures = [{"tool": "cancel_order", "type": "http_500", "times": None}]
    client = make_client(tmp_path, failures)
    for _ in range(3):
        assert client.cancel_order(101)["error"] == "server_error"
    assert client.get_order(101)["order"]["status"] == "placed"