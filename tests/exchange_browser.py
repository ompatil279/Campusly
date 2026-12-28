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
        path="build/" + name + ".png", animations="disabled", full_page=name not in ("mobile", "create", "store")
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
        seller.route(
            "https://example.test/photo.svg",
            lambda r: r.fulfill(
                content_type="image/svg+xml", body=Path("web/campus.svg").read_text()
            ),
        )
        register(seller, "Isha")
        click(seller, "Your profile")
        click(seller, "Edit profile")
        fill(
            seller,
            college="Sample College",
            skills="Design, Python",
            headline="Engineering student",
            department="Computer Science",
            graduation="2029",
            year="Second year",
            bio="I design posters",
            interests="Robotics",
            education="BTech",
            experience="Design club",
            portfolio="Poster series",
            github="Example",
            linkedin="Example",
            certifications="Design",
            achievements="Club showcase",
            preferences="Weekends",
            photo="https://example.test/photo.svg",
        )
        click(seller, "Save changes")
        seller.get_by_text("Sample College", exact=True).wait_for()
        seller.reload()
        assert seller.url.endswith("#/Profile")
        seller.get_by_text("Sample College", exact=True).wait_for()
        assert seller.evaluate(
            "profileFields.every(k => !!JSON.parse(S.me.profile)[k])"
        )
        click(seller,"View Passport")
        click(seller,"Passport privacy")
        seller.locator("#visibility [name=Records]").select_option("Members")
        seller.locator("#visibility [name=layout]").select_option("Skills")
        click(seller,"Save visibility")
        seller.get_by_text("0 completed deals",exact=True).wait_for()
        click(seller,"Close dialog")
        click(seller, "Create store")
        fill(seller, name="Isha Books", availability="Weekdays after 3 pm",
             description="Used books for the next semester", policies="Inspect at pickup")
        seller.locator("[name=cover]").set_input_files("web/study.webp")
        seller.locator("[name=logo]").set_input_files("web/study-small.webp")
        click(seller, "Publish store")
        seller.locator(".store-logo").wait_for()
        click(seller, "Close dialog")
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
        seller.get_by_text("Listing assistant",exact=True).click()
        click(seller,"Check listing and prices")
        seller.get_by_text("Suggested category",exact=False).wait_for()
        assert seller.locator("#publishItem [name=price]").input_value()=="450"
        seller.get_by_text("Sell a bundle", exact=True).click()
        fill(seller, bundle="Textbook | 400\nWorkbook | 150")
        seller.locator("[name=images]").set_input_files(["web/study.webp", "web/study-small.webp"])
        click(seller, "Publish listing")
        seller.locator("#picture").wait_for()
        click(seller, "Timed discount")
        fill(seller, price="440", minutes="30")
        click(seller, "Start discount")
        seller.get_by_text("Regular price ₹450", exact=False).wait_for()
        seller.locator("details polyline").wait_for(state="attached")
        click(seller, "Show title on homepage")
        click(seller, "Share title")
        seller.get_by_text("Remove public title", exact=True).wait_for()
        buyer.goto(url)
        buyer.locator(".showcase").get_by_text("Engineering mathematics").wait_for()
        assert "Sample College" not in buyer.locator("body").inner_text()
        click(seller, "Remove public title")
        seller.get_by_text("Show title on homepage", exact=True).wait_for()
        buyer.reload()
        buyer.locator(".intro").wait_for()
        assert buyer.locator(".showcase").count() == 0
        click(seller, "Close dialog")
        register(buyer, "Vihaan")
        buyer.locator("[data-section=suggest]").get_by_text("Engineering mathematics", exact=True).wait_for()
        click(buyer, "Your profile")
        click(buyer, "Edit profile")
        fill(buyer, skills="Python", interests="Mathematics")
        click(buyer, "Save changes")
        buyer.get_by_text("Mathematics", exact=True).wait_for()
        click(buyer, "Home")
        buyer.get_by_text("In common · python").wait_for()
        buyer.get_by_text("Matches your profile · mathematics").wait_for()
        buyer.locator(".dock [data-act=compose]").click()
        buyer.locator(".creation").wait_for()
        assert buyer.locator(".creation button").count() == 13
        assert buyer.evaluate("document.querySelector('#sheet').scrollWidth <= innerWidth")
        shot(buyer, "create")
        buyer.locator("#sheet-title").evaluate("""el => {
          const fire = (name, y) => {
            const touch = new Touch({identifier: 1, target: el, clientX: 50, clientY: y});
            el.dispatchEvent(new TouchEvent(name, {bubbles:true, touches:[touch], changedTouches:[touch]}));
          };
          fire("touchstart", 120);
          fire("touchend", 230);
        }""")
        buyer.locator("#sheet").wait_for(state="hidden")
        buyer.locator(".dock [data-act=compose]").click()
        click(buyer, "Find a teammate")
        buyer.locator('#publishItem[data-kind="Team"]').wait_for()
        click(buyer, "Close dialog")
        click(buyer, "Marketplace")
        buyer.locator("#college").select_option(label="Sample College")
        assert buyer.locator("#college").input_value() == "Sample College"
        buyer.locator(".shop article").wait_for()
        click(buyer, "Product filters")
        fill(buyer, maximum="400", pickup="Library")
        click(buyer, "Apply filters")
        buyer.locator("main .empty").wait_for()
        click(buyer, "Edit filters")
        fill(buyer, maximum="450")
        click(buyer, "Apply filters")
        buyer.locator(".shop article").wait_for()
        click(buyer, "Save filters")
        fill(buyer, name="Library deals")
        click(buyer, "Save filter set")
        buyer.locator("#sheet").wait_for(state="hidden")
        buyer.reload()
        click(buyer, "menu")
        buyer.locator("#sheet nav").get_by_role("button", name="Saved", exact=True).click()
        click(buyer, "Library deals")
        buyer.locator(".shop article").wait_for()
        shot(buyer, "shop")
        buyer.locator(".photo").first.click()
        buyer.locator(".quick-photo").wait_for()
        click(buyer, "View details")
        buyer.get_by_text("Save ₹110 on the listed separate prices").wait_for()
        click(buyer, "Enlarge photo 1")
        buyer.locator('#large').evaluate('img => img.decode()')
        assert buyer.locator("#position").inner_text() == "1 / 2"
        click(buyer, "Next")
        assert buyer.locator("#position").inner_text() == "2 / 2"
        buyer.keyboard.press("ArrowLeft")
        assert buyer.locator("#position").inner_text() == "1 / 2"
        for width in [320, 390, 768, 1440]:
            buyer.set_viewport_size({"width": width, "height": 844})
            assert buyer.evaluate("document.querySelector('#viewer').scrollWidth <= innerWidth")
        buyer.set_viewport_size({"width": 390, "height": 844})
        click(buyer, "Close preview")
        buyer.get_by_text("Price history", exact=True).click()
        buyer.locator("details polyline").wait_for()
        buyer.get_by_text("Price alert", exact=True).click()
        buyer.locator("#target [name=target]").fill("420")
        click(buyer, "Set price alert")
        buyer.get_by_text("Remove price alert").wait_for()
        click(buyer, "Remove price alert")
        buyer.get_by_text("Set price alert", exact=True).wait_for(state="attached")
        click(buyer, "Visit store")
        buyer.locator(".store-cover").wait_for()
        assert not buyer.get_by_text("Edit store").count()
        shot(buyer, "store")
        buyer.locator(".storefront button.card").click()
        buyer.locator("#bid").wait_for()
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
        seller.get_by_text("Plan a pickup").click()
        fill(seller,place="Library",meeting="2099-04-01T12:00")
        click(seller,"Suggest meeting")
        seller.get_by_text("Proposed",exact=True).wait_for()
        click(buyer,"Refresh order")
        click(buyer,"Agree to meeting")
        click(buyer,"Generate 10-minute code")
        code=buyer.locator("#sheet").get_by_text("Code · ").inner_text().split()[-1]
        click(seller,"Refresh order")
        fill(seller,code=code)
        click(seller,"Confirm with code")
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
        buyer.goto("about:blank")
        buyer.goto(url + "/#passport-1")
        buyer.locator("#sheet").get_by_text("First Sale",exact=True).wait_for()
        assert buyer.locator("#sheet h3").first.inner_text()=="Skills"
        assert not buyer.get_by_text("Passport privacy",exact=True).count()
        buyer.goto("about:blank")
        buyer.goto(url + "/#store-1")
        buyer.get_by_text("Customer reviews", exact=True).click()
        buyer.get_by_text("Received in good condition", exact=False).wait_for()
        click(buyer, "Close dialog")
        click(buyer, "Marketplace")
        buyer.wait_for_url("**/#/Market")
        buyer.evaluate("navigator.serviceWorker.ready.then(() => true)")
        buyer.reload()
        buyer.get_by_role("heading", name="Marketplace", exact=True).wait_for()
        assert buyer.url.endswith("#/Market")
        assert buyer.evaluate("!!navigator.serviceWorker.controller")
        assert buyer.evaluate("caches.keys()") == []
        buyer.context.set_offline(True)
        buyer.reload()
        buyer.get_by_text("You’re offline").wait_for()
        assert "Vihaan" not in buyer.locator("body").inner_text()
        buyer.context.set_offline(False)
        buyer.get_by_text("Try again").click()
        buyer.locator(".hero").wait_for()
        click(seller, "Close dialog")
        click(seller, "Create")
        click(seller, "Sell an item")
        seller.get_by_text("Run an auction", exact=True).click()
        fill(seller, title="Vintage calculator", description="Working keys",
             price="320", expires="2099-12-30", location="Library",
             auction_minutes="30", increment="20", reserve="340")
        click(seller, "Publish listing")
        seller.get_by_text("Auction · Live", exact=True).wait_for()
        buyer.goto("about:blank")
        buyer.goto(url + "/#listing-2")
        buyer.locator("#auctionBid").wait_for()
        assert not buyer.locator("#bid").count()
        click(buyer, "Place bid")
        buyer.get_by_text("You lead this auction").wait_for()
        assert buyer.evaluate("document.querySelector('#sheet').scrollWidth <= innerWidth")
        shot(buyer, "auction")
        click(seller, "Close dialog")
        seller.locator(".shop .photo").first.click()
        seller.locator("#product-preview").evaluate("""el => {
          for (const [type, clientX] of [["touchstart", 240], ["touchend", 70]]) {
            const touch = new Touch({identifier: 1, target: el, clientX, clientY: 120});
            el.dispatchEvent(new TouchEvent(type, {touches: [touch], changedTouches: [touch]}));
          }
        }""")
        assert seller.locator("#sheet-title").inner_text() == "Engineering mathematics"
        click(seller, "Previous item")
        assert seller.locator("#sheet-title").inner_text() == "Vintage calculator"
        click(seller, "Close dialog")
        click(seller, "Create")
        click(seller, "Rent an item")
        fill(seller, title="Camera", description="Includes a lens", price="500",
             hourly="75", expires="2099-12-30", location="Library")
        click(seller, "Publish listing")
        seller.get_by_text("Block dates").click()
        fill(seller, starts="2099-01-01", ends="2099-01-01")
        click(seller, "Block selected dates")
        seller.get_by_text("Remove block").wait_for()
        buyer.goto("about:blank")
        buyer.goto(url + "/#listing-3")
        fill(buyer, starts="2099-01-01", ends="2099-01-02")
        buyer.get_by_text("Dates unavailable", exact=True).wait_for()
        fill(buyer, starts="2099-01-02", note="Library")
        buyer.locator("#bid select[name=unit]").select_option(label="Hour")
        buyer.get_by_text("3 h · Total ₹225").wait_for()
        click(buyer, "Make offer")
        buyer.get_by_text("₹225 total").wait_for()
        click(seller, "Close dialog")
        click(seller, "Orders")
        seller.locator("main button.card").filter(has_text="Camera").first.click()
        click(seller, "Accept & reserve")
        seller.get_by_text("Booked", exact=True).wait_for()
        seller.get_by_text("₹225 total").wait_for()
        click(buyer, "Close dialog")
        buyer.goto("about:blank")
        buyer.goto(url + "/#listing-3")
        today = buyer.locator("#bid [name=starts]").get_attribute("min")
        fill(buyer, starts=today, ends=today, note="Today")
        click(buyer, "Make offer")
        buyer.get_by_text("₹500 total").wait_for()
        click(seller, "Close dialog")
        seller.locator("main button.card").filter(has_text="Camera · Offered").first.click()
        click(seller, "Accept & reserve")
        seller.get_by_text("Booked", exact=True).wait_for()
        click(seller, "Confirm handoff")
        seller.get_by_text("Waiting for the other person").wait_for()
        click(buyer, "Refresh order")
        buyer.get_by_text("Booked", exact=True).wait_for()
        click(buyer, "Confirm handoff")
        buyer.get_by_text("Add condition photo").click()
        buyer.locator("#proof input").set_input_files("web/study-small.webp")
        click(buyer, "Save photo")
        buyer.locator('#sheet figure img').evaluate('img => img.decode()')
        click(buyer, "Back to order")
        buyer.get_by_text("Report damage or open dispute").click()
        buyer.locator("#damage textarea").fill("Lens scratch")
        click(buyer, "Open dispute")
        buyer.get_by_text("Dispute · Open").wait_for()
        click(seller, "Close dialog")
        click(seller, "Create")
        click(seller, "Offer a service")
        seller.get_by_text("Premium", exact=True).click()
        fill(seller, title="Design review", description="Portfolio feedback", price="200",
             expires="2099-12-30", basic_scope="One page", basic_delivery="One day",
             premium="750", premium_scope="Five pages", premium_delivery="Two days",
             premium_revisions="2", premium_extra="Video notes", premium_fee="100")
        click(seller, "Publish listing")
        seller.locator("#picture").wait_for()
        buyer.goto("about:blank")
        buyer.goto(url + "/#listing-4")
        buyer.locator("#bid select[name=package]").select_option(label="Premium")
        buyer.locator("#bid select[name=extra]").select_option(label="Yes")
        buyer.get_by_text("Booking total ₹850").wait_for()
        fill(buyer, note="Portfolio")
        click(buyer, "Request booking")
        buyer.get_by_text("Five pages", exact=True).wait_for()
        click(seller, "Close dialog")
        click(seller, "Orders")
        seller.locator("main button.card").filter(has_text="Design review").first.click()
        click(seller, "Accept & reserve")
        seller.get_by_text("Reserved", exact=True).wait_for()
        click(buyer, "Refresh order")
        buyer.set_viewport_size({"width":320,"height":844})
        buyer.get_by_role("button", name="Demo checkout · ₹850").wait_for()
        assert buyer.evaluate("document.querySelector('#sheet').scrollWidth <= innerWidth")
        click(buyer, "Demo checkout · ₹850")
        buyer.get_by_text("Demo checkout recorded · ₹850").wait_for()
        for width in [320,390,768,1440]:
            buyer.set_viewport_size({"width":width, "height":844})
            assert buyer.evaluate("document.querySelector('#sheet').scrollWidth <= innerWidth")
        click(seller,"Close dialog")
        click(seller,"Messages")
        seller.locator("[data-act='inboxView:Services']").click()
        seller.locator("#conversations").get_by_text("Design review",exact=False).wait_for()
        assert "Camera" not in seller.locator("#conversations").inner_text()
        seller.locator("[data-act='inboxView:Marketplace']").click()
        seller.locator("#filterInbox").fill("Camera")
        assert "Engineering mathematics" not in seller.locator("#conversations").inner_text()
        click(seller,"Create")
        click(seller,"Community post")
        fill(seller,title="Workshop vote",description="Pick a subject",expires="2099-12-30",poll="Python\nDesign")
        click(seller,"Publish listing")
        seller.locator("#picture").wait_for()
        buyer.goto("about:blank")
        buyer.goto(url+"/#listing-5")
        click(buyer,"Python · 0")
        buyer.get_by_role("button",name="Python · 1").wait_for()
        click(seller,"Close dialog")
        click(seller,"Community")
        click(seller,"Clubs")
        click(seller,"Request a club profile")
        fill(seller,name="Robotics",about="Build robots",committee="Lead")
        click(seller,"Request review")
        seller.get_by_text("Awaiting review",exact=True).wait_for()
        click(seller,"Close dialog")
        click(seller,"Create")
        click(seller.locator("#sheet"),"Group buy")
        fill(seller,title="Hoodies",description="Club wear",expires="2099-12-30",price="500",target="10",minimum="2",tiers="2:400")
        click(seller,"Publish listing")
        seller.locator("#picture").wait_for()
        buyer.goto("about:blank")
        buyer.goto(url+"/#listing-6")
        fill(buyer,qty="2",size="L",colour="Blue",custom="=test")
        click(buyer,"Confirm order")
        buyer.get_by_text("₹400 each",exact=True).wait_for()
        seller.goto("about:blank")
        seller.goto(url+"/#listing-6")
        click(seller,"Finalize 2 units")
        seller.get_by_text("Confirmed",exact=True).first.wait_for()
        with seller.expect_download() as result:
            click(seller,"Download CSV")
        assert chr(39)+"=test" in result.value.path().read_text()
        assert not errors, errors
        print("Exchange browser flow passed")
    except Exception:
        print(errors)
        for p in (buyer, seller):
            print(p.locator("body").inner_text()[-390:])
        raise
    finally:
        browser.close()
