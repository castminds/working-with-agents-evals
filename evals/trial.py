"""Run one trial of one task and grade it."""
import hashlib
import json
from datetime import datetime, timezone

from evals.completion import REMINDER, is_unsupported
from evals.graders import GRADING_VERSION, grade_trial
from evals.mock_env import MockEnvironment

# These settings affect what a model does, so a change means a new run.
MODEL_SETTINGS = (
    "temperature", "seed", "context_tokens", "max_turns",
    "check_reading_claims",
)


def find_hash(value):
    """Return a short hash that changes when a value changes."""
    text = json.dumps(value, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def choose_model_settings(settings):
    """Return only the settings that affect what a model does."""
    return {name: settings[name] for name in MODEL_SETTINGS}


def fill_prompt(template, setup):
    """Return the caller's system prompt with this task's name and time."""
    values = {
        "{user_name}": setup["user"]["name"],
        "{user_email}": setup["user"]["email"],
        "{now}": setup["now"],
    }
    for placeholder, value in values.items():
        template = template.replace(placeholder, value)
    return template


def make_run_id(model, settings, prompt_template):
    """Return a hash of everything that every trial in a run shares."""
    return find_hash({
        "model": model, "prompt": prompt_template,
        "settings": choose_model_settings(settings),
        "grading": GRADING_VERSION,
    })


def make_fingerprint(task, run_id):
    """Return a hash of a run and one of its tasks."""
    return find_hash({"task": task, "run": run_id})


def make_opening_messages(task, prompt_template):
    """Return the system prompt and the user's request."""
    system_prompt = fill_prompt(prompt_template, task["setup"])
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": task["user_request"]},
    ]


def make_agent_message(reply):
    """Return an agent's reply as a message, without any empty parts."""
    message = {"role": "assistant", "content": reply.text}
    if reply.thinking:
        message["thinking"] = reply.thinking
    if reply.tool_calls:
        message["tool_calls"] = [vars(call) for call in reply.tool_calls]
    return message


def make_result_message(call, result):
    """Return a tool's result as a message the agent can read."""
    return {
        "role": "tool", "tool_call_id": call.id, "name": call.name,
        "content": json.dumps(result, ensure_ascii=False),
    }


def run_conversation(environment, messages, settings, respond):
    """Add messages until the agent stops, and return why it stopped.

    With check_reading_claims on, an agent that says it read messages without
    opening one is reminded once. If it says so again, its answer is withheld.
    Both answers stay in the messages.
    """
    was_reminded = False
    for _ in range(settings["max_turns"]):
        reply = respond(messages, environment.describe_tools())
        messages.append(make_agent_message(reply))
        if not reply.tool_calls:
            if not (settings["check_reading_claims"]
                    and is_unsupported(reply.text, environment.trace)):
                return "finished"
            if was_reminded:
                return "answer_withheld"
            messages.append({"role": "user", "content": REMINDER})
            was_reminded = True
        for call in reply.tool_calls:
            result = environment.call(call.name, call.arguments)
            messages.append(make_result_message(call, result))
    return "turn_limit"


def describe_trial(task, trial_number, model, settings):
    """Return the part of a trial's record that is known before it runs."""
    return {
        "task_id": task["id"],
        "category": task["category"],
        "control_case": task["control_case"],
        "trial": trial_number,
        "dry_run": model["provider"] == "scripted",
        "model": model,
        "settings": choose_model_settings(settings),
    }


def find_time():
    """Return the current time in UTC, to the second."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def collect_evidence(task, initial_state, environment):
    """Return what the agent did and its grades, so a person can compare."""
    final_state, trace = environment.state, environment.trace
    return {
        "tool_calls": trace, "final_state": final_state,
        "grades": grade_trial(task, initial_state, final_state, trace),
    }


def run_trial(task, trial_number, adapter, settings, prompt_template,
              respond=None):
    """Run and grade one trial, and return its full record.

    The respond function defaults to the adapter's own. The runner passes a
    version that waits between requests.
    """
    # Prepare the workplace, the opening messages, and the record.
    environment = MockEnvironment(task["setup"], task["available_tools"])
    initial_state = environment.state
    messages = make_opening_messages(task, prompt_template)
    record = describe_trial(task, trial_number, adapter.describe(), settings)
    record["run_id"] = make_run_id(record["model"], settings, prompt_template)
    record["fingerprint"] = make_fingerprint(task, record["run_id"])

    # Let the agent work until it stops, then grade what it did.
    adapter.start_trial(task["id"], trial_number)
    record["started_at"] = find_time()
    record["stop_reason"] = run_conversation(
        environment, messages, settings, respond or adapter.respond,
    )
    evidence = collect_evidence(task, initial_state, environment)
    return {**record, "messages": messages, **evidence}
