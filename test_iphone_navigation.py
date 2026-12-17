from playwright.sync_api import sync_playwright

BASE = "file:///c:/Users/MZC/OneDrive%20-%20Megazone%20Cloud%20Corporation/Business/VSCode_ABS_Mina/ClickThroughDemo/galaxy.html"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.6 Mobile/15E148 Safari/604.1"
TESTS = [("s1", "M365 Copilot in Outlook 데모보기"), ("scw", "M365 Copilot Cowork 데모보기"), ("s2", "Copilot Code 데모보기"), ("s3", "Scout 데모보기")]

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(headless=True, executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
    context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True, has_touch=True, user_agent=UA)
    page = context.new_page()
    results = []
    for section, label in TESTS:
        page.goto(f"{BASE}?iphone={section}#{section}", wait_until="load")
        link = page.get_by_role("link", name=label)
        link.scroll_into_view_if_needed()
        href = link.get_attribute("href")
        link.tap()
        page.wait_for_timeout(650)
        body = page.locator("body").inner_text()
        results.append({"section": section, "href": href, "url": page.url, "title": page.title(), "404": "There isn't a GitHub Pages site here" in body or "Megazone Galaxy로 이동 중" in body})
    browser.close()

for result in results:
    print(result)
assert all(result["404"] is False and "ClickThrough_All" in result["url"] for result in results)
