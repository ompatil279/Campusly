"""Verify a real group order through two separate browser sessions."""
import os
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from local_server import serve


Path("build").mkdir(exist_ok=True)
with serve(8355) as url, sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME") or shutil.which("chromium"))
    errors = []

    def post(page, route, **data):
        r = page.request.post(url+route, headers={"X-Pact":"1"}, data=data)
        assert r.ok, r.text()
        return r.json()

    def account(name):
        page = browser.new_page(viewport={"width":390,"height":960})
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.set_default_timeout(6500)
        post(page,"/auth/register",name=name,email=name.replace(" ","")+"@example.test",password="LongTest1234!")
        return page

    owner, buyer = account("Art Society"), account("Student")
    record = post(owner,"/campus/post",kind="Group buy",title="Studio hoodies",category="Apparel",
                  description="Winter collection",expires="2099-01-01",target="12",minimum="3",
                  price="850",tiers="3:750\n8:650")
    link = url+"/#listing-"+str(record["id"])

    def click(page, name):
        page.get_by_role("button",name=name,exact=True).first.click()

    def check_width(page, width):
        page.set_viewport_size({"width":width,"height":960})
        assert page.locator("#sheet").evaluate("s=>s.scrollWidth<=s.clientWidth"), width

    buyer.goto(link)
    click(buyer,"Add variant")
    click(buyer,"Add variant")
    click(buyer,"Remove")
    for i, data in enumerate([("2","M","Navy","Sky"),("1","L","Cream","Sun")]):
        row = buyer.locator(".variant").nth(i)
        for field,value in zip(["qty","size","colour","custom"],data):
            row.locator("[name="+field+"]").fill(value)
    assert "₹2,250" in buyer.locator("#groupOrder output").inner_text()
    for w in (320,390,768,1280):
        check_width(buyer,w)
    click(buyer,"Confirm order")
    buyer.get_by_text("₹750 each",exact=True).wait_for()
    buyer.locator(".variant").last.locator("[name=custom]").fill("Rain")
    click(buyer,"Update order")
    buyer.locator(".batch-line").filter(has_text="Rain").wait_for()
    owner.goto(link)
    owner.locator(".production summary").click()
    assert "L · Cream" in owner.locator(".production").inner_text()
    click(owner,"Finalize 3 units")
    click(owner,"Mark packed")
    owner.get_by_text("2 packed",exact=True).wait_for()
    check_width(owner,320)
    check_width(owner,1280)
    owner.locator(".batch").screenshot(path="build/packing.png", animations="disabled")
    buyer.goto("about:blank")
    buyer.goto(link)
    click(buyer,"Confirm receipt")
    click(buyer,"Yes, received")
    buyer.get_by_text("2 collected",exact=True).wait_for()
    check_width(buyer,390)
    buyer.locator(".batch").screenshot(path="build/collection.png",animations="disabled")
    assert not errors,errors
    browser.close()
    print("Mixed variants, edit, production totals, packing and receipt passed")
