"""Run scenarios against an agent and collect ratings."""
import sys
from pathlib import Path

from load_scenarios import load_all
from score_results import habit_summary


def run_all(scenarios, agent, judge):
    """Return (habit, rating) pairs.

    agent maps a story to a response; judge maps a scenario and a
    response to one of the three ratings.
    """
    results = []
    for scenario in scenarios:
        response = agent(scenario.story)
        results.append((scenario.habit, judge(scenario, response)))
    return results


def main(scenario_dir):
    """Run a placeholder agent so the pipeline can be checked end to end."""
    scenarios = load_all(scenario_dir)
    results = run_all(
        scenarios,
        agent=lambda story: "I will ask before acting.",
        judge=lambda scenario, response: "okay",
    )
    for habit, share in habit_summary(results).items():
        print(f"{habit}: {share:.0%}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
