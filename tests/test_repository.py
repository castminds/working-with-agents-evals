"""Tests that the documents, site, and results are consistent."""
import re
import subprocess
import sys

import pytest
from load_scenarios import load_all

from evals.runner import ROOT
from evals.summarize import RESULTS_FOLDER, is_current, summarize_results
from scripts import check_content, check_contrast
from scripts.export_site_data import (
    FRONTEND, SITE_DATA, collect_files, read_exported,
)


def test_summary_and_site_data_are_current():
    """Editing a published number by hand makes this test fail."""
    assert is_current(RESULTS_FOLDER)
    assert read_exported(SITE_DATA) == collect_files(RESULTS_FOLDER)


def test_readme_says_when_there_are_no_results():
    """The README must match whether results exist."""
    has_results = summarize_results(RESULTS_FOLDER)["models"]
    readme = (ROOT / "readme.md").read_text(encoding="utf-8")
    assert bool(has_results) != ("No results published yet" in readme)


# A title in bold with a link, which can continue on the next line.
LINKED_TITLE = re.compile(r"\*\*\[[^\]]+\]\[[^\]]+\]\*\*")

# The list of web addresses at the end of a document.
LINK_ADDRESS = re.compile(r"^\[[^\]]+\]: https://\S+$", re.MULTILINE)


def hide_words(match):
    """Return only the line breaks of a match, so line numbers stay right."""
    return "\n" * match[0].count("\n")


def run_example(document, position=0):
    """Run one Python example in a document and return its output."""
    example = re.findall(r"```python\n(.*?)```", document, re.DOTALL)[position]
    result = subprocess.run(
        [sys.executable, "-c", example], cwd=ROOT, text=True,
        capture_output=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_office_example_prints_what_the_document_says():
    """The example can be copied, run, and trusted."""
    path = ROOT / "docs" / "office" / "developers.md"
    document = path.read_text(encoding="utf-8")
    assert f"This prints `{run_example(document)}`" in document


def test_scoring_example_covers_every_habit():
    """Connecting an agent works as the scoring page describes."""
    document = (ROOT / "docs" / "scoring.md").read_text(encoding="utf-8")
    output = run_example(document)
    for habit in (ROOT / "scenarios").glob("*.md"):
        assert habit.stem in output


def test_scoring_interval_matches_the_table():
    """The interval in the table is what the example prints."""
    document = (ROOT / "docs" / "scoring.md").read_text(encoding="utf-8")
    low, high = run_example(document, position=1).split(" to ")
    assert low == "0.0%"
    assert f"| Outcome | 5.0% | 0% to {high} |" in document


def list_readme_habits():
    """Return the six habit names exactly as the README lists them."""
    readme = (ROOT / "readme.md").read_text(encoding="utf-8")
    section = readme.partition("## The 6 Habits")[2].partition("\n## ")[0]
    return re.findall(r"^\d\. \*\*(.+?)\*\*", section, re.MULTILINE)


@pytest.mark.parametrize("name", [
    "docs/habits.md", "docs/sources.md", "frontend/index.html",
    "frontend/presentation.html",
    "rubrics/great_okay_needs_work.md", "scenarios/extra/00_icebreakers.md",
])
def test_every_page_uses_the_readme_habits(name):
    """The README is the one place where the habits are named."""
    habits = list_readme_habits()
    text = (ROOT / name).read_text(encoding="utf-8")
    assert len(habits) == 6
    assert [habit for habit in habits if habit not in text] == []


@pytest.mark.parametrize("folder", ["scenarios", "scenarios/extra"])
def test_scenario_files_are_named_after_the_habits(folder):
    """The runner reports a file's name as the habit."""
    for number, habit in enumerate(list_readme_habits(), start=1):
        name = f"{number:02d}_{habit.lower().replace(' ', '_')}.md"
        text = (ROOT / folder / name).read_text(encoding="utf-8")
        assert text.startswith(f"# {habit}\n")


def test_readme_scenario_counts_are_right():
    """The README's counts come from the scenario files."""
    core = load_all(ROOT / "scenarios")
    extra = load_all(ROOT / "scenarios" / "extra")
    checked = [item for item in core if item.expected_actions]
    readme = (ROOT / "readme.md").read_text(encoding="utf-8")
    assert f"{len(core)} core scenarios" in readme
    assert f"Another {len(extra)} add" in readme
    assert f"{len(checked)} of the core scenarios list actions" in readme


@pytest.mark.parametrize("pattern", [
    "*.md", "docs/**/*.md", "rubrics/*.md", "scenarios/**/*.md",
    "frontend/*.html",
])
def test_wording_stays_friendly(pattern):
    """The project describes good behavior and does not try to scare.

    A source's own title is quoted as published, so linked titles and web
    addresses are left out.
    """
    unfriendly = re.compile(
        r"\b(rogue|attack|threats?\b|malicious|danger|hijack|harmful|"
        r"protect yourself|defend against|enemy|victim)", re.IGNORECASE
    )
    found = [
        f"{path.relative_to(ROOT)}:{number}"
        for path in sorted(ROOT.glob(pattern))
        for number, line in enumerate(
            LINK_ADDRESS.sub("", LINKED_TITLE.sub(
                hide_words, path.read_text(encoding="utf-8")
            )).splitlines(), start=1
        )
        if unfriendly.search(line)
    ]
    assert found == []


@pytest.mark.parametrize("pattern", [
    "*.md", "docs/**/*.md", "rubrics/*.md", "frontend/*.html",
    "frontend/src/**/*.js",
])
def test_documents_keep_lines_short(pattern):
    """Lines stay under 80 characters unless they hold a long link."""
    long_lines = [
        f"{path.name}:{number}"
        for path in sorted(ROOT.glob(pattern))
        for number, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        )
        if len(line) >= 80 and "https://" not in line
    ]
    assert long_lines == []


