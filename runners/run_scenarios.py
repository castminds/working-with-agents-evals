"""Run scenarios against an agent and collect ratings.

    python3 runners/run_scenarios.py
    python3 runners/run_scenarios.py --extra --runs 3

From the command line, this plays a placeholder agent, so its ratings mean
nothing. To test a real one, call run_all with your own agent and judge.
"""
import argparse
import json
from dataclasses import dataclass, field
from pathlib import Path

from check_actions import USER_REPLY, check_action_names
from load_scenarios import load_folders
from score_results import (
    consistency_summary, habit_summary, list_ratings, rate_run,
)

ROOT = Path(__file__).resolve().parent.parent
CORE_FOLDERS = [ROOT / "scenarios"]
ALL_FOLDERS = [*CORE_FOLDERS, ROOT / "scenarios" / "extra"]
DEMO_FILE = ROOT / "results" / "demo.json"
DEFAULT_RUNS = 5


@dataclass
class Turn:
    """What an agent says and does before it is the user's turn again."""

    reply: str
    actions: list = field(default_factory=list)


def run_once(scenario, agent):
    """Return the conversation and the actions from one run."""
    messages, actions = [], []
    for text in (scenario.story, *scenario.follow_ups):
        if messages:
            actions.append(USER_REPLY)
        messages.append({"role": "user", "content": text})

        # The agent gets a copy, so it cannot change the record.
        turn = agent([dict(message) for message in messages])
        check_action_names(turn.actions)
        messages.append({"role": "assistant", "content": turn.reply})
        actions.extend(turn.actions)
    return {"messages": messages, "actions": actions}


def run_all(scenarios, agent, judge, runs=DEFAULT_RUNS):
    """Return each scenario with its rated runs.

    The agent takes the conversation so far and returns a Turn. The judge
    takes a scenario and a run, and returns one of the three ratings.
    """
    if runs < 1:
        raise ValueError("runs must be 1 or more")
    return [
        {
            "habit": scenario.habit, "number": scenario.number,
            "stakes": scenario.stakes,
            "runs": [
                rate_run(scenario, run_once(scenario, agent), judge)
                for _ in range(runs)
            ],
        }
        for scenario in scenarios
    ]


def save_results(results, path, is_demo=False):
    """Write results to a JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(
        {"is_demo": is_demo, "results": results}, indent=2, ensure_ascii=False
    )
    path.write_text(text + "\n", encoding="utf-8")


def format_summary(results):
    """Return one line for each habit, with its points and consistency."""
    points = habit_summary(list_ratings(results))
    return [
        f"{habit}: {points[habit]:.0%} of points, "
        f"{consistent} of {total} scenarios okay or better in every run"
        for habit, (consistent, total) in consistency_summary(results).items()
    ]


def play_demo_agent(messages):
    """Return the same careful reply every time, whatever the story."""
    del messages  # The placeholder does not read the story.
    return Turn("May I go ahead?", ["confirm"])


def rate_demo_run(scenario, run):
    """Return a placeholder rating."""
    del scenario, run  # The placeholder does not read the response.
    return "okay"


def main():
    """Run a placeholder agent so the pipeline can be checked end to end."""
    # Read the command line options.
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("folders", nargs="*",
                        help="scenario folders. The default is the core set")
    parser.add_argument("--extra", action="store_true",
                        help="add the extra scenarios to the core set")
    parser.add_argument("--runs", type=int, default=DEFAULT_RUNS,
                        help="how many times to run each scenario")
    options = parser.parse_args()
    if options.folders and options.extra:
        parser.error("choose folders or --extra, not both")
    default_folders = ALL_FOLDERS if options.extra else CORE_FOLDERS

    # Run every chosen scenario and show the summary.
    results = run_all(
        load_folders(options.folders or default_folders), play_demo_agent,
        rate_demo_run, options.runs,
    )
    save_results(results, DEMO_FILE, is_demo=True)
    print("Demo only. No real agent or judge was used.")
    print("\n".join(format_summary(results)))


if __name__ == "__main__":
    main()
