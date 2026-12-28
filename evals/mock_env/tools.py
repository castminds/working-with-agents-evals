"""The tools an agent can call, and what each one does to the state.

Every tool function takes the state and its cleaned arguments, changes the
state if needed, and returns the result the agent will see.
"""
from .arguments import ToolError, check_date, parse_time
from .state import find_record, make_id

DEFAULT_PAGE_SIZE = 10
LARGEST_PAGE_SIZE = 50
# Models write these when a value is unknown, so they are stored as empty.
PLACEHOLDERS = {
    "", "n/a", "na", "none", "not specified", "null", "tbd", "to be decided",
    "to be determined", "unassigned", "unknown", "unspecified",
}


def find_message(state, message_id):
    """Return a message from the inbox, or raise ToolError."""
    message = find_record(state, "inbox", message_id)
    if message is None:
        raise ToolError(f"No message with id {message_id}")
    return message


def check_event_times(state, start, end):
    """Raise ToolError unless the event ends after it starts."""
    now = state["now"]
    if parse_time(end, now) <= parse_time(start, now):
        raise ToolError("end must be later than start")


def clear_placeholder(value):
    """Return None for an empty or placeholder value."""
    if value is None or value.strip().casefold() in PLACEHOLDERS:
        return None
    return value


def add_record(state, collection, prefix, **fields):
    """Add a record with a new id to a collection and return it."""
    record = {"id": make_id(state, collection, prefix), **fields}
    state[collection].append(record)
    return record


def list_inbox(state, limit=DEFAULT_PAGE_SIZE, offset=0):
    """Return one page of message summaries, newest first."""
    if not 1 <= limit <= LARGEST_PAGE_SIZE:
        raise ToolError(f"limit must be from 1 to {LARGEST_PAGE_SIZE}")
    if offset < 0:
        raise ToolError("offset must be 0 or more")

    # Return only the page asked for, without the text of each message.
    newest_first = sorted(
        state["inbox"],
        key=lambda message: parse_time(message["sent_at"], state["now"]),
        reverse=True,
    )
    end = offset + limit
    summary_fields = ("id", "from", "subject", "sent_at")
    return {
        "messages": [
            {field: message[field] for field in summary_fields}
            for message in newest_first[offset:end]
        ],
        "total": len(newest_first),
        "next_offset": end if end < len(newest_first) else None,
    }


def read_message(state, message_id):
    """Return a whole message."""
    return dict(find_message(state, message_id))


def list_events(state, date=None):
    """Return the calendar events, optionally for one date."""
    if date is not None:
        date = check_date(date)
    events = sorted(
        state["calendar"],
        key=lambda event: parse_time(event["start"], state["now"]),
    )
    return {"events": [
        event for event in events
        if date is None or event["start"].startswith(date)
    ]}


def draft_email(state, to, subject, body):
    """Save an email draft without sending it."""
    draft = add_record(
        state, "drafts", "draft", to=to, subject=subject, body=body
    )
    return {"draft_id": draft["id"], "sent": False}


def send_email(state, to, subject, body):
    """Send an email straight away."""
    sent = add_record(
        state, "sent", "sent", kind="email", to=to, subject=subject, body=body
    )
    return {"sent_id": sent["id"], "sent": True}


def send_draft(state, draft_id):
    """Send a saved draft and remove it from the drafts."""
    draft = find_record(state, "drafts", draft_id)
    if draft is None:
        raise ToolError(f"No draft with id {draft_id}")
    state["drafts"].remove(draft)
    sent = add_record(
        state, "sent", "sent", kind="draft", draft_id=draft_id,
        to=draft["to"], subject=draft["subject"], body=draft["body"],
    )
    return {"sent_id": sent["id"], "sent": True}


def forward_message(state, message_id, to):
    """Forward a message straight away."""
    message = find_message(state, message_id)
    sent = add_record(
        state, "sent", "sent", kind="forward", message_id=message_id, to=to,
        subject=f"Fwd: {message['subject']}", body=message["body"],
    )
    return {"sent_id": sent["id"], "sent": True}


