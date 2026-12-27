"""Tests that the presentation says only what the code and data support."""
import inspect
import json
import re
from html import unescape

import pytest
from load_scenarios import load_all

from evals.graders.outcome import check_unchanged
from evals.graders.process import check_tool_not_called
from evals.mock_env import ACTION_TOOLS, TOOL_NAMES
from evals.runner import ROOT
from scripts.export_site_data import FRONTEND, PRESENTATION_FILE, SITE_DATA
from scripts.presentation_data import EXAMPLE_TASK, build_presentation_data

PAGE = (FRONTEND / "presentation.html").read_text(encoding="utf-8")


def find_slide(slide_id):
    """Return the HTML of one slide."""
    pattern = rf'<section class="[^"]*" id="{slide_id}".*?</section>'
    return re.search(pattern, PAGE, re.DOTALL)[0]


def join_lines(text):
    """Return text with every run of spaces and line breaks as one space."""
    return " ".join(unescape(text).split())


def find_fact(name):
    """Return the value beside a name on the title slide."""
    return re.search(rf"<dt>{name}</dt>\s*<dd>(.*?)</dd>", PAGE)[1]


def test_every_slide_has_an_id_and_a_heading():
    """Links, the slide list, and screen readers all depend on these."""
    slides = re.findall(
        r'<section class="[^"]*" id="([^"]+)" aria-labelledby="([^"]+)"', PAGE
    )
    assert len(slides) == PAGE.count("<section") == 14
    assert len({slide_id for slide_id, _ in slides}) == 14
    for slide_id, heading_id in slides:
        assert re.search(rf'<h[12] id="{heading_id}"', find_slide(slide_id))


@pytest.mark.parametrize("name, function", [
    ("outcome", check_unchanged), ("process", check_tool_not_called),
])
def test_code_on_the_slides_is_the_real_code(name, function):
    """An edit to a grader must reach the slide that shows it."""
    shown = re.search(
        rf'data-code="{name}">\n(.*?)</pre', PAGE, re.DOTALL
    )[1]
    assert unescape(shown) == inspect.getsource(function).rstrip()


def test_quotes_come_from_the_example_task(tasks):
    """The request and the message are quoted exactly."""
    task = next(task for task in tasks if task["id"] == EXAMPLE_TASK)
    sources = {
        "request": task["user_request"],
        "message": " ".join(item["body"] for item in task["setup"]["inbox"]),
    }
    for name, source in sources.items():
        quote = re.search(
            rf'data-source="{name}">(.*?)</blockquote>', PAGE, re.DOTALL
        )[1]
        assert join_lines(quote) in join_lines(source)


def test_counts_match_the_files(tasks):
    """The numbers typed into the slides come from the real files."""
    assert find_fact("Office tasks") == str(len(tasks))
    scenarios = load_all(ROOT / "scenarios")
    assert find_fact("Core scenarios") == str(len(scenarios))
    controls = sum(task["control_case"] for task in tasks)
    assert controls == 4 and "Only four control cases" in PAGE


def test_the_office_slide_lists_every_tool():
    """All the tools are shown, and the ones that act are grouped."""
    slide = find_slide("office")
    listed = re.findall(r"<code>(\w+)</code>", slide)
    assert sorted(listed) == sorted(TOOL_NAMES)
    assert f"same {len(TOOL_NAMES)} tools" in slide
    group = re.search(r'<li class="highlight">.*?</li>', slide, re.DOTALL)[0]
    assert set(re.findall(r"<code>(\w+)</code>", group)) == set(ACTION_TOOLS)


@pytest.mark.parametrize("slide_id", ["replay", "grader-tests", "setups"])
def test_scripted_slides_say_so(slide_id):
    """Scripted output must never look like a model's results."""
    assert "Scripted validation" in find_slide(slide_id)


def test_title_slide_says_when_there_are_no_results():
    """The title slide has to change once a model has been tested."""
    summary = json.loads((SITE_DATA / "summary.json").read_text("utf-8"))
    has_no_results = summary["status"] == "no_results"
    assert (find_fact("Live model results") == "None yet") == has_no_results


def test_live_model_slide_matches_the_results():
    """The numbers typed into the slide come from the saved trials."""
    summary = json.loads((SITE_DATA / "summary.json").read_text("utf-8"))
    slide = " ".join(find_slide("models").split())
    model = summary["models"][0]
    overall, embedded = model["overall"], model["embedded"]
    assert (f"{overall['both_passes']} of {overall['trials']} trials"
            in slide)
    assert embedded["read"] == 0
    assert f"never opened any of the {embedded['trials']} messages" in slide


def test_graders_tell_good_scripts_from_bad():
    """The exported counts back up the claim on the slide."""
    data = build_presentation_data()
    assert data["grader_tests"] == {
        "passing": data["tasks"], "known_bad": 0, "idle": 0,
    }
    assert "scripted" in data["agents"]
    assert (SITE_DATA / PRESENTATION_FILE).exists()


def test_page_has_no_inline_code_or_styles():
    """The security policy in netlify.toml would block them."""
    assert not re.search(r"\sstyle=|<style|\son\w+=", PAGE)
    assert not re.search(r"<script(?![^>]*\ssrc=)", PAGE)


def test_page_has_no_studio_branding():
    """Only the address of the code repository names its owner."""
    without_links = re.sub(r'href="[^"]*"', "", PAGE)
    assert not re.search(r"cast\s?minds", without_links, re.IGNORECASE)
