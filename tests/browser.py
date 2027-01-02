"""Run from project root. Temporary server, private browser profiles and synthetic records."""

from playwright.sync_api import sync_playwright
import tempfile, os, subprocess, sys, time, shutil, urllib.request
from pathlib import Path
from contextlib import contextmanager


@contextmanager
def serve():
    with tempfile.TemporaryDirectory() as tmp:
        url = "http://127.0.0.1:8342"
        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "server:app",
                "--port",
                "8342",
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
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROME") or shutil.which("chromium"),
        args=["--no-sandbox"],
    )
    a = b.new_page(viewport={"width": 1380, "height": 940})
    c = b.new_page(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    try:
        a.goto(url)
        a.locator(".intro").wait_for()
        shot(a,"landing")
        click(a,"Log in")
        a.locator("#auth").wait_for()
        shot(a, "signin")
        for width in (320, 390, 768, 1024):
            a.set_viewport_size({"width": width, "height": 844})
            assert a.evaluate("document.body.scrollWidth <= innerWidth")
        click(a, "Toggle dark mode")
        shot(a, "signin-dark")
        click(a, "Toggle dark mode")
        a.set_viewport_size({"width": 1380, "height": 940})
        register(a, "Aarav")
        click(a, "Post a project")
        fill(
            a,
            title="Campus wayfinding app",
            category="Design",
            description="Design an accessible walking map for students joining the campus.",
            scope="Navigation and search",
            deliverables="Interactive prototype",
            skills="Figma, UX, Maps",
            budget="5000",
            deadline="2099-04-08",
            milestones="Prototype and delivery",
            ip="Creator on delivery",
            cancellation="Mutual approval",
            revisions="2",
        )
        click(a, "Publish project")
        a.locator("dialog[open]").wait_for()
        register(c, "Mira")
        shot(c, "mobile")
        click(c, "menu")
        click(c, "Payments")
        c.get_by_text("Demo ledger").wait_for()
        click(c, "Explore")
        c.get_by_text("Explore projects", exact=True).wait_for()
        shot(c, "explore")
        click(c, "Home")
        c.locator(".hero").wait_for()
        click(c, "View")
        click(c, "Negotiate")
        c.locator("dialog [name=budget]").fill("7500")
        click(c, "Send proposal")
        c.get_by_text("Version #1", exact=True).wait_for()
        click(a, "Close dialog")
        click(a, "Messages")
        click(a, "Hide online status")
        a.get_by_text("Show online status",exact=True).wait_for()
        a.locator("main [data-act='inboxView:Requests']").click()
        a.locator("main button.card").first.click()
        click(a,"Accept conversation")
        a.get_by_text("Message request",exact=True).wait_for(state="hidden")
        fill(c, body="Can we include the library entrance?")
        click(c, "Send")
        a.locator(".bubble").first.wait_for()
        click(a,"Star")
        a.get_by_text("Unstar", exact=True).wait_for()
        assert not c.get_by_text("Unstar", exact=True).count()
        def drop_ack(route):
            assert route.fetch().status == 200
            route.abort()
        c.route("**/do/message",drop_ack,times=1)
        c.locator("#message input").fill("No duplicates")
        click(c,"Send")
        click(c,"Retry send")
        c.get_by_text("No duplicates",exact=True).wait_for()
        assert c.get_by_text("No duplicates",exact=True).count()==1
        a.get_by_text("Proposal expires", exact=False).wait_for()
        click(a, "Private notes")
        a.locator("#privateNote textarea").fill("Ceiling 7000")
        click(a, "Save private notes")
        a.locator("#sheet").wait_for(state="hidden")
        click(c, "Private notes")
        assert c.locator("#privateNote textarea").input_value() == ""
        click(c, "Close dialog")
        # Drop the real socket, send during the gap and check catch-up without a reload.
        a.locator("#message input").fill("Unsaved reply")
        a.evaluate("() => new Promise(resolve => { socket.addEventListener('close', () => resolve(true), {once:true}); socket.close(); })")
        c.locator("#message input").fill("Updated route during reconnect")
        click(c, "Send")
        c.get_by_text("Updated route during reconnect", exact=True).wait_for()
        assert a.evaluate("socket.readyState") == 3
        a.get_by_text("Updated route during reconnect", exact=True).wait_for()
        assert a.evaluate("socket.readyState") == 1
        assert a.locator("#message input").input_value() == "Unsaved reply"
        a.locator("#message input").fill("")
        shot(a, "negotiation")
        click(a, "Counteroffer")
        a.locator("dialog [name=budget]").fill("6800")
        click(a, "Send proposal")
        c.get_by_text("Version #2", exact=True).wait_for()
        click(c, "Compare #2")
        assert "7500" in " ".join(c.locator(".term-diff.revised").all_inner_texts())
        assert "6800" in c.locator("#sheet").inner_text()
        c.locator("#baseline").select_option("0")
        assert c.evaluate("document.querySelector('#sheet').scrollWidth <= innerWidth")
        click(c, "Close dialog")
        click(a, "Preview agreement")
        a.get_by_text("Agreement preview · #2", exact=True).wait_for()
        click(a, "Close dialog")
        for width in (320, 768, 1024, 1280, 1440):
            a.set_viewport_size({"width":width,"height":900})
            assert a.evaluate("document.body.scrollWidth<=innerWidth"), width
        a.evaluate("window.scrollTo({top:0, behavior:'instant'})")
        a.screenshot(path="build/deal-room.png", animations="disabled")
        for p in [a, c]:
            p.on("dialog", lambda d: d.accept())
            click(p, "Approve #2")
            p.get_by_role("button", name="Approve #2").wait_for(state="hidden")
        a.get_by_text("Workspace · In progress").wait_for()
        a.locator("#task [name=body]").fill("Map the entrance")
        a.locator("#task [name=due]").fill("2099-02-05")
        click(a, "Add task")
        c.locator(".studio strong").filter(has_text="Map the entrance").wait_for()
        a.locator(".studio article").drag_to(a.locator('[data-lane="Doing"]'))
        c.locator('[data-lane="Doing"] article').wait_for()
        click(c, "Done")
        a.locator('[data-lane="Done"] article').wait_for()
        a.get_by_text("Tasks complete",exact=True).wait_for()
        click(c, "Studio calendar")
        click(c, "2099-02-05 · 1 events")
        c.locator("#sheet").get_by_text("Map the entrance", exact=False).wait_for()
        assert c.evaluate("document.querySelector('#sheet').scrollWidth <= innerWidth")
        click(c, "Close dialog")
        for revision in (b"first", b"second"):
            a.locator("summary").filter(has_text="Files & voice").click()
            a.locator("#upload input").set_input_files(dict(name="plan.txt",mimeType="text/plain",buffer=revision))
            click(a, "Upload")
            a.get_by_text("File history · " + ("1" if revision == b"first" else "2")).wait_for()
        c.get_by_text("File history · 2").click()
        for n in (1,2):
            c.get_by_text(f"Download v{n}",exact=True).wait_for()
        c.locator("summary").filter(has_text="Files & voice").click()
        c.get_by_role("button",name="Read plan.txt").last.click()
        c.locator("#sheet").get_by_text("second",exact=True).wait_for()
        click(c,"Close dialog")
        for name in ("map.png","route.png"):
            a.locator("summary").filter(has_text="Files & voice").click()
            a.locator("#upload input").set_input_files(dict(name=name,mimeType="image/png",
                buffer=Path("docs/v2/create.png").read_bytes()))
            click(a,"Upload")
            a.get_by_text("File history · " + ("3" if name == "map.png" else "4")).wait_for()
        a.locator("summary").filter(has_text="Files & voice").click()
        a.get_by_alt_text("Preview map.png").click()
        a.locator(".room-preview").evaluate("image=>image.decode()")
        click(a,"Next photo")
        assert a.locator("#sheet-title").inner_text()=="route.png"
        click(a,"Close dialog")
        shot(a, "workspace")
        click(a, "Team chat & members")
        click(c, "Team chat & members")
        click(a,"Open a role")
        fill(a,title="Map designer",skills="Figma, Design",hours="Weekends")
        click(a,"Publish role")
        a.get_by_text("Map designer",exact=True).wait_for()
        newcomer = b.new_page(viewport={"width":1280,"height":800})
        register(newcomer,"Kavi")
        click(newcomer,"Your profile")
        click(newcomer,"Edit profile")
        fill(newcomer,skills="Figma",preferences="Weekends")
        click(newcomer,"Save changes")
        newcomer.locator("#sheet").wait_for(state="hidden")
        click(newcomer,"Workspace")
        newcomer.get_by_text("Matches Figma",exact=False).wait_for()
        assert "availability overlap" in newcomer.locator("main").inner_text()
        click(newcomer,"Apply for role")
        newcomer.locator("#rolePitch textarea").fill("I can design maps")
        click(newcomer,"Send application")
        click(a,"Accept application")
        click(a,"Accept role")
        click(newcomer,"Open team workspace")
        newcomer.get_by_text("Team member",exact=True).wait_for()
        assert newcomer.locator("#task").count()==0
        click(a, "Edit team notes")
        a.locator("#teamNote textarea").fill("Bring campus map")
        click(a, "Save shared notes")
        c.get_by_text("Bring campus map", exact=True).wait_for()
        click(c, "Schedule meeting")
        c.locator("#meeting [name=subject]").fill("Library walkthrough")
        c.locator("#meeting [name=starts]").fill("2099-02-03T10:00")
        click(c, "Schedule")
        a.get_by_text("Library walkthrough", exact=True).wait_for()
        click(a, "Team calendar")
        a.locator("#sheet").get_by_text("Library walkthrough", exact=False).wait_for()
        assert "Map the entrance" not in a.locator("#sheet").inner_text()
        click(a, "Close dialog")
        click(a, "Home")
        a.locator(".hero").wait_for()
        a.locator("[data-section=deadlines]").wait_for()
        assert a.locator("[data-section=ledger]").count() == 0
        shot(a, "dashboard")
        click(a, "Customize")
        click(a, "Pin Project deadlines")
        click(a, "Hide Project metrics")
        a.locator("[data-block=resume]").drag_to(a.locator("[data-block=pending]"))
        assert a.locator(".arrange").nth(1).get_attribute("data-block") == "pending"
        a.get_by_role("button", name="Move up Continue where you left off").press("Enter")
        assert a.locator(".arrange").nth(1).get_attribute("data-block") == "resume"
        click(a, "Save preferences")
        a.locator(".home-block > .tag").wait_for()
        a.reload()
        a.locator(".home-block").first.wait_for()
        assert a.locator(".home-block").first.get_attribute("data-section") == "deadlines"
        assert not a.locator("[data-section=stats]").count()
        click(a, "Customize")
        click(a, "Restore defaults")
        click(a, "Save preferences")
        a.locator("[data-section=stats]").wait_for()
        a.locator(".rail").get_by_role("button", name="Saved").click()
        a.get_by_role("heading", name="Saved", exact=True).wait_for()
        a.locator(".rail").get_by_role("button", name="Home").click()
        a.locator(".hero").wait_for()
        click(a, "menu")
        a.get_by_role("heading", name="Recent pages").wait_for()
        a.keyboard.press("Escape")
        a.keyboard.press("Control+k")
        a.locator("#jump").fill("saved")
        a.keyboard.press("ArrowDown")
        a.keyboard.press("Enter")
        a.get_by_role("heading", name="Saved", exact=True).wait_for()
        assert a.url.endswith("#/Saved")
        a.reload()
        a.get_by_role("heading", name="Saved", exact=True).wait_for()
        a.go_back()
        a.locator(".hero").wait_for()
        a.go_forward()
        a.get_by_role("heading", name="Saved", exact=True).wait_for()
        a.locator(".crumbs button").click()
        a.locator(".hero").wait_for()
        for width in (320, 390, 768, 1024, 1051, 1280):
            a.set_viewport_size({"width": width, "height": 844})
            assert a.evaluate("document.body.scrollWidth<=innerWidth"), width
            assert a.locator("button[data-act='go:Create']:visible").count()
        click(a, "Toggle dark mode")
        shot(a, "dashboard-dark")
        assert not errors, errors
        print("Browser flow passed")
    except Exception:
        c.screenshot(path="build/failure.png")
        for p in (a, c):
            print(p.locator("body").inner_text()[-450:])
        print(errors)
        raise
    finally:
        b.close()
