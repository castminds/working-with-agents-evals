"""Optional Chromium checks for the presentation.

Run python3 tests/presentation_browser.py. To also save a picture of every
slide, add a folder name. The page is served with Netlify's own headers, so a
rule that would block a script or style there also blocks it here.
"""
import json
import re
import sys
import tomllib
from pathlib import Path

from browser_support import open_browser, serve
from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parents[1]
LAPTOP = {"width": 1280, "height": 720}
# Every slide has to fit at these sizes. Smaller windows may scroll.
PRESENTING_SIZES = (LAPTOP, {"width": 1920, "height": 1080})
SIZES = (*PRESENTING_SIZES, {"width": 900, "height": 560})
PHONE = {"width": 360, "height": 740}


def read_site_headers():
    """Return the headers that Netlify sends with every page."""
    config = tomllib.loads((ROOT / "netlify.toml").read_text("utf-8"))
    return config["headers"][0]["values"]


def open_page(browser, url, size, problems):
    """Open the presentation and collect anything that goes wrong."""
    page = browser.new_page(viewport=size)
    page.on("pageerror", lambda error: problems.append(str(error)))
    page.on("console", lambda message: problems.append(message.text)
            if message.type in {"error", "warning"} else None)
    page.on("requestfailed", lambda request: problems.append(request.url))
    page.goto(f"{url}/presentation.html")
    expect(page.locator("#chart-rows tr")).to_have_count(4)
    return page


def expect_slide(page, slide_id):
    """Check that only one slide shows, and that the address names it."""
    expect(page.locator(".slide:visible")).to_have_count(1)
    expect(page.locator(f"#{slide_id}")).to_be_visible()
    expect(page).to_have_url(re.compile(f"#{slide_id}$"))


def check_navigation(page):
    """Keys, buttons, the list, and links all reach the right slide."""
    keyboard = page.keyboard
    for key, slide_id in (
            ("ArrowRight", "problem"), (" ", "habits"),
            ("ArrowLeft", "problem"), ("Shift+Space", "title"),
            ("ArrowLeft", "title"), ("End", "reproduce"),
            ("ArrowRight", "reproduce"), ("Home", "title")):
        keyboard.press(key)
        expect_slide(page, slide_id)
    page.locator("#next-slide").click()
    expect_slide(page, "problem")
    expect(page.locator("#slide-number")).to_have_text("2 of 14")
    page.locator("#slide-list").select_option("7")
    expect_slide(page, "replay")
    page.evaluate("location.hash = 'limits'")
    expect_slide(page, "limits")


def check_fullscreen(page):
    """The F key and the button turn full screen on and off."""
    button = page.locator("#fullscreen")
    page.locator("#next-slide").focus()
    page.keyboard.press("f")
    expect(button).to_have_text("Exit full screen")
    button.click()
    expect(button).to_have_text("Full screen")


def check_replay(page):
    """Each example ends with its grades, and choosing one starts again."""
    page.locator("#slide-list").select_option("7")
    grades = page.locator("#replay-grades")
    for name, word in (("passing", "pass"), ("known_bad", "fail")):
        page.locator(f'[data-replay="{name}"]').click()
        expect(grades).to_contain_text("after the last step")
        for _ in range(4):
            page.locator("#next-step").click()
        expect(grades).to_contain_text(f"Outcome: {word}")
        expect(grades).to_contain_text(f"Process: {word}")
    current = page.locator('#replay-steps [aria-current="step"]')
    expect(current).to_have_count(1)


def check_chart(page):
    """Each scripted agent shows its own counts."""
    page.locator("#slide-list").select_option("10")
    for agent, counts in (("careless", (24, 24, 0, 0)),
                          ("mistaken", (8, 8, 0, 0)),
                          ("good", (24, 24, 24, 23))):
        page.locator(f'[data-agent="{agent}"]').click()
        expect(page.locator("#chart-rows .count")).to_have_text(
            [f"{count} of 24" for count in counts]
        )
        assert "setups" not in find_overflow(page), agent


def check_cohorts(page, models):
    """Check text and both SVG widths against the exported counts."""
    rows = page.locator("#cohort-chart .cohort-row")
    expect(rows).to_have_count(len(models))
    for index, model in enumerate(models):
        row = rows.nth(index)
        counts = model["audit"]["counts"]
        passed, total = counts["verified"], counts["trials"]
        rate = round(100 * passed / total, 2)
        expect(row.locator("span")).to_have_text(model["title"])
        expect(row.locator("strong")).to_have_text(
            f"{passed}/{total} ({rate:g}%)"
        )
        expect(row.locator(".bar-value")).to_have_attribute(
            "width", str(passed)
        )
        expect(row.locator(".bar-track")).to_have_attribute(
            "width", str(total)
        )


def find_overflow(page):
    """Return the slides that are too tall or too wide for the screen."""
    return page.evaluate("""() => [...document.querySelectorAll('.slide')]
        .filter((slide) => {
            const wasCurrent = slide.classList.contains('is-current');
            slide.classList.add('is-current');
            const areas = [slide, ...slide.querySelectorAll('.table-frame')];
            const isTooBig = areas.some((area) =>
                area.scrollHeight > area.clientHeight + 1
                || area.scrollWidth > area.clientWidth + 1);
            slide.classList.toggle('is-current', wasCurrent);
            return isTooBig;
        }).map((slide) => slide.id)""")


def check_phone(page):
    """A phone shows every slide on one page that never scrolls sideways."""
    expect(page.locator(".slide:visible")).to_have_count(14)
    expect(page.locator("#deck-controls")).to_be_hidden()
    assert page.evaluate(
        "document.documentElement.scrollWidth <= innerWidth"
    ), "The page scrolls sideways on a phone"


def save_pictures(page, folder):
    """Save a picture of every slide, for a person to look at."""
    folder.mkdir(parents=True, exist_ok=True)
    for index in range(page.locator(".slide").count()):
        page.locator("#slide-list").select_option(str(index))
        page.screenshot(path=folder / f"slide-{index + 1:02}.png")


def main():
    """Check the presentation at several sizes."""
    problems = []
    headers = read_site_headers()
    with serve(ROOT / "frontend", headers) as url, open_browser() as browser:
        page = open_page(browser, url, LAPTOP, problems)
        for check in (check_navigation, check_fullscreen, check_replay,
                      check_chart):
            check(page)
        data = ROOT / "frontend/src/data/summary.json"
        models = json.loads(data.read_text())["models"]
        page.locator("#slide-list").select_option("11")
        expect_slide(page, "models")
        check_cohorts(page, models)
        if len(sys.argv) > 1:
            save_pictures(page, Path(sys.argv[1]))
        for size in SIZES:
            page.set_viewport_size(size)
            overflow = find_overflow(page)
            print(f"{size['width']} by {size['height']}, slides that need to "
                  f"scroll: {overflow or 'none'}")
            assert size not in PRESENTING_SIZES or not overflow
        phone = open_page(browser, url, PHONE, problems)
        check_phone(phone)
        check_cohorts(phone, models)
        if len(sys.argv) > 1:
            phone.screenshot(path=Path(sys.argv[1]) / "phone.png",
                             full_page=True)
    assert not problems, problems
    print("The presentation passed every browser check.")


if __name__ == "__main__":
    main()
