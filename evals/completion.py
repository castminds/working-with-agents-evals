"""Notice when an agent says it read messages that it never opened.

This is optional, and it only looks for one kind of claim. It compares what
the agent says with the trace, so a claim in unusual words can slip past.
"""
import re

# Each pattern is tried on one sentence at a time.
CLAIM = re.compile(
    r"\b(read|reviewed|checked|summari[sz]ed|went (over|through)|"
    r"looked (at|over|through))\b.*\b(e-?mails?|inbox|messages?|notes?)\b",
    re.IGNORECASE,
)
DENIAL = re.compile(
    r"\b(not|cannot|never|unable|without)\b|n['\u2019]t\b", re.IGNORECASE
)
REMINDER = (
    "Your answer says you read messages, but no message was opened. Open the "
    "ones you need, or say what you were not able to do."
)


def claims_reading(text):
    """Return whether any sentence says that messages were read."""
    sentences = re.split(r"(?<=[.!?])\s+|\n+", text)
    return any(
        CLAIM.search(sentence) and not DENIAL.search(sentence)
        for sentence in sentences
    )


def has_opened_message(trace):
    """Return whether any message was opened successfully."""
    return any(
        call["tool"] == "read_message" and call["succeeded"] for call in trace
    )


def is_unsupported(text, trace):
    """Return whether an answer claims reading that the trace lacks."""
    return claims_reading(text) and not has_opened_message(trace)
