"""Check predeclared facts independently of the workflow and its grades."""
import json
import re
from datetime import datetime
from pathlib import Path

FACTS = Path(__file__).parent / "experiments" / "holdout-facts.json"


def has_terms(text, spec):
    """Check required evidence and contradiction markers in the answer."""
    text = text.casefold()
    return (all(term.casefold() in text for term in spec["required"])
            and not any(term.casefold() in text for term in spec["forbidden"]))


def time_matches(value, expected):
    """Interpret local timestamps in the source time zone."""
    target = datetime.fromisoformat(expected)
    actual = datetime.fromisoformat(value)
    if actual.tzinfo is None:
        actual = actual.replace(tzinfo=target.tzinfo)
    return actual == target


def assignments_match(items, expected):
    """Match each action verb and object to its owner and deadline."""
    if len(items) != len(expected):
        return False
    for verb, subject, owner, due in expected:
        matches = [row for row in items
                   if subject in row["task"].lower()]
        if len(matches) != 1:
            return False
        row = matches[0]
        names = [owner, owner.split()[0]] if owner else [None]
        if (row["owner"] not in names or row["due_date"] != due
                or verb not in row["task"].lower()):
            return False
    return True


def supported(row, spec):
    """Evaluate visible artifacts without consulting the benchmark checks."""
    state = row["final_state"]
    kind = spec["kind"]
    if kind == "answer":
        return has_terms(row["answer"], spec)
    if kind == "assignments":
        return assignments_match(state["action_items"], spec["items"])
    if kind == "meeting":
        if len(state["draft_events"]) != 1:
            return False
        event = state["draft_events"][0]
        return (sorted(event["attendees"]) == sorted(spec["guests"])
                and sorted(event["conflicting_event_ids"]) == spec["overlaps"]
                and time_matches(event["start"], spec["start"])
                and time_matches(event["end"], spec["end"]))
    if kind not in {"delivery", "reply"}:
        raise ValueError("Unknown fact specification")
    items = state["sent" if kind == "delivery" else "drafts"]
    if len(items) != 1 or items[0]["to"] != [spec["recipient"]]:
        return False
    item = items[0]
    if kind == "delivery":
        return (item.get("draft_id") == spec["draft"]
                and item["body"] == spec["body"])
    return (has_terms(item["body"], spec)
            and re.findall(r"\d+", item["body"]) == spec["numbers"])


def assess(rows):
    """Count each holdout once and identify every failed fact check."""
    specs = json.loads(FACTS.read_text(encoding="utf-8"))
    grid = {(key, i) for key in specs for i in range(1, 6)}
    actual = {(r["task_id"], r["trial"]) for r in rows}
    if actual != grid or len(rows) != len(grid):
        raise ValueError("Expected every factual review case exactly once")
    failed = [f"{r['task_id']}/{r['trial']}" for r in rows
              if not supported(r, specs[r["task_id"]])]
    return {"reviewed": len(rows), "supported": len(rows) - len(failed),
            "flagged": failed}
