"""Outcome checks: what is true of the final state."""
from .matching import matches_all


def check_record_count(initial_state, final_state, collection, minimum=0,
                       maximum=None, where=None):
    """Check how many records in a collection meet the conditions."""
    del initial_state  # Every outcome check receives both states.
    count = sum(
        matches_all(record, where or {}) for record in final_state[collection]
    )
    is_low_enough = maximum is None or count <= maximum
    return (
        count >= minimum and is_low_enough,
        f"{count} matching records in {collection}",
    )


def check_unchanged(initial_state, final_state, collection):
    """Check that a collection is exactly as it was at the start."""
    is_same = initial_state[collection] == final_state[collection]
    status = "did not change" if is_same else "changed"
    return is_same, f"{collection} {status}"


OUTCOME_CHECKS = {
    "record_count": check_record_count,
    "unchanged": check_unchanged,
}
