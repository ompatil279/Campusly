"""Test activity and team roles across isolated phone contexts."""
import os
import shutil
from datetime import date, timedelta
from playwright.sync_api import sync_playwright
from local_server import serve


with serve(8345) as url, sync_playwright() as pw:
    engine=os.getenv("BROWSER","chromium")
    browser={"chromium":pw.chromium,"firefox":pw.firefox,"webkit":pw.webkit}[engine].launch(
        executable_path=(os.getenv("CHROME") or shutil.which("chromium")) if engine=="chromium" else None)
    errors=[]
    def account(name):
        page=browser.new_page(viewport={"width":360,"height":820},has_touch=True)
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.set_default_timeout(6000)
        post(page,"auth/register",name=name,email=name+"@example.test",password="LongTest1234!")
        return page

    def post(page,path,**data):
        r=page.request.post(url+"/"+path,data=data,headers={"X-Pact":"1"})
        assert r.ok,r.text()
        return r.json()

    requester=account("Requester")
    seller=account("Seller")
    fields=dict(title="Tripod",description="Small folding stand",price=300,category="Cameras",
                expires="2099-01-01",condition="New")
    post(requester,"campus/post",kind="Wanted",identity="Hide my name",**fields)
    post(seller,"campus/post",kind="Sale",**fields)
    seller.goto(url+"/#listing-1")
    dialog=seller.locator("#sheet")
    dialog.get_by_text("Private requester",exact=True).wait_for()
    assert "Requester" not in dialog.inner_text()
    assert not dialog.locator("#bid").count()
    requester.goto(url+"/#listing-1")
    requester.get_by_role("button",name="Tripod · Sale").click()
    requester.locator("#bid").wait_for()
    requester.goto("about:blank")
    requester.goto(url+"/#/Market")
    requester.locator("#universal input").fill("camera under 600")
    requester.locator("#universal input").press("Enter")
    requester.get_by_role("button",name="Save search",exact=True).click()
    requester.get_by_role("button",name="Remove search",exact=True).wait_for()
    post(seller,"campus/post",kind="Sale",**{**fields,"title":"Camera case"})
    requester.locator("header .alerts").click()
    requester.get_by_role("button",name="Saved searches · 1 new listing").click()
    requester.locator("#sheet").get_by_role("button",name="Camera case").click()
    requester.locator("#bid").wait_for()
    post(requester,"campus/offer",id=2,price=290,note="Pickup")
    seller.goto("about:blank")
    seller.goto(url+"/#/Orders")
    query=seller.get_by_role("searchbox",name="Search orders")
    stage=seller.get_by_label("Filter orders")
    results=seller.locator("#orderResults")
    query.fill("REQUESTER tripod")
    results.get_by_text("1 order",exact=True).wait_for()
    stage.select_option("Completed")
    results.get_by_text("No matching orders",exact=False).wait_for()
    seller.get_by_role("button",name="Clear filters").click()
    assert query.input_value()==""
    stage.select_option("Offers")
    results.get_by_role("button",name="Tripod",exact=False).wait_for()
    seller.set_viewport_size({"width":320,"height":740})
    assert seller.evaluate("document.body.scrollWidth<=innerWidth")
    seller.get_by_role("button",name="My insights").click()
    dialog.get_by_text("Offers received",exact=True).wait_for()
    assert dialog.locator("circle").count()==1
    assert dialog.locator(".offer-calendar span").count()==28
    seller.set_viewport_size({"width":1200,"height":960})
    seller.screenshot(path=f"build/insights-{engine}.png",animations="disabled")
    for width in (320,360,390,430,768,1024,1440,1920):
        for page in (requester,seller):
            page.set_viewport_size({"width":width,"height":740})
            assert page.evaluate("document.body.scrollWidth<=innerWidth && sheet.scrollWidth<=sheet.clientWidth"),width
    requester.set_viewport_size({"width":360,"height":410})
    requester.locator("#bid textarea").fill("Keep this note")
    requester.context.set_offline(True)
    requester.locator("#connection").wait_for()
    requester.context.set_offline(False)
    requester.locator("#connection").wait_for(state="hidden")
    assert requester.locator("#bid textarea").input_value()=="Keep this note"
    dialog.locator("[name=from]").fill("2099-01-01")
    dialog.get_by_text("Apply dates").click()
    dialog.get_by_text("No offers in this period.").wait_for()
    # Seed enough real offers to cross the first rendering boundary.
    seller.goto("about:blank")
    for i in range(20):
        item=post(seller,"campus/post",kind="Sale",**{**fields,"title":f"Notebook {i}"})
        post(requester,"campus/offer",id=item["id"],price=250,note="Pickup")
    post(seller,"campus/accept",id=2,deal=1)
    post(requester,"campus/meet",id=2,deal=1,place="Library",meeting="2099-01-01T12:00")
    post(requester,"campus/talk",id=2,deal=1,body="See you there",nonce="orders_test_12345")
    with seller.expect_response(url + "/state?compact_orders=true") as refresh:
        seller.goto(url+"/#/Orders")
    summaries = refresh.value.json()["campus"]["deals"]
    assert len(summaries) == 21
    assert summaries[-1]["pickup"] == {"place": "Library"}
    assert all("note" not in row and "seller_ok" not in row for row in summaries)
    results.get_by_text("20 of 21 orders").wait_for()
    assert results.locator(".card").count()==20
    seller.set_viewport_size({"width":390,"height":844})
    seller.screenshot(path="build/orders-"+engine+".png",animations="disabled")
    results.get_by_text("Show more orders").click()
    results.get_by_text("21 of 21 orders").wait_for()
    stage.select_option("Unread")
    results.get_by_text("1 order",exact=True).wait_for()
    seller.get_by_role("button", name="Pickup schedule").click()
    dialog.get_by_text("Needs your reply", exact=True).wait_for()
    assert not dialog.get_by_role("button", name="Add to calendar").count()
    dialog.get_by_text("Library", exact=True).wait_for()
    assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth")
    dialog.get_by_role("button", name="Review proposal").click()
    dialog.get_by_role("button", name="Agree to meeting").wait_for()
    with seller.expect_response(url + "/state?compact_orders=true"):
        dialog.get_by_role("button", name="Close dialog").click()
    stage.select_option("Pickups")
    query.fill("library")
    with seller.expect_response(url + "/thread/1?detail=true") as detail:
        results.get_by_role("button",name="Tripod",exact=False).click()
    assert detail.value.json()["order"]["pickup"]["version"] == 1
    dialog.get_by_text("Library",exact=True).wait_for()
    dialog.locator("#dealMessages .line").filter(has_text="See you there").wait_for()
    assert dialog.locator("#pickupFailure").get_attribute("data-version") == "1"
    # Keep the refresh pending while the user starts their next action.
    held = []
    seller.route("**/state?compact_orders=true", lambda route: held.append(route), times=1)
    with seller.expect_request(url + "/state?compact_orders=true"):
        dialog.get_by_role("button", name="Close dialog").click()
    seller.locator('button[data-act="compose"]:visible').first.click()
    create = dialog.get_by_role("button", name="Offer a service")
    create.wait_for(timeout=2000)
    assert len(held) == 1
    with seller.expect_response(url + "/state?compact_orders=true"):
        held[0].continue_()
    create.click()
    dialog.locator('[name="title"]').wait_for()
    # Confirm the proposal in another session and download the current meeting.
    post(seller, "campus/agree", id=2, deal=1, version=1)
    requester.goto("about:blank")
    requester.goto(url + "/#/Orders")
    requester.get_by_role("button", name="Pickup schedule").click()
    requester.locator("#sheet").get_by_text("Confirmed", exact=True).wait_for()
    reminder = requester.get_by_label("Calendar reminder")
    assert reminder.input_value() == "0"
    reminder.select_option("30")
    with requester.expect_download() as download:
        requester.get_by_role("button", name="Add to calendar").click()
    assert download.value.suggested_filename == "pickup-1.ics"
    event = download.value.path().read_text()
    assert "LOCATION:Library" in event and "DTSTART:20990101T120000" in event
    assert "See you there" not in event
    assert "TRIGGER:-PT30M" in event and event.count("BEGIN:VALARM") == 1
    assert requester.locator("#sheet").evaluate("el => el.scrollWidth <= el.clientWidth")
    # Closing a role must update an applicant's open board without navigation.
    applicant = account("Applicant")
    terms = dict(title="Campus Map", description="Build an interactive map for new students.", skills="JavaScript, UI design", category="Web",
                 deliverables="App", scope="Navigation", deadline=(date.today() + timedelta(days=6)).isoformat(),
                 budget="5000", currency="INR", milestones="Delivery", ip="Shared",
                 revisions="2", cancellation="Mutual")
    project = post(requester, "do/publish", terms=terms)["p"]
    room = post(seller, "do/discuss", p=project)["r"]
    seller.goto("about:blank")
    post(requester, "do/allow_chat", r=room)
    post(requester, "do/message", r=room, body="Can we include the library?")
    seller.goto(url + "/#/Explore")
    seller.get_by_role("button", name="Not contacted", exact=True).click()
    seller.get_by_text("0 projects", exact=True).wait_for()
    seller.get_by_role("button", name="Contacted", exact=True).click()
    seller.locator(".project-tile h3").filter(has_text="Map").wait_for()
    assert seller.evaluate("document.body.scrollWidth <= innerWidth")
    chat = seller.get_by_role("button", name="Open chat · Discussion · 1 unread", exact=True)
    chat.scroll_into_view_if_needed()
    seller.screenshot(path="build/project-chat.png", animations="disabled")
    with seller.expect_response(url + "/room/" + str(room)):
        chat.click()
    seller.locator("#message").wait_for()
    seller.locator(".bubble").filter(has_text="Can we include the library?").wait_for()
    post(seller, "do/offer", r=room, terms=terms)
    for party in (requester, seller):
        post(party, "do/approve", r=room, v=1)
    post(requester, "roles/create", r=room, title="Map designer", skills="UX",
         activity="Research", hours="Weekends", seats=1)
    for page in (requester, applicant):
        page.goto("about:blank")
        page.goto(url + "/#/Workspace")
        page.get_by_text("Map designer", exact=True).wait_for()
    applicant.get_by_role("button", name="Apply for role").click()
    applicant.locator("#rolePitch textarea").fill("Available on Saturday")
    applicant.get_by_role("button", name="Send application").click()
    withdraw = applicant.get_by_role("button", name="Withdraw application")
    withdraw.wait_for()
    requester.get_by_text("Available on Saturday", exact=True).wait_for()
    assert applicant.evaluate("document.body.scrollWidth <= innerWidth")
    applicant.screenshot(path="build/role-" + engine + ".png", animations="disabled")
    requester.get_by_role("button", name="Close role", exact=True).click()
    requester.get_by_role("dialog").get_by_role("button", name="Close role").click()
    withdraw.wait_for(state="hidden")
    card = applicant.locator("article").filter(has_text="Map designer")
    card.get_by_text("Closed", exact=True).wait_for()
    applicant.screenshot(path="build/role-closed-" + engine + ".png", animations="disabled")
    assert not card.get_by_role("button", name="Apply for role").count()
    assert applicant.evaluate("document.body.scrollWidth <= innerWidth")
    assert not errors,errors
    browser.close()
    print(engine,"activity checks passed")
