"""Shared parts of the optional browser checks.

These need Playwright and Chromium, which the Python tests do not.
"""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright


class SiteHandler(SimpleHTTPRequestHandler):
    """Serve a folder with chosen headers and without a request log."""

    def __init__(self, *arguments, headers, **options):
        """Store the headers before the base class handles the request."""
        self.site_headers = headers
        super().__init__(*arguments, **options)

    def end_headers(self):
        """Add the site's headers to every response."""
        for name, value in self.site_headers.items():
            self.send_header(name, value)
        super().end_headers()

    def log_message(self, *_):
        """Suppress the routine request log."""


@contextmanager
def serve(folder, headers=None):
    """Serve a folder on this computer only, and yield its address."""
    handler = partial(
        SiteHandler, directory=str(folder), headers=headers or {}
    )
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()


@contextmanager
def open_browser():
    """Yield a Chromium browser with no window."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            yield browser
        finally:
            browser.close()
