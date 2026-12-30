"""Local diagnostic, no network or paint-time performance claims."""
import os, shutil, statistics
from playwright.sync_api import sync_playwright
from local_server import serve

with serve(8346) as url, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROME") or shutil.which("chromium"))
    p=browser.new_page(viewport=dict(width=1440,height=900))
    p.set_default_timeout(6000)
    r=p.request.post(url+"/auth/register",headers={"X-Pact":"1"},
                     data=dict(name="Sample",email="sample@example.test",password="LongTest1234!"))
    assert r.ok
    p.goto(url+"/#/Market")
    p.locator("main .filters").first.wait_for()
    samples=p.evaluate("""async()=>{
      const samples=[];
      for(let i=0;i<33;i++){
        await new Promise(requestAnimationFrame);
        const t=performance.now();
        render();
        document.querySelector("main").getBoundingClientRect();
        samples.push(performance.now()-t);
      }
      return samples.slice(3);
    }""")
    print("Warm Market render + layout ms",round(statistics.median(samples),2),
          "median of",len(samples))
    p.emulate_media(reduced_motion="reduce")
    p.locator(".rail [data-act=\"go:Orders\"]").click()
    p.get_by_text("Orders & offers",exact=True).wait_for()
    assert not p.evaluate("document.querySelector('main').getAnimations().length")
    browser.close()
