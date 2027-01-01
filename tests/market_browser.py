"""Check marketplace comparisons with isolated buyer and seller sessions."""
import os
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from local_server import serve


Path("build").mkdir(exist_ok=True)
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

    buyer.get_by_text("₹2,450", exact=True).wait_for()
    category = buyer.get_by_label("Sale category", exact=True)
    category.select_option(label="Cameras")
    assert buyer.locator(".price-median").inner_text() == "₹2,800"
    assert buyer.locator(".shop article").count() == 3
    limit = buyer.get_by_role("slider", name="Spending limit")
    limit.press("ArrowLeft")
    assert buyer.locator(".shop article").count() == 2
    assert buyer.locator(".price-distribution output").inner_text() == "₹3,199"
    limit.press("Home")
    assert not buyer.locator(".shop article").count()
    click("Reset prices")
    assert buyer.locator(".shop article").count() == 4
    for width in (320, 390, 800, 1360):
        buyer.set_viewport_size({"width":width, "height":980})
        assert buyer.evaluate("document.body.scrollWidth <= innerWidth"), width
    buyer.mouse.move(0, 0)
    buyer.screenshot(path="build/market-price.png", animations="disabled")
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
    click("Keep browsing")
    buyer.locator(".shop article").filter(has_text="Pocket camera").get_by_text("Details", exact=True).click()
    options = sheet.locator(".alternative")
    options.first.wait_for()
    assert options.count() == 2
    assert "₹1,100 less" in options.first.inner_text()
    assert "₹400 less" in options.last.inner_text()
    assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth")
    buyer.set_viewport_size({"width": 1360, "height": 980})
    sheet.locator(".alternatives").screenshot(path="build/lower.png", animations="disabled")
    options.first.get_by_text("Compare pair").click()
    sheet.get_by_text("₹1,100", exact=True).wait_for()
    assert sheet.locator(".compare-card").count() == 2
    assert not sheet.get_by_text("Remove", exact=True).count()
    click("Back to listing")
    options.first.wait_for()
    click("Close dialog")
    click("Compare (3)")
    assert sheet.get_by_text("Studio lamp", exact=True).count() == 1
    click("Clear comparison")
    assert not buyer.locator(".compare-tray").count()
    click("Plan a budget")
    sheet.get_by_text("Browse marketplace", exact=True).wait_for()
    click("Close dialog")
    for listing in range(1, 5):
        post(buyer, "campus/save", id=listing)
    # A saved request has a budget, not a purchase price.
    wanted = post(seller, "campus/post", kind="Wanted", title="Camera bag", price=150,
                  category="Cameras", description="Small bag", condition="Good", expires="2099-01-01")
    post(buyer, "campus/save", id=wanted["id"])
    buyer.goto("about:blank")
    buyer.goto(url + "/#/Saved")
    click("Plan a budget")
    assert not sheet.get_by_text("Camera bag", exact=True).count()
    output = sheet.locator("output")
    output.get_by_text("₹8,700", exact=True).wait_for()
    sheet.get_by_label("Budget (₹)").fill("6000")
    sheet.get_by_label("People", exact=True).fill("3")
    output.get_by_text("₹2,700 over budget", exact=True).wait_for()
    click("Fit most items")
    assert sheet.locator("input:checked").count() == 3
    assert not sheet.get_by_label("Pocket camera", exact=True).is_checked()
    output.get_by_text("₹500 left", exact=True).wait_for()
    output.get_by_text("1 × ₹1,834 + 2 × ₹1,833", exact=True).wait_for()
    for width in (320, 390, 1280):
        buyer.set_viewport_size({"width":width, "height":940})
        assert sheet.evaluate("el => el.scrollWidth <= el.clientWidth"), width
        sheet.evaluate("el => el.scrollTop = 0")
        buyer.mouse.move(0, 0)
        buyer.screenshot(path=f"build/budget-{width}.png", animations="disabled")
    sheet.get_by_label("Travel camera", exact=True).uncheck()
    output.get_by_text("₹900 each", exact=True).wait_for()
    sheet.get_by_label("Budget (₹)").fill("0")
    click("Fit most items")
    assert not sheet.locator("input:checked").count()
    sheet.get_by_label("People", exact=True).fill("0")
    output.get_by_text("Enter a whole rupee amount", exact=False).wait_for()
    click("Close dialog")
    click("Plan a budget")
    assert sheet.get_by_label("Budget (₹)").input_value() == ""
    assert sheet.locator("input:checked").count() == 4
    sheet.get_by_label("People", exact=True).fill("2")
    sheet.locator("#budgetMode").select_option("person")
    sheet.get_by_label("Budget (₹)").fill("1500")
    output.get_by_text("GROUP LIMIT · ₹3,000", exact=True).wait_for()
    click("Pin Pocket camera")
    click("Fit most items")
    assert sheet.locator("input:checked").count() == 1
    assert sheet.get_by_label("Pocket camera", exact=True).is_disabled()
    output.get_by_text("₹200 over budget", exact=True).wait_for()
    assert output.locator(".budget-mix circle").count() == 1
    click("Undo fit")
    assert sheet.locator("input:checked").count() == 4
    state = buyer.request.get(url + "/state?compact_orders=true").json()["campus"]
    assert sum(bool(x["saved"]) for x in state["items"]) == 5
    assert state["deals"] == []
    assert not errors, errors
    browser.close()
    print("Marketplace checks passed")
