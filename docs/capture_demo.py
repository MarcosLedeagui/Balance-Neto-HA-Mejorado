"""Regenerate the README's screenshots using the actual card and demo data.

From the repo root: pip install playwright; playwright install chromium
Then: python docs/capture_demo.py
Optional: set CHROMIUM_PATH to an installed Chromium executable.
"""
import argparse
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


def check_editor(page):
    """Check the real custom editor and its configuration event in the browser."""
    page.evaluate("""() => {
      const editor = document.createElement("balance-neto-mejorado-editor");
      editor.setConfig({entity:"sensor.demo_quality", title:"Casa", max_kwh:4});
      const states = Object.fromEntries(["sensor.demo_quality","sensor.alt_quality"].map(entity_id =>
        [entity_id, {entity_id, attributes:{
          balance_neto_mejorado_key:"quality", balance_neto_mejorado_entry:entity_id
        }}]));
      editor.hass = {language:"es", states};
      editor.addEventListener("config-changed", event => { editor.lastConfig = event.detail.config; });
      document.body.append(editor);
    }""")
    editor = page.locator("balance-neto-mejorado-editor")
    editor.locator("#entity").select_option("sensor.alt_quality")
    assert editor.evaluate("(element) => element.lastConfig") == {
        "entity": "sensor.alt_quality", "title": "Casa", "max_kwh": 4,
    }
    editor.locator("#title").fill("Casa Antares")
    editor.locator("#title").press("Tab")
    assert editor.evaluate("(element) => element.lastConfig") == {
        "entity": "sensor.alt_quality", "title": "Casa Antares", "max_kwh": 4,
    }


def main(capture: bool = True):
    if capture:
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
                if capture:
                    card.screenshot(path=str(OUT / filename), animations="disabled")
            # Exercise the interactive demo at mobile width as well.
            page.set_viewport_size({"width": 320, "height": 900})
            page.select_option("#scenario", "solar")
            page.select_option("#theme", "dark")
            assert page.locator("#card #balance").inner_text() == "+3,20 kWh"
            assert page.locator("#card").bounding_box()["width"] <= 320
            check_editor(page)
            assert not errors, errors
            browser.close()
            print("Browser smoke: 4 scenarios, mobile layout and config editor passed.")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true", help="Run checks without rewriting screenshots.")
    main(capture=not parser.parse_args().verify_only)
