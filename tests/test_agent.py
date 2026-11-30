from types import SimpleNamespace

from agentlab.agent import run_agent
from agentlab.tools import ToolBox


def make_reply(content="", tool_calls=None):
    return SimpleNamespace(content=content, tool_calls=tool_calls)


def make_tool_call(name, arguments):
    return SimpleNamespace(function=SimpleNamespace(name=name, arguments=arguments))


class FakeModel:
    def __init__(self, replies):
        self.replies = list(replies)

    def __call__(self, messages, tools):
        return self.replies.pop(0)


class FakeToolBox:
    schemas = ()

    def call(self, name, arguments):
        return {"ok": True}


class RecordingToolBox(FakeToolBox):
    def __init__(self):
        self.calls = []

    def call(self, name, arguments):
        self.calls.append((name, arguments))
        return {"ok": True}


class CrashingToolBox(FakeToolBox):
    def call(self, name, arguments):
        raise RuntimeError("server timeout")


def test_finishes_normally():
    model = FakeModel([make_reply("Order 101 is placed.")])
    answer, _messages = run_agent("Status of 101?", FakeToolBox(), model=model)
    assert answer == "Order 101 is placed."


def test_runs_tool_then_finishes():
    toolbox = RecordingToolBox()
    model = FakeModel(
        [
            make_reply(tool_calls=[make_tool_call("get_order", {"order_id": 101})]),
            make_reply("Order 101 is placed."),
        ]
    )
    answer, messages = run_agent("Status of 101?", toolbox, model=model)
    assert toolbox.calls == [("get_order", {"order_id": 101})]
    assert answer == "Order 101 is placed."
    assert messages[-2]["role"] == "tool"


def test_stops_at_step_cap():
    toolbox = RecordingToolBox()
    replies = [
        make_reply(tool_calls=[make_tool_call("get_order", {"order_id": 101})])
        for _ in range(3)
    ]
    model = FakeModel(replies)
    answer, _messages = run_agent("Status of 101?", toolbox, max_steps=3, model=model)
    assert answer == "Maximum steps reached."
    assert len(toolbox.calls) == 3


def test_tool_exception_goes_back_to_model():
    model = FakeModel(
        [
            make_reply(tool_calls=[make_tool_call("get_order", {"order_id": 101})]),
            make_reply("Sorry, the lookup failed."),
        ]
    )
    answer, messages = run_agent("Status of 101?", CrashingToolBox(), model=model)
    assert answer == "Sorry, the lookup failed."
    assert messages[-2]["role"] == "tool"
    assert "tool_failed" in messages[-2]["content"]
    assert "server timeout" in messages[-2]["content"]


def test_unknown_tool_and_bad_arguments_go_back_to_model():
    model = FakeModel(
        [
            make_reply(tool_calls=[make_tool_call("delete_everything", {})]),
            make_reply(tool_calls=[make_tool_call("get_order", {"order_id": "abc"})]),
            make_reply("I could not do that."),
        ]
    )
    toolbox = ToolBox(client=None)
    answer, messages = run_agent("Do something odd.", toolbox, model=model)
    assert answer == "I could not do that."
    assert "unknown_tool" in messages[-4]["content"]
    assert "Bad arguments" in messages[-2]["content"]