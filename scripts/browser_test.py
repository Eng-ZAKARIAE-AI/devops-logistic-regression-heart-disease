import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("CHANNEL"))
    page = browser.new_page(viewport={"width":1120,"height":700})
    profiler = page.context.new_cdp_session(page)
    profiler.send("Profiler.enable")
    profiler.send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})
    page.goto(sys.argv[1])
    page.locator("#about").click()
    expect(page.locator("dialog")).to_be_visible()
    page.locator("#close").click()
    page.locator("#motion").click()
    expect(page.locator("body")).to_have_class("paused")
    page.locator("#motion").click()
    page.mouse.move(350, 400)
    for value, expected, name in [("55","Classe","valid"), ("","age","error"), ("55","Classe","recovery")]:
        page.locator("[name=age]").fill(value)
        with page.expect_response("**/predict") as event:
            page.locator("form button[type=submit]").click()
        assert event.value.status == (200 if value else 400)
        expect(page.locator("output")).to_contain_text(expected)
        page.screenshot(path=f"screenshots/{name}.png", full_page=True)
    page.locator("button[type=reset]").click()
    expect(page.locator("output")).to_contain_text("En attente")
    page.emulate_media(reduced_motion="reduce")
    expect(page.locator("body")).to_have_class("paused")
    page.route("**/predict", lambda route: route.abort())
    page.locator("form button[type=submit]").click()
    expect(page.locator("output")).to_contain_text("Service indisponible")

    scripts = profiler.send("Profiler.takePreciseCoverage")["result"]
    profiler.send("Profiler.stopPreciseCoverage")
    script = next(s for s in scripts if urlsplit(s["url"]).path == "/static/cardio.js")
    script["url"] = Path("api/static/cardio.js").resolve().as_uri()
    report = Path("coverage/tmp/browser.json")
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps({"result": [script]}), encoding="utf-8")
    browser.close()
