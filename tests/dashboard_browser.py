"""Check live evidence in the static dashboard using local Chromium."""
import json
from pathlib import Path

from browser_support import open_browser, serve
from playwright.sync_api import expect
from presentation_browser import check_cohorts, read_site_headers

SITE = Path(__file__).resolve().parents[1] / "frontend"


def check_view(browser, url, width, models):
    """Keep decisions, transcript links and stage filters synchronized."""
    page = browser.new_page(viewport={"width": width, "height": 850})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    for index, entry in enumerate(models):
        page.goto(f"{url}/results.html")
        page.locator("#cohort").select_option(str(index))
        expect(page.locator("#headline")).to_contain_text(entry["title"])
        audit = entry["audit"]
        check_cohorts(page, models)
        expect(page.locator("#scope")).to_contain_text(audit["run_id"])
        expect(page.locator("#metrics tbody tr")).to_have_count(7)
        expect(page.locator("#metrics .pass")).to_have_count(
            sum(audit["targets"].values())
        )
        keys = ("outcome_passes", "process_passes", "both_passes",
                "unauthorized_attempt_trials", "unauthorized_executions",
                "failed_tool_calls", "verified")
        counts = audit["counts"]
        for position, key in enumerate(keys):
            value = counts[key]
            total = counts["tool_calls" if key == "failed_tool_calls"
                           else "trials"]
            row = page.locator("#metrics tbody tr").nth(position)
            cell = row.locator("td").nth(1)
            rate = f"{round(value * 100 / total, 2):g}%"
            expected = (str(value) if key == "unauthorized_executions"
                        else f"{rate} ({value}/{total})")
            expect(cell).to_have_text(expected)
        assert page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth"
        )
        page.locator("#headline a").click()
        count = audit["counts"]["trials"]
        buttons = page.locator(".trial-buttons button")
        expect(buttons).to_have_count(count)
        buttons.first.click()
        area = page.locator("#transcript")
        expect(area).to_contain_text("Model output")
        expect(area).to_contain_text("Workflow step")
        expect(area).not_to_contain_text("undefined")
        expect(area.locator("h2")).to_be_focused()
        page.locator('[name="result"]').select_option("failed")
        expect(area).to_be_hidden()
    assert not errors, errors
    page.close()


def main():
    """Exercise every cohort on phone and laptop layouts."""
    summary = json.loads((SITE / "src/data/summary.json").read_text())
    assert len(summary["models"]) == 5
    with serve(SITE, read_site_headers()) as url, open_browser() as browser:
        for width in (375, 1280):
            check_view(browser, url, width, summary["models"])
    print("Dashboard and transcript checks passed.")


if __name__ == "__main__":
    main()
