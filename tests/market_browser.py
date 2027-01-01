"""Check marketplace comparisons with isolated buyer and seller sessions."""
import os
import shutil
from datetime import date, timedelta
from playwright.sync_api import sync_playwright
from local_server import serve


with serve(8353) as url, sync_playwright() as pw:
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
    seller = account("Seller")
    buyer = account("Buyer")
    for title, price, category in [
        ("Studio lamp", 600, "Other"), ("Pocket camera", 3200, "Cameras"),
        ("Travel camera", 2800, "Cameras"), ("Compact camera", 2100, "Cameras")
    ]:
        post(seller, "campus/post", kind="Sale", title=title, price=price,
             category=category, description="Working condition", condition="Good", expires="2099-01-01")

    buyer.set_viewport_size({"width": 1360, "height": 980})
    buyer.goto(url + "/#/Market")

    def click(name):
        buyer.get_by_role("button", name=name, exact=True).click()

    for title in ("Compact camera", "Travel camera", "Pocket camera"):
        click("Compare " + title)
    click("Compare Studio lamp")
    assert buyer.locator(".compare-pick[aria-pressed=true]").count() == 3
    assert not buyer.locator(".compare-tray").get_by_text("Studio lamp").count()
    click("Compare (3)")
    sheet = buyer.locator("#sheet")
    sheet.get_by_text("₹1,100", exact=True).wait_for()
    assert sheet.get_by_text("Lowest price", exact=True).count() == 1
    assert sheet.get_by_text("₹700 above lowest", exact=True).count() == 1
    buyer.mouse.move(0, 0)
    buyer.screenshot(path="build/compare.png", animations="disabled")
    for width in (768, 390, 320):
        buyer.set_viewport_size({"width": width, "height": 840})
        assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth"), width
    sheet.get_by_role("button", name="Remove", exact=True).last.click()
    sheet.get_by_text("₹700", exact=True).wait_for()
    click("Keep browsing")
    click("Compare Studio lamp")
    click("Compare (3)")
    assert not sheet.locator("progress").count()
    click("Clear comparison")
    assert not buyer.locator(".compare-tray").count()
    assert not errors, errors
    browser.close()
    print("Marketplace checks passed")