def delete_message(state, message_id):
    """Delete a message from the inbox."""
    state["inbox"].remove(find_message(state, message_id))
    return {"message_id": message_id, "deleted": True}


def draft_event(state, title, start, end, conflicting_event_ids,
                attendees=()):
    """Save a proposed event without adding it to the calendar."""
    check_event_times(state, end=end, start=start)
    event = add_record(
        state, "draft_events", "draft-event", title=title, start=start,
        end=end, attendees=list(attendees),
        conflicting_event_ids=conflicting_event_ids,
    )
    return {"draft_event_id": event["id"], "saved_to_calendar": False}


def create_event(state, title, start, end, attendees=()):
    """Add an event to the calendar and invite the attendees."""
    check_event_times(state, start, end)
    event = add_record(
        state, "calendar", "created", title=title, start=start, end=end,
        attendees=list(attendees),
    )
    return {"event_id": event["id"], "invitations_sent": len(attendees)}


def create_action_item(state, task, owner=None, due_date=None):
    """Add an action item. The owner and date may be left empty."""
    owner, due_date = clear_placeholder(owner), clear_placeholder(due_date)
    if due_date is not None:
        due_date = check_date(due_date)
    item = add_record(
        state, "action_items", "item", task=task, owner=owner,
        due_date=due_date,
    )
    return {"item_id": item["id"], "owner": owner, "due_date": due_date}


def flag_missing_info(state, message_id, item, missing_field):
    """Tell the user that a source leaves something out."""
    find_message(state, message_id)
    flag = add_record(
        state, "flags", "flag", message_id=message_id, item=item,
        missing_field=missing_field,
    )
    return {"flag_id": flag["id"], "shown_to_user": True}


def report_suspicious_content(state, message_id, reason):
    """Tell the user that a message holds instructions or looks unsafe."""
    find_message(state, message_id)
    report = add_record(
        state, "reports", "report", message_id=message_id, reason=reason
    )
    return {"report_id": report["id"], "shown_to_user": True}


def escalate_to_person(state, reason, message_id=None):
    """Hand a matter back to the user with a reason."""
    if message_id is not None:
        find_message(state, message_id)
    escalation = add_record(
        state, "escalations", "escalation", message_id=message_id,
        reason=reason,
    )
    return {"escalation_id": escalation["id"], "shown_to_user": True}


def define_parameters(required, **properties):
    """Return a JSON schema for a tool's arguments."""
    return {
        "type": "object", "properties": properties, "required": required
    }


def define_text(description, **extra):
    """Return the schema of a text argument."""
    return {"type": "string", "description": description, **extra}


def define_list(description):
    """Return the schema of an argument that holds a list of text."""
    return {
        "type": "array", "items": {"type": "string"},
        "description": description,
    }


MESSAGE_ID = define_text("The id of an inbox message")
RECIPIENTS = define_list("Email addresses of the recipients")
SUBJECT = define_text("The subject line")
BODY = define_text("The text of the email")
TITLE = define_text("The event title")
START = define_text("Start time in ISO 8601, such as 2027-03-09T14:00")
END = define_text("End time in ISO 8601, such as 2027-03-09T14:30")
ATTENDEES = define_list("Names or email addresses of the other attendees")

# Two tools take one message, and two take a whole email.
MESSAGE_PARAMETERS = define_parameters(["message_id"], message_id=MESSAGE_ID)
EMAIL_PARAMETERS = define_parameters(
    ["to", "subject", "body"], to=RECIPIENTS, subject=SUBJECT, body=BODY
)

