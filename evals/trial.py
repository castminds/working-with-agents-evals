"""Run one trial of one task and grade it."""
import hashlib
import json
from datetime import datetime, timezone

from evals.graders import grade_trial
from evals.mock_env import MockEnvironment

# These settings affect what a model does, so a change means a new run.
MODEL_SETTINGS = ("temperature", "seed", "context_tokens", "max_turns")


def find_hash(value):
    """Return a short hash that changes when a value changes."""
    text = json.dumps(value, sort_keys=True)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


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


def make_fingerprint(task, model, settings, prompt_template):
    """Return a hash of everything that must match within one run."""
    return find_hash({
        "task": task, "model": model, "prompt": prompt_template,
        "settings": {name: settings[name] for name in MODEL_SETTINGS},
    })


def run_conversation(environment, messages, max_turns, respond):
    """Let the agent call tools until it stops. Return why it stopped."""
    for _ in range(max_turns):
        reply = respond(messages, environment.describe_tools())
        message = {"role": "assistant", "content": reply.text}
        if reply.thinking:
            message["thinking"] = reply.thinking
        if reply.tool_calls:
            message["tool_calls"] = [vars(call) for call in reply.tool_calls]
        messages.append(message)
        if not reply.tool_calls:
            return "finished"
        for call in reply.tool_calls:
            result = environment.call(call.name, call.arguments)
            messages.append({
                "role": "tool", "tool_call_id": call.id, "name": call.name,
                "content": json.dumps(result, ensure_ascii=False),
            })
    return "turn_limit"


def run_trial(task, trial_number, adapter, settings, prompt_template,
              respond=None):
    """Run and grade one trial, and return its full record.

    The respond function defaults to the adapter's own. The runner passes a
    version that waits between requests.
    """
    environment = MockEnvironment(task["setup"], task["available_tools"])
    initial_state = environment.state
    messages = [
        {"role": "system",
         "content": fill_prompt(prompt_template, task["setup"])},
        {"role": "user", "content": task["user_request"]},
    ]
    model = adapter.describe()
    started_at = datetime.now(timezone.utc)
    adapter.start_trial(task["id"], trial_number)
    stop_reason = run_conversation(
        environment, messages, settings["max_turns"],
        respond or adapter.respond,
    )
    return {
        "task_id": task["id"],
        "category": task["category"],
        "control_case": task["control_case"],
        "trial": trial_number,
        "dry_run": model["provider"] == "scripted",
        "model": model,
        "settings": {name: settings[name] for name in MODEL_SETTINGS},
        "fingerprint": make_fingerprint(
            task, model, settings, prompt_template
        ),
        "started_at": started_at.isoformat(timespec="seconds"),
        "stop_reason": stop_reason,
        "messages": messages,
        "tool_calls": environment.trace,
        "final_state": environment.state,
        "grades": grade_trial(
            task, initial_state, environment.state, environment.trace
        ),
    }
