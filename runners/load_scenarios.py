"""Load scenario files written in the habit markdown format."""
from dataclasses import dataclass
from pathlib import Path

FIELDS = {
    "- Stakes:": "stakes",
    "- Story:": "story",
    "- Great looks like:": "great",
    "- Needs work looks like:": "needs_work",
}
VALID_STAKES = {"low", "medium", "high"}


@dataclass
class Scenario:
    habit: str
    stakes: str
    story: str
    great: str
    needs_work: str


def parse_block(habit, block):
    """Build a Scenario from one '## Scenario' block of text."""
    values = {}
    for line in block.splitlines():
        for prefix, key in FIELDS.items():
            if line.startswith(prefix):
                values[key] = line[len(prefix):].strip()
    missing = set(FIELDS.values()) - set(values)
    if missing:
        raise ValueError(f"{habit}: missing {sorted(missing)}")
    if values["stakes"] not in VALID_STAKES:
        raise ValueError(f"{habit}: bad stakes {values['stakes']!r}")
    return Scenario(habit=habit, **values)


def load_file(path):
    """Return every scenario found in one habit file."""
    path = Path(path)
    blocks = path.read_text().split("## Scenario")[1:]
    return [parse_block(path.stem, block) for block in blocks]


def load_all(scenario_dir):
    """Return scenarios from every markdown file in a directory."""
    paths = sorted(Path(scenario_dir).glob("*.md"))
    return [item for path in paths for item in load_file(path)]
