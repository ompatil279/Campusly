"""Test visibility in two isolated phone contexts."""
import os
import shutil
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
    seller.goto(url+"/#/Orders")
    results.get_by_text("20 of 21 orders").wait_for()
    assert results.locator(".card").count()==20
    seller.set_viewport_size({"width":390,"height":844})
    seller.screenshot(path="build/orders-"+engine+".png",animations="disabled")
    results.get_by_text("Show more orders").click()
    results.get_by_text("21 of 21 orders").wait_for()
    stage.select_option("Unread")
    results.get_by_text("1 order",exact=True).wait_for()
    stage.select_option("Pickups")
    query.fill("library")
    results.get_by_role("button",name="Tripod",exact=False).click()
    dialog.get_by_text("Library",exact=True).wait_for()
    assert not errors,errors
    browser.close()
    print(engine,"activity checks passed")