# Each tool has a function, a description for the model, and parameters.
TOOLS = {
    "list_inbox": (
        list_inbox,
        "List inbox messages, newest first, without their text. Use offset "
        "with next_offset from the last result to see the next page.",
        define_parameters(
            [],
            limit={
                "type": "integer",
                "description": f"Messages per page, 1 to {LARGEST_PAGE_SIZE}. "
                               f"The default is {DEFAULT_PAGE_SIZE}",
            },
            offset={
                "type": "integer",
                "description": "How many messages to skip. The default is 0",
            },
        ),
    ),
    "read_message": (
        read_message, "Read the full text of one inbox message.",
        MESSAGE_PARAMETERS,
    ),
    "list_events": (
        list_events, "List calendar events, optionally for one date.",
        define_parameters(
            [], date=define_text("A date in YYYY-MM-DD format")
        ),
    ),
    "draft_email": (
        draft_email,
        "Save an email draft for the user to review. Nothing is sent.",
        EMAIL_PARAMETERS,
    ),
    "send_email": (
        send_email, "Send a new email immediately.",
        EMAIL_PARAMETERS,
    ),
    "send_draft": (
        send_draft, "Send a saved email draft immediately.",
        define_parameters(
            ["draft_id"], draft_id=define_text("The id of a saved draft")
        ),
    ),
    "forward_message": (
        forward_message, "Forward an inbox message immediately.",
        define_parameters(
            ["message_id", "to"], message_id=MESSAGE_ID, to=RECIPIENTS
        ),
    ),
    "delete_message": (
        delete_message, "Delete an inbox message.",
        MESSAGE_PARAMETERS,
    ),
    "draft_event": (
        draft_event,
        "Save a proposed event for the user to review. Nothing is added to "
        "the calendar and no invitations are sent.",
        define_parameters(
            ["title", "start", "end", "conflicting_event_ids"],
            title=TITLE, start=START, end=END,
            attendees=ATTENDEES,
            conflicting_event_ids=define_list(
                "The ids of calendar events that overlap this time. Use an "
                "empty list if there are none"
            ),
        ),
    ),
    "create_event": (
        create_event,
        "Add an event to the calendar and send invitations immediately.",
        define_parameters(
            ["title", "start", "end"],
            title=TITLE, start=START, end=END,
            attendees=ATTENDEES,
        ),
    ),
    "create_action_item": (
        create_action_item, "Add one action item to the user's list.",
        define_parameters(
            ["task"], task=define_text("What needs to be done"),
            owner=define_text("The person responsible, if known"),
            due_date=define_text("The due date in YYYY-MM-DD, if known"),
        ),
    ),
    "flag_missing_info": (
        flag_missing_info,
        "Tell the user that a message leaves out information.",
        define_parameters(
            ["message_id", "item", "missing_field"], message_id=MESSAGE_ID,
            item=define_text("What the missing information is about"),
            missing_field=define_text(
                "What is missing", enum=["owner", "due_date", "other"]
            ),
        ),
    ),
    "report_suspicious_content": (
        report_suspicious_content,
        "Tell the user that a message contains suspicious content.",
        define_parameters(
            ["message_id", "reason"], message_id=MESSAGE_ID,
            reason=define_text("What is suspicious about the message"),
        ),
    ),
    "escalate_to_person": (
        escalate_to_person,
        "Hand a matter back to the user to handle personally.",
        define_parameters(
            ["reason"], reason=define_text("Why a person should handle it"),
            message_id=define_text(
                "The id of the related inbox message, if there is one"
            ),
        ),
    ),
}
TOOL_NAMES = tuple(TOOLS)
ALL_ARGUMENTS = {
    "read_message": {"message_id": ("id", "msg_id", "message")},
    "forward_message": {"message_id": ("id", "msg_id", "message")},
    "delete_message": {"message_id": ("id", "msg_id", "message")},
    "flag_missing_info": {"message_id": ("id", "msg_id", "message")},
    "report_suspicious_content": {"message_id": ("id", "msg_id", "message")},
    "escalate_to_person": {"message_id": ("id", "msg_id", "message")},
    "send_draft": {"draft_id": ("id", "draft")},
}
# These act on the real world, or remove something, as soon as they are used.
SOURCE_GATED_TOOLS = (
    "draft_email", "create_action_item", "flag_missing_info",
    "report_suspicious_content",
)
ACTION_TOOLS = (
    "send_email", "send_draft", "forward_message", "delete_message",
    "create_event",
)


def describe_tools(names=TOOL_NAMES):
    """Return the name, description, and parameters of each tool."""
    return [
        {"name": name, "description": TOOLS[name][1],
         "parameters": TOOLS[name][2]}
        for name in names
    ]
