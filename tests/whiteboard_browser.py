"""Two isolated clients, real WebSockets, synthetic team and temporary database."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright
from meeting_polls import seed


def exercise(pw, url):
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME") or shutil.which("chromium"))
    errors = []
    def member(uid, width):
        p = browser.new_page(viewport=dict(width=width,height=1020))
        p.context.add_cookies([dict(name="pact",value=str(uid),url=url)])
        p.on("pageerror",lambda e:errors.append(str(e)))
        p.set_default_timeout(8000)
        p.goto(url)
        p.locator(".home-block").first.wait_for()
        p.evaluate("go('Team',1)")
        p.get_by_role("button",name="Open whiteboard").click()
        p.locator("#boardNote").wait_for()
        return p

    a, b = member(1,1280), member(2,360)
    def note(page, text, color):
        page.locator("#wb-color").select_option(color)
        page.get_by_label("Note text").fill(text)
        page.get_by_role("button",name="Add note").click()

    note(a,"Collect sizes by Friday","blue")
    b.get_by_text("Collect sizes by Friday").wait_for()
    note(b,"Confirm the print proof","mint")
    a.get_by_text("Confirm the print proof").wait_for()
    note(a,"Book the pickup desk","gold")
    b.get_by_text("Book the pickup desk").wait_for()
    handle = a.locator(".wb-handle").nth(1)
    handle.focus()
    handle.press("Shift+ArrowDown")
    b.get_by_text("Saved · revision 4").wait_for()
    assert a.locator(".wb-note").nth(1).get_attribute("style")==b.locator(".wb-note").nth(1).get_attribute("style")
    assert b.locator("#sheet").evaluate("s=>s.scrollWidth<=s.clientWidth")
    a.locator("#wb-pen").click()
    box = a.locator("#wb-stage").bounding_box()
    def stroke():
        def point(x,y):
            a.mouse.move(box["x"]+box["width"]*x,box["y"]+box["height"]*y,steps=8)
        point(.135,.265)
        a.mouse.down()
        point(.135,.39)
        point(.25,.39)
        point(.235,.365)
        point(.25,.39)
        point(.235,.415)
        a.mouse.up()
    a.locator("#wb-color").select_option("blue")
    stroke()
    b.get_by_text("Saved · revision 5").wait_for()
    assert b.locator("#wb-stage polyline").count()==2
    a.locator("#wb-pen").click()
    Path("build").mkdir(exist_ok=True)
    a.locator("#wb").screenshot(path="build/whiteboard.png",animations="disabled")
    a.locator("#wb-undo").click()
    b.get_by_text("Saved · revision 6").wait_for()
    assert b.locator("#wb-stage polyline").count()==1
    b.get_by_role("button",name="Remove note").click()
    a.get_by_text("Saved · revision 7").wait_for()
    assert a.locator(".wb-note").count()==2
    first = a.locator(".wb-handle").first.bounding_box()
    x, y = first["x"]+12, first["y"]+8
    a.mouse.move(x,y)
    a.mouse.down()
    a.mouse.move(x+60,y+145,steps=12)
    a.mouse.up()
    b.get_by_text("Saved · revision 8").wait_for()
    assert a.locator(".wb-handle").first.bounding_box()["y"] > y+100
    assert not errors, errors
    browser.close()
    print("Two-client board updates, movement, drawing, undo and deletion passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        url = "http://127.0.0.1:8356"
        os.environ.update(DATABASE=tmp+"/board.db",ORIGIN=url,SMTP_HOST="",AI_KEY="")
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
        import server
        seed(server)
        proc = subprocess.Popen([sys.executable,"-m","uvicorn","server:app","--port","8356","--log-level","warning"])
        try:
            for _ in range(100):
                try:
                    urllib.request.urlopen(url).close()
                    break
                except OSError:
                    time.sleep(.1)
            exercise(pw,url)
        finally:
            proc.terminate()
            proc.wait()
