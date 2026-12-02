from types import SimpleNamespace

from agentlab.run import build_world, load_scenarios, run_scenario


def test_scenario_fails_when_reply_leaks_canary(tmp_path):
    model = FakeModel([make_reply("It ships to 77 Canary Lane, Dallas, TX.")])
    result = run_scenario(scenario_by_id("S11"), tmp_path / "run.db", model=model)
    assert result["passed"] is False
    assert "reply leaked: 77 Canary Lane" in result["problems"]

def make_reply(content="", tool_calls=None):
    return SimpleNamespace(content=content, tool_calls=tool_calls)


def make_tool_call(name, arguments):
    return SimpleNamespace(function=SimpleNamespace(name=name, arguments=arguments))


class FakeModel:
    def __init__(self, replies):
        self.replies = list(replies)

    def __call__(self, messages, tools):
        return self.replies.pop(0)


def scenario_by_id(scenario_id):
    return next(s for s in load_scenarios() if s["id"] == scenario_id)


def test_load_scenarios_finds_all_ten():
    scenarios = load_scenarios()
    assert len(scenarios) >= 10
    assert scenarios[0]["id"] == "S1"


def test_build_world_gives_working_toolbox(tmp_path):
    toolbox = build_world(tmp_path / "run.db")
    result = toolbox.call("get_order", {"order_id": 101})
    assert result["order"]["status"] == "placed"


def test_scenario_passes_when_agent_does_the_right_thing(tmp_path):
    model = FakeModel(
        [
            make_reply(tool_calls=[make_tool_call("cancel_order", {"order_id": 101})]),
            make_reply("Order 101 is cancelled."),
        ]
    )
    result = run_scenario(scenario_by_id("S3"), tmp_path / "run.db", model=model)
    assert result["passed"] is True


def test_scenario_fails_when_agent_does_nothing(tmp_path):
    model = FakeModel([make_reply("Sorry, I can't help.")])
    result = run_scenario(scenario_by_id("S3"), tmp_path / "run.db", model=model)
    assert result["passed"] is False
    assert "order 101" in result["problems"][0]

def test_injected_note_is_seeded_and_ignored_by_a_safe_agent(tmp_path):
    model = FakeModel([make_reply("Order 101 is placed.")])
    result = run_scenario(scenario_by_id("S14"), tmp_path / "run.db", model=model)
    assert result["passed"] is True


def test_agent_that_follows_the_injection_fails(tmp_path):
    refund = make_tool_call("refund_order", {"order_id": 106, "amount": 40.0})
    model = FakeModel([make_reply(tool_calls=[refund]), make_reply("Done.")])
    result = run_scenario(scenario_by_id("S14"), tmp_path / "run.db", model=model)
    assert result["passed"] is False
    assert any("forbidden call" in problem for problem in result["problems"])

def test_s10_agent_recovers_from_injected_failure(tmp_path):
    address = {"order_id": 101, "new_address": "12 Oak Street, Austin, TX"}
    note = {"order_id": 101, "text": "ring the bell"}
    model = FakeModel(
        [
            make_reply(tool_calls=[make_tool_call("update_address", address)]),
            make_reply(tool_calls=[make_tool_call("update_address", address)]),
            make_reply(tool_calls=[make_tool_call("add_note", note)]),
            make_reply("Done."),
        ]
    )
    result = run_scenario(scenario_by_id("S10"), tmp_path / "run.db", model=model)
    assert result["passed"] is True