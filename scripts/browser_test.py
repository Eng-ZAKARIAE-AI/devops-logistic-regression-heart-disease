import os
import sys
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("CHANNEL"))
    page = browser.new_page(viewport={"width":1120,"height":700})
    page.goto(sys.argv[1])
    for value, expected, name in [("55","Classe","valid"), ("","age","error"), ("55","Classe","recovery")]:
        page.locator("[name=age]").fill(value)
        with page.expect_response("**/predict") as event:
            page.locator("form button[type=submit]").click()
        assert event.value.status == (200 if value else 400)
        expect(page.locator("output")).to_contain_text(expected)
        page.screenshot(path=f"screenshots/{name}.png", full_page=True)
    browser.close()
