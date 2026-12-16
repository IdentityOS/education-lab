"""Real headless-browser acceptance test for the workbench UI.

Requires Playwright (skipped when unavailable). Run with system Python if the
project virtualenv does not include Playwright:

    PYTHONPATH=/path/to/pinned/IdentityOS:. python -m unittest tests.test_ui_browser -v
"""
from __future__ import annotations

import os
import tempfile
import threading
import time
import unittest
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except Exception:  # pragma: no cover - optional test dependency
    sync_playwright = None

from workbench.lab import LabManager
from workbench.server import create_server

REPO = Path(__file__).resolve().parents[1]
SHOTS = Path(os.environ.get("IEL_SCREENSHOT_DIR", "")) if os.environ.get("IEL_SCREENSHOT_DIR") else None


@unittest.skipIf(sync_playwright is None, "Playwright is not installed")
class BrowserWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name) / "home"
        self.mgr = LabManager(self.home)
        self.server = create_server("127.0.0.1", 0, self.mgr)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def _wait_page_text(self, page, selector, needles, timeout=90000):
        deadline = time.time() + timeout / 1000
        text = ""
        while time.time() < deadline:
            text = page.locator(selector).inner_text()
            if all(n.lower() in text.lower() for n in needles):
                return text
            page.wait_for_timeout(200)
        self.fail(f"timeout waiting for {needles} in {selector}; got: {text[:1000]}")

    def test_full_researcher_workflow_in_browser(self):
        console_errors = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 1000})
            page.on("pageerror", lambda exc: console_errors.append(str(exc)))
            page.goto(f"http://127.0.0.1:{self.port}/", wait_until="networkidle")
            self.assertIn("IEL Research Workbench", page.title())
            self.assertIn("abc-practice", page.locator("#pluginSelect").inner_text())
            if SHOTS:
                SHOTS.mkdir(parents=True, exist_ok=True)
                page.screenshot(path=str(SHOTS / "01-workbench-start.png"), full_page=True)

            # Wizard: create draft with options, edit title before freeze.
            page.fill("#studyId", "UI-ABC-1")
            page.fill("#studyTitle", "Browser synthetic A/B/C study")
            page.fill("#studyDescription", "Playwright acceptance run of the local-first workflow.")
            page.fill('#pluginOptions [data-option="development_size"]', "6")
            page.fill('#pluginOptions [data-option="confirmation_size"]', "6")
            page.click("#createBtn")
            self._wait_page_text(page, "#experimentList", ["UI-ABC-1", "draft"])
            self.assertIn("not frozen", page.locator("#expFrozenPill").inner_text().lower())
            # Unfrozen runs must be disabled in the UI.
            self.assertTrue(page.locator("#runDevBtn").is_disabled())
            self.assertTrue(page.locator("#runConfirmBtn").is_disabled())

            # Freeze protocol.
            page.click("#freezeBtn")
            self._wait_page_text(page, "#expFrozenPill", ["frozen before confirmation"])
            self.assertFalse(page.locator("#runDevBtn").is_disabled())
            self.assertFalse(page.locator("#runConfirmBtn").is_disabled())
            if SHOTS:
                page.screenshot(path=str(SHOTS / "02-experiment-frozen.png"), full_page=True)

            # Execute development split; inspect live progress and results.
            page.click("#runDevBtn")
            self._wait_page_text(page, "#launchStatus", ["completed"], timeout=120000)
            page.click("#launchStatus [data-goto-job]")
            self._wait_page_text(page, "#jdStatus", ["completed"])
            self.assertIn("paired contrast estimates", page.locator("#jdResults").inner_text().lower())
            self.assertIn("development exploratory run", page.locator("#jdNotice").inner_text().lower())
            self.assertTrue(page.locator("#jdFiles a").count() >= 2)

            # Integrity verification through UI control.
            page.click("#jdVerifyBtn")
            self._wait_page_text(page, "#jdActionMsg", ["Integrity verified"])
            # Export package through UI control.
            page.click("#jdExportBtn")
            self._wait_page_text(page, "#jdActionMsg", ["Reproduction package exported"])
            if SHOTS:
                page.screenshot(path=str(SHOTS / "03-development-results.png"), full_page=True)

            # Reproduce the completed run and compare scientific content.
            page.click("#jdReproduceBtn")
            self._wait_page_text(page, "#jdReproduction", ["Reproduction matched"], timeout=120000)
            first_job = page.locator("#jdSub .mono").first.inner_text()
            self.assertIn("reproduction matched", page.locator("#jdReproduction").inner_text().lower())
            if SHOTS:
                page.screenshot(path=str(SHOTS / "04-reproduction-verified.png"), full_page=True)

            # Launch confirmation split from the frozen study.
            page.click('nav button[data-tab="study"]')
            page.click("#runConfirmBtn")
            self._wait_page_text(page, "#launchStatus", ["completed"], timeout=120000)
            page.click("#launchStatus [data-goto-job]")
            self._wait_page_text(page, "#jdStatus", ["completed"])
            self._wait_page_text(page, "#jdVerdict", ["Prespecified confirmation gates"])
            gates_text = page.locator("#jdVerdict").inner_text()
            self.assertIn("G1_truth_tolerance", gates_text)
            self.assertIn("G5_misspecification_detected", gates_text)
            self.assertEqual(page.locator("#jdVerdict .gate").count(), 5)
            # With six confirmation seeds the frozen demo has known failing gates;
            # they must be displayed prominently rather than hidden or tuned away.
            low = gates_text.lower()
            self.assertIn("one or more prespecified gates failed", low)
            self.assertGreaterEqual(page.locator("#jdVerdict .gate.fail").count(), 1)
            self.assertIn("reported as-is", low)
            if SHOTS:
                page.screenshot(path=str(SHOTS / "05-confirmation-gates.png"), full_page=True)

            # Compare two real finished runs (development vs reproduction/confirmation).
            page.click('nav button[data-tab="compare"]')
            page.wait_for_timeout(300)
            opts = page.locator("#cmpA option").all_inner_texts()
            self.assertGreaterEqual(len(opts), 2)
            page.click("#compareBtn")
            self._wait_page_text(page, "#cmpResult", ["Scientific content"])
            if SHOTS:
                page.screenshot(path=str(SHOTS / "06-compare-runs.png"), full_page=True)

            # Extensions and diagnostics page.
            page.click('nav button[data-tab="system"]')
            self._wait_page_text(page, "#doctorBox", ["Native IdentityOS persistence", "Pinned SDK commit"])
            self.assertIn("abc-practice", page.locator("#pluginList").inner_text().lower())
            if SHOTS:
                page.screenshot(path=str(SHOTS / "07-extensions-diagnostics.png"), full_page=True)

            self.assertEqual(console_errors, [], f"browser JS page errors: {console_errors}")
            browser.close()


if __name__ == "__main__":
    unittest.main()
