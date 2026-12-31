"""Explore projects with synthetic profiles and real API data."""
from datetime import date, timedelta
from pathlib import Path
import os
import shutil

from playwright.sync_api import sync_playwright
from local_server import serve


with serve(8350) as url, sync_playwright() as pw:
    Path("build").mkdir(exist_ok=True)
    browser = pw.chromium.launch(executable_path=os.getenv("CHROME") or shutil.which("chromium"))
    owner, viewer = browser.new_page(), browser.new_page(viewport={"width": 1400, "height": 1080})
    viewer.set_default_timeout(6000)
    errors = []
    viewer.on("pageerror", lambda error: errors.append(str(error)))

    def post(page, path, **payload):
        response = page.request.post(url + "/" + path, headers={"X-Pact": "1"}, data=payload)
        assert response.ok, response.text()
        return response.json()

    for page, name in ((owner, "Studio"), (viewer, "Student")):
        post(page, "auth/register", name=name, email=name + "@example.test", password="LongTest1234!")
    post(viewer, "do/profile", name="Student", profile={"skills": "Python, SQL, Figma"})
    for title, desc, skills, days, budget in [
        ("Campus radio", "Build a player for student interviews.", "JavaScript, Audio", 6, 3500),
        ("Lab inventory", "Track equipment loans across two labs.", "SQL, Python, Django", 4, 6200),
        ("Library insights", "Explore reading trends from anonymised data.", "Python, SQL", 2, 4500),
        ("Festival guide", "Design a pocket guide to the spring festival.", "Figma, Illustration", 4, 2800),
        ("Green commute", "Map student cycling routes to campus.", "Python, Maps, JavaScript", 1, 5000),
        ("Study circles", "Prototype a peer mentoring directory.", "Figma, UX research", 5, 3200),
    ]:
        post(owner, "do/publish", terms=dict(title=title, description=desc, skills=skills,
             category="Web", deliverables="App", scope="Prototype", currency="INR", budget=str(budget),
             deadline=(date.today() + timedelta(days=days)).isoformat(), milestones="Delivery",
             ip="Shared", revisions="2", cancellation="Mutual"))
    viewer.goto(url + "/#/Explore")
    tiles = viewer.locator(".project-tile")
    tiles.first.wait_for()
    viewer.get_by_label("Sort projects").select_option(label="Skill coverage")
    tiles.first.get_by_text("Library insights", exact=True).wait_for()
    assert tiles.first.get_by_role("img", name="2 of 2 listed skills match your profile").count() == 1
    assert tiles.nth(1).get_by_text("2/3 skills").count() == 1
    assert tiles.last.get_by_text("0/2 skills").count() == 1
    for width in (1400, 768, 390, 320):
        viewer.set_viewport_size({"width": width, "height": 1024})
        assert viewer.evaluate("document.body.scrollWidth <= innerWidth"), width
        if width in (1400, 390):
            viewer.screenshot(path=f"build/coverage-{width}.png", full_page=True, animations="disabled")
    viewer.set_viewport_size({"width": 390, "height": 844})
    viewer.reload()
    demand = viewer.get_by_role("button", name="Skill demand", exact=True)
    assert demand.get_attribute("aria-expanded") == "false"
    demand.click()
    python = viewer.get_by_role("button", name="Python · 3 projects · On your profile")
    python.wait_for()
    python.click()
    assert tiles.count() == 3
    assert python.get_attribute("aria-pressed") == "true"
    viewer.get_by_role("button", name="Clear Python").click()
    assert tiles.count() == 6
    viewer.get_by_label("Sort projects").select_option(label="Skill coverage")
    for width in (320, 390, 768, 1400):
        viewer.set_viewport_size({"width": width, "height": 1024})
        assert viewer.evaluate("document.body.scrollWidth <= innerWidth"), width
        if width in (390, 1400):
            viewer.mouse.move(0, 0)
            viewer.locator("#projectSort").blur()
            viewer.screenshot(path=f"build/demand-{width}.png", full_page=True, animations="disabled")
    viewer.get_by_role("button", name="Deadlines", exact=True).click()
    viewer.locator(".deadline-days").wait_for()
    assert not errors, errors
    browser.close()
    print("Project discovery passed")
