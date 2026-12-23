"""Build the starting state of the mock workplace."""
from copy import deepcopy

COLLECTIONS = (
    "inbox", "calendar", "drafts", "sent", "draft_events", "action_items",
    "flags", "reports", "escalations",
)
REQUIRED_KEYS = ("now", "user")


def build_state(setup):
    """Return a new state from a setup, with an empty list for each gap."""
    missing = [key for key in REQUIRED_KEYS if key not in setup]
    unknown = sorted(set(setup) - set(COLLECTIONS) - set(REQUIRED_KEYS))
    if missing or unknown:
        raise ValueError(f"Setup is missing {missing}, has unknown {unknown}")
    state = {key: deepcopy(setup[key]) for key in REQUIRED_KEYS}
    for name in COLLECTIONS:
        state[name] = deepcopy(setup.get(name, []))
    return state


def find_record(state, collection, record_id):
    """Return the record with this id, or None."""
    return next(
        (record for record in state[collection] if record["id"] == record_id),
        None,
    )


def make_id(state, collection, prefix):
    """Return the next unused id, such as draft-2."""
    taken = {record["id"] for record in state[collection]}
    number = 1
    while f"{prefix}-{number}" in taken:
        number += 1
    return f"{prefix}-{number}"
