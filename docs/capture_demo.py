"""Regenerate the README's screenshots using the actual card and demo data.

From the repo root: pip install playwright; playwright install chromium
Then: python docs/capture_demo.py
Optional: set CHROMIUM_PATH to an installed Chromium executable.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screenshots"
CASES = (
    ("solar", "dark", "solar-surplus.png", "+3,20 kWh", "Vertido"),
    ("night", "dark", "night-import.png", "-2,46 kWh", "Importación"),
    ("partial", "light", "partial-day.png", "+0,28 kWh", "Vertido"),
    ("missing", "light", "missing-data.png", "—", "Sin sensor"),
)


def main():
    OUT.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH"))
            page = browser.new_page(viewport={"width": 460, "height": 900}, device_scale_factor=2)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            for scenario, theme, filename, balance, direction in CASES:
                page.goto(f"http://127.0.0.1:{server.server_port}/docs/demo.html?scenario={scenario}&theme={theme}")
                page.wait_for_selector('html[data-card-ready="true"]')
                card = page.locator("#card")
                assert card.locator("#balance").inner_text() == balance
                assert direction in card.locator("#direction").inner_text()
                if scenario == "partial":
                    assert "Día parcial" in card.locator("#quality").inner_text()
                    assert card.locator("#last").inner_text() == "—"
                if scenario == "missing":
                    assert "Sin lecturas" in card.locator("#quality").inner_text()
                card.screenshot(path=str(OUT / filename), animations="disabled")
            # Exercise the interactive demo at mobile width as well.
            page.set_viewport_size({"width": 320, "height": 900})
            page.select_option("#scenario", "solar")
            page.select_option("#theme", "dark")
            assert page.locator("#card #balance").inner_text() == "+3,20 kWh"
            assert page.locator("#card").bounding_box()["width"] <= 320
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
