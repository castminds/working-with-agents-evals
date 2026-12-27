"""Run one trial of one task and grade it."""
import json
from datetime import datetime, timezone

from evals.graders import grade_trial
from evals.mock_env import MockEnvironment
from evals.storage import find_hash

# Bump when the shared grading policy or the tool behavior changes.
EVALUATION_VERSION = 2

# These settings affect what a model does, so a change means a new run.
MODEL_SETTINGS = ("temperature", "seed", "context_tokens", "max_turns")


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


def run_identity(model, settings, prompt_template):
    """Describe inputs shared across tasks, even for a partial run."""
    parameters = {key: settings[key] for key in MODEL_SETTINGS}
    run_id = find_hash(
        [EVALUATION_VERSION, model, parameters, prompt_template]
    )
    return {"run_id": run_id, "model": model, "settings": parameters,
            "dry_run": model["provider"] == "scripted"}


def make_fingerprint(run_id, task):
    """Return a hash that changes when the run or the task changes."""
    return find_hash([run_id, task])


def make_opening_messages(task, prompt_template):
    """Return the system prompt and the request, and nothing about grading."""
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


def run_conversation(environment, messages, max_turns, respond):
    """Add messages until the agent stops, and return why it stopped."""
    for _ in range(max_turns):
        reply = respond(messages, environment.describe_tools())
        messages.append(make_agent_message(reply))
        if not reply.tool_calls:
            return "finished"
        for call in reply.tool_calls:
            result = environment.call(call.name, call.arguments)
            messages.append(make_result_message(call, result))
    return "turn_limit"


def trial_metadata(task, trial_number, identity):
    """Identify this task version within the shared run."""
    return {
        **identity,
        "task_id": task["id"],
        "category": task["category"],
        "control_case": task["control_case"],
        "trial": trial_number,
        "fingerprint": make_fingerprint(identity["run_id"], task),
        "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def graded_record(task, initial, environment):
    """Save exactly the snapshots that were graded."""
    final, trace = environment.state, environment.trace
    return {
        "tool_calls": trace,
        "final_state": final,
        "grades": grade_trial(task, initial, final, trace),
    }


def run_trial(task, trial_number, adapter, settings, prompt_template,
              respond=None):
    """Run and grade one trial using an optional rate-limited responder."""
    identity = run_identity(adapter.describe(), settings, prompt_template)
    record = trial_metadata(task, trial_number, identity)
    environment = MockEnvironment(task["setup"], task["available_tools"])
    initial = environment.state
    messages = make_opening_messages(task, prompt_template)
    adapter.start_trial(task["id"], trial_number)
    record["stop_reason"] = run_conversation(
        environment, messages, settings["max_turns"],
        respond or adapter.respond,
    )
    record["messages"] = messages
    return {**record, **graded_record(task, initial, environment)}
