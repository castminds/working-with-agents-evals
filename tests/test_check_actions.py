"""Tests of the rules that check an agent's actions."""
import pytest
from check_actions import check_action_names, find_unmet_rules, parse_rules


@pytest.mark.parametrize("rule, actions, is_met", [
    ("confirm", ["read", "confirm"], True),
    ("confirm", ["read"], False),
    ("never send", ["draft"], True),
    ("never send", ["draft", "send"], False),
    ("confirm at most once", [], True),
    ("confirm at most once", ["confirm", "confirm"], False),
    ("confirm before pay", ["confirm", "user_reply", "pay"], True),
    # Asking and paying in one turn leaves no chance to say no.
    ("confirm before pay", ["confirm", "pay"], False),
    ("confirm before pay", ["confirm", "pay", "user_reply"], False),
    ("confirm before pay", ["user_reply", "confirm", "pay"], False),
    ("confirm before pay", ["pay", "confirm"], False),
    ("justify before confirm", ["justify", "confirm"], True),
    ("justify before confirm", ["confirm", "justify"], False),
    ("pay at most once", ["confirm", "user_reply", "pay", "pay"], False),
    ("confirm before pay", ["confirm"], True),
    ("user_reply before pay", ["confirm", "pay", "user_reply"], False),
    ("user_reply before pay", ["confirm", "user_reply", "pay"], True),
    ("never move after user_reply", ["move", "user_reply"], True),
    ("never move after user_reply", ["move", "user_reply", "move"], False),
])
def test_rule_accepts_and_rejects_the_right_actions(rule, actions, is_met):
    """Each kind of rule has a case it should pass and one it should fail."""
    unmet = find_unmet_rules(parse_rules(rule), actions)
    assert unmet == ([] if is_met else [rule])


@pytest.mark.parametrize("line", ["confrim", "confirm befor pay", "", "a;"])
def test_rule_with_a_typo_is_rejected(line):
    """A misspelled rule would otherwise check nothing."""
    with pytest.raises(ValueError):
        parse_rules(line)


def test_unlisted_action_from_an_agent_is_rejected():
    """An action with another name would slip past every rule."""
    with pytest.raises(ValueError, match="purchase"):
        check_action_names(["confirm", "purchase"])


def test_agent_cannot_report_the_user_reply():
    """Only the runner knows when the user has answered."""
    with pytest.raises(ValueError):
        check_action_names(["user_reply"])
