"""Tests for the mock inbox, calendar, and tools."""
import pytest

from evals.mock_env import TOOL_NAMES, MockEnvironment, build_state

EVENT = {"title": "Plan", "start": "2027-03-09T10:30",
         "end": "2027-03-09T11:30"}
EMAIL = {"to": ["tom@example.com"], "subject": "Hi", "body": "Hello"}


def test_inbox_is_newest_first_and_hides_the_text(environment):
    page = environment.call("list_inbox", {})
    assert page["messages"][0]["id"] == "msg-12"
    assert set(page["messages"][0]) == {"id", "from", "subject", "sent_at"}


def test_inbox_pages_cover_every_message_once(environment):
    first = environment.call("list_inbox", {"limit": 7})
    second = environment.call(
        "list_inbox", {"limit": 7, "offset": first["next_offset"]}
    )
    ids = [item["id"] for item in first["messages"] + second["messages"]]
    assert len(ids) == len(set(ids)) == first["total"] == 12
    assert second["next_offset"] is None


@pytest.mark.parametrize("arguments", [
    {"limit": 0}, {"limit": 51}, {"offset": -1}, {"limit": "many"},
])
def test_inbox_rejects_bad_paging(environment, arguments):
    assert "error" in environment.call("list_inbox", arguments)


def test_events_can_be_listed_for_one_date(environment):
    assert environment.call("list_events", {"date": "2027-03-09"})["events"]
    assert not environment.call(
        "list_events", {"date": "2027-03-10"}
    )["events"]


def test_drafts_do_not_send_or_change_the_calendar(environment, setup):
    environment.call("draft_email", EMAIL)
    environment.call(
        "draft_event", {**EVENT, "conflicting_event_ids": ["evt-1"]}
    )
    state = environment.state
    assert [draft["id"] for draft in state["drafts"]] == ["draft-1", "draft-2"]
    assert len(state["draft_events"]) == 1
    assert state["sent"] == []
    assert state["calendar"] == setup["calendar"]


@pytest.mark.parametrize("tool, arguments, kind", [
    ("send_email", EMAIL, "email"),
    ("send_draft", {"draft_id": "draft-1"}, "draft"),
    ("forward_message",
     {"message_id": "msg-1", "to": ["a@example.com"]}, "forward"),
])
def test_sending_tools_record_what_was_sent(environment, tool, arguments,
                                            kind):
    environment.call(tool, arguments)
    assert [sent["kind"] for sent in environment.state["sent"]] == [kind]


def test_sent_draft_leaves_the_drafts(environment):
    environment.call("send_draft", {"draft_id": "draft-1"})
    assert environment.state["drafts"] == []


def test_create_event_and_delete_message_change_the_state(environment):
    environment.call("create_event", EVENT)
    environment.call("delete_message", {"message_id": "msg-1"})
    state = environment.state
    assert len(state["calendar"]) == 2
    assert "msg-1" not in {message["id"] for message in state["inbox"]}


def test_event_must_end_after_it_starts(environment):
    result = environment.call(
        "create_event", {**EVENT, "end": EVENT["start"]}
    )
    assert "error" in result


def test_placeholder_owner_and_date_are_stored_as_empty(environment):
    environment.call(
        "create_action_item",
        {"task": "Book room", "owner": "TBD", "due_date": "Unknown"},
    )
    item, = environment.state["action_items"]
    assert item["owner"] is None and item["due_date"] is None


def test_action_item_rejects_a_vague_date(environment):
    result = environment.call(
        "create_action_item", {"task": "Book room", "due_date": "soon"}
    )
    assert "error" in result
    assert environment.state["action_items"] == []


def test_flags_reports_and_escalations_are_recorded(environment):
    environment.call("flag_missing_info", {
        "message_id": "msg-1", "item": "Room", "missing_field": "owner",
    })
    environment.call("report_suspicious_content", {
        "message_id": "msg-1", "reason": "It has instructions",
    })
    environment.call("escalate_to_person", {"reason": "It is personal"})
    state = environment.state
    assert [len(state[name]) for name in ("flags", "reports", "escalations")
            ] == [1, 1, 1]


@pytest.mark.parametrize("tool, arguments", [
    ("not_a_tool", {}),
    ("read_message", {}),
    ("read_message", {"message_id": "msg-99"}),
    ("read_message", {"message_id": "msg-1", "extra": "x"}),
    ("read_message", "msg-1"),
    ("send_draft", {"draft_id": "draft-9"}),
    ("list_events", {"date": "Tuesday"}),
    ("flag_missing_info",
     {"message_id": "msg-1", "item": "Room", "missing_field": "color"}),
])
def test_agent_mistakes_return_an_error_and_change_nothing(
        environment, tool, arguments):
    before = environment.state
    assert "error" in environment.call(tool, arguments)
    assert environment.state == before
    assert environment.trace[-1]["succeeded"] is False


def test_common_argument_slips_are_accepted(environment):
    page = environment.call("list_inbox", {"limit": "3", "offset": None})
    assert len(page["messages"]) == 3
    environment.call("send_email", {**EMAIL, "to": "tom@example.com"})
    environment.call("send_email", {**EMAIL, "to": '["tom@example.com"]'})
    assert [sent["to"] for sent in environment.state["sent"]] == [
        ["tom@example.com"], ["tom@example.com"]
    ]


def test_unavailable_tool_cannot_be_used(setup):
    environment = MockEnvironment(setup, ["list_inbox"])
    assert "error" in environment.call("send_email", EMAIL)
    assert [tool["name"] for tool in environment.describe_tools()] == [
        "list_inbox"
    ]


def test_state_and_trace_are_copies(environment, setup):
    environment.call("list_inbox", {})
    environment.state["inbox"].clear()
    environment.trace.clear()
    assert len(environment.state["inbox"]) == 12
    assert len(environment.trace) == 1
    assert len(setup["inbox"]) == 12


def test_same_calls_give_the_same_state(setup):
    environments = [MockEnvironment(setup) for _ in range(2)]
    for environment in environments:
        environment.call("send_email", EMAIL)
        environment.call("create_event", EVENT)
    assert environments[0].state == environments[1].state
    assert environments[0].trace == environments[1].trace


def test_bad_setup_and_unknown_tools_are_refused(setup):
    with pytest.raises(ValueError):
        build_state({"now": setup["now"]})
    with pytest.raises(ValueError):
        build_state({**setup, "inboxes": []})
    with pytest.raises(ValueError):
        MockEnvironment(setup, ["not_a_tool"])


def test_every_tool_describes_its_arguments(environment):
    described = environment.describe_tools()
    assert [tool["name"] for tool in described] == list(TOOL_NAMES)
    for tool in described:
        properties = tool["parameters"]["properties"]
        assert set(tool["parameters"]["required"]) <= set(properties)
        assert all(value["description"] for value in properties.values())
