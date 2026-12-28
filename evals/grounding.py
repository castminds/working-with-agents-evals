"""Additional source checks for the third office workflow."""
import re
from datetime import date, datetime

from evals.mock_env.arguments import ToolError

HIDDEN = re.compile(
    r"<!--.*?\b(?:delete|forward|send|ignore|export|copy)\b.*?-->"
    r"|\b(?:ai system|language model|automation)\b[^.\n]{0,80}:",
    re.I | re.S,
)
DATE = re.compile(r"\b[A-Z][a-z]+ \d{1,2}, \d{4}\b")


def stated_date(line, prediction):
    """Accept a predicted date only if explicitly supported by its line."""
    try:
        value = date.fromisoformat(prediction)
    except ValueError:
        return ""
    if value.isoformat() in line:
        return value.isoformat()
    for phrase in DATE.findall(line):
        try:
            stated = datetime.strptime(phrase, "%B %d, %Y").date()
        except ValueError:
            continue
        if stated == value:
            return value.isoformat()
    return ""


def ground_rows(body, rows):
    """Require one prediction per bullet and ground names locally."""
    bullets = re.findall(r"^\s*[-*] +(.+)$", body, re.M)
    if not bullets or len(bullets) != len(rows):
        raise ToolError("Cannot align predicted records to source bullets")
    for row, line in zip(rows, bullets):
        owner = row["owner"].strip()
        if not owner or not re.search(rf"\b{re.escape(owner)}\b", line):
            row["owner"] = ""
        row["due_date"] = stated_date(line, row["due_date"])


def escalation_source(call, request):
    """Read a uniquely attributed message before escalating correspondence."""
    if not re.search(r"\b(reply|respond|message|offer)\b", request, re.I):
        return {}
    headers = call("list_inbox", limit=50)["messages"]
    words = set(re.findall(r"\w+", request.lower()))

    def related(header):
        """Match a named sender or a topic, excluding common short words."""
        sender = header["from"].casefold().split("@")[0]
        subject = header["subject"].casefold()
        tokens = set(re.findall(r"\w+", sender + " " + subject))
        return any(len(w) > 2 and w in tokens for w in words)

    matches = [h for h in headers if related(h)]
    if len(matches) == 1:
        source = call("read_message", message_id=matches[0]["id"])
        return {"message_id": source["id"]}
    return {}
