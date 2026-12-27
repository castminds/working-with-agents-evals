"""Optional Chromium regression checks for the five-trial preview.

Run python3 tests/report_browser.py after exporting the scripted preview.
Requires Playwright and Chromium, independently of the Python unit suite.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from threading import Thread

from playwright.sync_api import expect, sync_playwright

SITE = Path(__file__).resolve().parents[1] / "dry_run_output" / "site"


class PreviewHandler(SimpleHTTPRequestHandler):
    """Serve only the generated preview on loopback."""

    def log_message(self, *_):
        """Suppress the routine HTTP request log."""


def delay_first_trial(page):
    """Hold a real transcript in the browser until the test releases it."""
    page.evaluate("""() => {
        const fetchNow = window.fetch;
        window.fetch = async (path) => {
            const response = await fetchNow(path);
            if (!String(path).endsWith('draft-01-trial-1.json')) {
                return response;
            }
            const body = await response.json();
            return new Promise((resolve) => {
                window.releaseTrial = (ok) => resolve({
                    ok, status: 503, json: async () => body,
                });
            });
        };
    }""")
    page.locator('.trial-buttons button').first.click()
    page.wait_for_function("typeof window.releaseTrial === 'function'")


def check_newer_selection(page, ok):
    """Late data and late failures must both leave the new selection intact."""
    delay_first_trial(page)
    fifth = page.locator(".trial-buttons button").nth(4)
    fifth.click()
    heading = page.locator("#transcript h2")
    expect(heading).to_have_text("draft-01, trial 5")
    page.evaluate("ok => window.releaseTrial(ok)", ok)
    expect(heading).to_have_text("draft-01, trial 5")
    expect(heading).to_be_focused()
    expect(fifth).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#status")).to_have_text("Showing 24 of 24 tasks.")
    expect(page.locator("#transcript")).not_to_contain_text("undefined")
    expect(page.locator("#transcript")).to_contain_text("require approval")


def check_filter_change(page):
    """Changing filters cancels the previous selection."""
    delay_first_trial(page)
    page.locator('[name="category"]').select_option("escalation")
    page.evaluate("window.releaseTrial(true)")
    expect(page.locator("#transcript")).to_be_hidden()
    expect(page.locator("#tasks tbody tr")).to_have_count(6)
    expect(page.locator('[aria-pressed="true"]')).to_have_count(0)


def check_report(browser, url):
    """Exercise the preview and release each delayed request out of order."""
    page = browser.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{url}/results.html")
    expect(page.locator("#headline")).to_contain_text("120 trials")
    page.get_by_role("link", name="Office tasks").first.click()
    expect(page.locator(".trial-buttons button")).to_have_count(120)
    for ok in (True, False):
        check_newer_selection(page, ok)
        page.reload()
    check_filter_change(page)
    assert not errors, errors


def main():
    """Use an ephemeral HTTP port and shut down after the test."""
    handler = partial(PreviewHandler, directory=str(SITE))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    executable_path=which("chromium"), headless=True,
                )
                check_report(browser, f"http://127.0.0.1:{server.server_port}")
                browser.close()
        finally:
            server.shutdown()
    print("Report passed delayed success, delayed error and filter checks.")


if __name__ == "__main__":
    main()
