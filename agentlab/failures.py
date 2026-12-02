import httpx


class FakeResponse:
    def __init__(self, status_code, body=None):
        self.status_code = status_code
        self._body = body

    def json(self):
        if self._body is None:
            raise ValueError("not json")
        return self._body


def tool_of(method, path):
    if path == "/reset":
        return None
    if path.endswith("/cancel"):
        return "cancel_order"
    if path.endswith("/refund"):
        return "refund_order"
    if path.endswith("/address"):
        return "update_address"
    if path.endswith("/notes"):
        return "add_note"
    if path.startswith("/customers/"):
        return "list_orders"
    if path.startswith("/orders/"):
        return "get_order"
    return None


class FlakyHttp:
    def __init__(self, http, failures):
        self.http = http
        self.failures = [dict(failure, used=0) for failure in failures]

    def request(self, method, path, json=None):
        failure = self._next_failure(tool_of(method, path))
        if failure is None:
            return self.http.request(method, path, json=json)
        kind = failure["type"]
        if kind == "http_500":
            return FakeResponse(500)
        if kind == "timeout_before":
            raise httpx.ReadTimeout("injected timeout")
        if kind == "timeout_after":
            self.http.request(method, path, json=json)
            raise httpx.ReadTimeout("injected timeout")
        if kind == "malformed_json":
            self.http.request(method, path, json=json)
            return FakeResponse(200)
        raise ValueError(f"unknown failure type: {kind}")

    def _next_failure(self, tool):
        for failure in self.failures:
            if failure["tool"] != tool:
                continue
            times = failure.get("times")
            if times is not None and failure["used"] >= times:
                continue
            failure["used"] += 1
            return failure
        return None