"""Run from project root. Temporary server, private browser profiles and synthetic records."""

from playwright.sync_api import sync_playwright
import tempfile, os, subprocess, sys, time, shutil, urllib.request
from pathlib import Path
from contextlib import contextmanager


@contextmanager
def serve():
    with tempfile.TemporaryDirectory() as tmp:
        url = "http://127.0.0.1:8343"
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "server:app",
                "--port",
                "8343",
                "--log-level",
                "warning",
            ],
            env={
                **os.environ,
                "DATABASE": tmp + "/test.db",
                "ORIGIN": url,
                "AI_KEY": "",
                "SMTP_HOST": "",
            },
        )
        try:
            for i in range(80):
                if proc.poll() != None:
                    raise RuntimeError("server stopped")
                try:
                    urllib.request.urlopen(url).close()
                    break
                except OSError:
                    time.sleep(0.1)
            yield url
        finally:
            proc.terminate()
            proc.wait()


def click(p, label):
    p.get_by_role("button", name=label, exact=True).first.click()


def fill(p, **kw):
    for k, v in kw.items():
        p.locator('[name="' + k + '"]').last.fill(v)


def shot(p, name):
    assert p.evaluate("document.body.scrollWidth<=innerWidth"), name
    p.screenshot(
        path="build/" + name + ".png", animations="disabled", full_page=name != "mobile"
    )


def register(p, name):
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.set_default_timeout(10000)
    p.goto(url)
    click(p, "Get started")
    fill(p, name=name, email=name.lower() + "@example.test", password="LongTest1234!")
    p.locator("#auth button").click()
    p.get_by_text("What would you like to work on?").wait_for()


Path("build").mkdir(exist_ok=True)
errors = []
with serve() as url, sync_playwright() as pw:
    browser = pw.chromium.launch(
        executable_path=os.getenv("CHROME") or shutil.which("chromium"),
        args=["--no-sandbox"],
    )
    seller = browser.new_page(viewport={"width": 1360, "height": 900})
    buyer = browser.new_page(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    try:
        register(seller, "Isha")
        click(seller, "Your profile")
        click(seller, "Edit profile")
        fill(
            seller,
            college="Sample College",
            skills="Design, Python",
            headline="Engineering student",
            department="Computer Science",
        )
        click(seller, "Save changes")
        seller.get_by_text("Sample College", exact=True).wait_for()
        seller.reload()
        seller.locator(".hero").wait_for()
        click(seller, "Your profile")
        seller.get_by_text("Sample College", exact=True).wait_for()
        click(seller, "Create")
        click(seller, "Sell an item")
        fill(
            seller,
            title="Engineering mathematics",
            description="Clean copy for the second semester",
            price="450",
            expires="2099-12-30",
            location="Library entrance",
        )
        click(seller, "Publish listing")
        seller.locator("#picture").wait_for()
        click(seller, "x")
        register(buyer, "Vihaan")
        click(buyer, "Marketplace")
        buyer.locator(".shop article").wait_for()
        shot(buyer, "shop")
        click(buyer, "Details")
        fill(buyer, note="Meet after lectures", price="400")
        click(buyer, "Make offer")
        buyer.locator("#talk").wait_for()
        click(seller, "Orders")
        seller.locator("main button.card").first.click()
        for p in (seller, buyer):
            p.on("dialog", lambda d: d.accept())
        click(seller, "Accept & reserve")
        seller.get_by_text("Reserved", exact=True).wait_for()
        fill(seller, body="Meet at three")
        click(seller, "Send message")
        buyer.locator("#dealMessages").get_by_text(
            "Meet at three", exact=False
        ).wait_for()
        click(seller, "Confirm handoff")
        seller.get_by_text("Waiting for the other person").wait_for()
        click(buyer, "Refresh order")
        buyer.get_by_text("Reserved", exact=True).wait_for()
        click(buyer, "Confirm handoff")
        buyer.locator("#rate").wait_for()
        buyer.locator("#rate [name=body]").fill("Received in good condition")
        click(buyer, "Post rating")
        buyer.locator("#rate").wait_for(state="hidden")
        click(seller, "Refresh order")
        seller.get_by_text("Completed", exact=True).wait_for()
        shot(seller, "handoff")
        assert not errors, errors
        print("Exchange browser flow passed")
    except Exception:
        print(errors)
        for p in (buyer, seller):
            print(p.locator("body").inner_text()[-390:])
        raise
    finally:
        browser.close()
