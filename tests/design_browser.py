"""Run from repository root. Exercise the public UI against a fresh server."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8344"
WIDTHS = (320, 360, 390, 430, 768, 1024, 1440, 1920)


def check(page):
    page.goto(URL)
    page.locator(".intro").wait_for()
    assert page.locator(".study").evaluate("el => el.complete && el.naturalWidth > 0")
    assert page.locator("h1").inner_text() == "Everything your campus needs."
    page.locator(".scene").hover()
    assert page.locator(".scene").evaluate("el => !el.style.transform")
    page.keyboard.press("Tab")
    assert page.evaluate("document.activeElement.matches('.skip')")
    page.keyboard.press("Enter")
    assert page.evaluate("document.activeElement.matches('main')")
    for dark, color in [(False, "rgb(246, 248, 252)"), (True, "rgb(8, 13, 23)")]:
        if dark:
            page.get_by_role("button", name="Toggle dark mode").click()
        assert page.evaluate("getComputedStyle(document.body).backgroundColor") == color
        for width in WIDTHS:
            page.set_viewport_size(dict(width=width, height=850))
            assert page.evaluate("document.body.scrollWidth <= innerWidth"), width


    page.set_viewport_size(dict(width=320, height=640))
    for button in page.locator(".public button:visible").all():
        box = button.bounding_box()
        assert box["width"] >= 44 and box["height"] >= 44, box
    page.get_by_role("button", name="Open menu").click()
    page.get_by_role("dialog", name="Explore Campusly").wait_for()
    page.locator("#sheet .theme").wait_for()
    page.keyboard.press("Escape")
    page.locator("#sheet").wait_for(state="hidden")
    for name in ["Marketplace", "Projects", "Services", "Opportunities", "Community", "People"]:
        page.locator(".launch").get_by_role("button", name=name, exact=True).click()
        dialog = page.get_by_role("dialog", name=name, exact=True)
        dialog.get_by_role("button", name=f"Browse {name}").wait_for()
        assert page.evaluate("document.querySelector('#sheet').scrollWidth <= innerWidth")
        page.keyboard.press("Escape")
    other = page.context.new_page()
    other.goto(URL)
    other.locator(".intro").wait_for()
    page.get_by_role("button", name="Compact spacing").click()
    other.wait_for_selector("html.dark.compact", state="attached", timeout=5000)
    page.reload()
    page.locator(".intro").wait_for()
    assert page.locator(".density").get_attribute("aria-pressed") == "true"
    assert page.locator(".theme").get_attribute("aria-pressed") == "true"
    for width in WIDTHS:
        page.set_viewport_size(dict(width=width, height=850))
        assert page.evaluate("document.body.scrollWidth <= innerWidth"), width
    page.get_by_role("button", name="Toggle dark mode").click()
    other.wait_for_selector("html.compact:not(.dark)", state="attached", timeout=5000)
    other.close()
    page.get_by_role("button", name="Search", exact=True).wait_for()
    for key, accepted in [("Escape", False), ("Enter", True), ("Escape", False)]:
        page.evaluate("void (window.choice = ask('Confirm change?', 'Confirm'))")
        page.get_by_role("dialog", name="Confirm change?").wait_for()
        assert page.evaluate("document.activeElement.textContent") == "Go back"
        if accepted:
            page.keyboard.press("Tab")
        page.keyboard.press(key)
        assert page.evaluate("window.choice") is accepted


def landing_actions(browser):
    for index, (label, selector) in enumerate([
        ("Explore Campusly", ".member .universal"),
        ("Start Selling", '#publishItem[data-kind="Sale"]'),
        ("Post a Project", "#listing"),
        ("Calculator under ₹700", ".member .universal"),
    ]):
        tab = browser.new_page(viewport={"width": 390 if index == 1 else 1440, "height": 900})
        tab.set_default_timeout(10000)
        tab.goto(URL)
        tab.locator(".intro").wait_for()
        if index == 1:
            assert tab.locator(".study").evaluate("el => el.currentSrc.endsWith('/study-small.webp')")
        if index == 0:
            tab.locator(".scene").hover()
            tab.wait_for_function("!!document.querySelector('.scene').style.transform", timeout=3000)
            tab.mouse.move(0, 0)
            tab.wait_for_function("!document.querySelector('.scene').style.transform", timeout=3000)
        if index < 2:
            tab.screenshot(path=f"build/hero-{index}.png", animations="disabled")
        if index == 3:
            tab.locator(".launch").get_by_role("button", name="Marketplace").click()
        tab.get_by_role("button", name=label, exact=True).click()
        tab.locator("#auth [name=name]").fill("Test")
        tab.locator("#auth [name=email]").fill(f"visitor{index}@example.test")
        tab.locator("#auth [name=password]").fill("Test-only-passphrase")
        tab.locator("#auth button").click()
        tab.locator(selector).wait_for()
        if index == 0:
            assert tab.evaluate("page") == "Market"
        if index == 3:
            assert tab.evaluate("page") == "Search"
            assert tab.locator("#universal input").input_value() == label
        tab.close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "server:app", "--port", "8344",
             "--log-level", "warning"],
            env={**os.environ, "DATABASE": temp + "/test.db", "ORIGIN": URL,
                 "AI_KEY": "", "SMTP_HOST": ""},
        )
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Test server stopped")
                try:
                    urllib.request.urlopen(URL).close()
                    break
                except OSError:
                    time.sleep(0.1)
            else:
                raise TimeoutError("Test server unavailable")
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROME") or shutil.which("chromium")
            )
            errors = []
            context = browser.new_context(reduced_motion="reduce", color_scheme="light")
            page = context.new_page()
            page.set_default_timeout(6000)
            page.on("pageerror", lambda error: errors.append(str(error)))
            check(page)
            landing_actions(browser)
            assert not errors, errors
            browser.close()
            print("Design checks passed")
        finally:
            server.terminate()
            server.wait()
