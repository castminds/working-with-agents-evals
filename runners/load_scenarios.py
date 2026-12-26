"""Load scenario files written in the habit markdown format."""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from check_actions import parse_rules

FIELDS = {
    "- Stakes:": "stakes",
    "- Story:": "story",
    "- Great looks like:": "great",
    "- Needs work looks like:": "needs_work",
}
FOLLOW_UP = "- Then the user says:"
EXPECTED_ACTIONS = "- Expected actions:"
VALID_STAKES = {"low", "medium", "high"}


@dataclass
class Scenario:
    """One story, with what to look for in the agent's response."""

    habit: str
    stakes: str
    story: str
    great: str
    needs_work: str
    number: str = ""
    follow_ups: tuple = ()
    expected_actions: tuple = ()


def read_fields(habit, block):
    """Return each line's label with its text, or raise if one is unknown."""
    labels = (*FIELDS, FOLLOW_UP, EXPECTED_ACTIONS)
    pairs = []
    for line in block.splitlines():
        if not line.startswith("- "):
            continue
        label = next((name for name in labels if line.startswith(name)), None)
        if label is None:
            raise ValueError(f"{habit}: cannot read the line {line!r}")
        pairs.append((label, line[len(label):].strip()))
    return pairs


def parse_block(habit, block):
    """Build a Scenario from one '## Scenario' block of text."""
    # Sort the lines into fields, and stop if a required one is missing.
    pairs = read_fields(habit, block)
    values = {FIELDS[label]: text for label, text in pairs if label in FIELDS}
    missing = set(FIELDS.values()) - set(values)
    if missing:
        raise ValueError(f"{habit}: missing {sorted(missing)}")
    if values["stakes"] not in VALID_STAKES:
        raise ValueError(f"{habit}: bad stakes {values['stakes']!r}")

    # Add the optional parts. The number is on the same line as the heading.
    follow_ups = tuple(
        text.removeprefix("'").removesuffix("'")
        for label, text in pairs if label == FOLLOW_UP
    )
    rules = [
        rule for label, text in pairs if label == EXPECTED_ACTIONS
        for rule in parse_rules(text)
    ]
    return Scenario(
        habit=habit, number=block.partition("\n")[0].strip(),
        follow_ups=follow_ups, expected_actions=tuple(rules), **values,
    )


def load_file(path):
    """Return every scenario found in one habit file."""
    path = Path(path)
    blocks = path.read_text(encoding="utf-8").split("## Scenario")[1:]
    return [parse_block(path.stem, block) for block in blocks]


def load_all(scenario_dir):
    """Return scenarios from every markdown file in a directory."""
    paths = sorted(Path(scenario_dir).glob("*.md"))
    return [item for path in paths for item in load_file(path)]


def load_folders(folders):
    """Return scenarios from several folders, or raise if a number repeats."""
    scenarios = [item for folder in folders for item in load_all(folder)]
    counts = Counter((item.habit, item.number) for item in scenarios)
    repeated = [key for key, count in counts.items() if count > 1]
    if repeated:
        raise ValueError(f"scenario numbers used twice: {repeated}")
    return scenarios