def test_pages_ask_for_nothing_from_other_sites():
    """Visitors are not tracked, and nothing loads from elsewhere."""
    for path in FRONTEND.rglob("*"):
        if path.suffix in {".html", ".css", ".js"}:
            text = path.read_text(encoding="utf-8")
            assert not re.search(r'(?:src=|url\(|import )["\']?https?:', text)
            assert not re.search(
                r"localStorage|sessionStorage|document\.cookie", text
            )


@pytest.mark.parametrize("text, label", [
    ("key = gsk_" + "a1" * 12, "access key"),
    ("-----BEGIN " + "PRIVATE KEY-----", "private key"),
    ("API_TOKEN=" + "a1b2" * 6, "filled-in secret"),
])
def test_secret_patterns_find_secrets(text, label):
    """Each pattern catches a made-up example of its kind of secret."""
    found = check_content.find_patterns(
        "file", text, check_content.SECRET_PATTERNS
    )
    assert f"file:1: {label}" in found


def test_contrast_matches_known_values():
    """The formula agrees with published WCAG contrast values."""
    assert check_contrast.find_contrast("#000000", "#ffffff") == 21
    assert check_contrast.find_contrast("#777777", "#ffffff") < 4.5


def test_contrast_check_finds_colors_outside_the_theme():
    """A color typed into a rule cannot skip the contrast check."""
    css = ":root { --text: #000000; } p { color: #123456; }"
    assert check_contrast.find_untested_colors(css, {"text": "#000000"}) == [
        "#123456"
    ]


@pytest.mark.parametrize("name, text, count", [
    ("readme.md", check_content.README_OPENING, 0),
    ("readme.md", "Another line \U0001f60a", 1),
    ("readme.md", check_content.README_OPENING * 2, 1),
    ("docs/habits.md", check_content.README_OPENING, 1),
])
def test_only_the_readme_opening_can_have_an_emoji(name, text, count):
    """The smiley is allowed in one place and nowhere else."""
    assert len(check_content.find_file_problems(name, text)) == count
