"""Re-make the README screenshots from the real app with the fake camera (fakecam.py).

Usage:  .venv\\Scripts\\python.exe make_screenshots.py
"""
from playwright.sync_api import sync_playwright

import fakecam

OUT = "docs/screenshots/"


def main():
    base, server = fakecam.serve_docs()
    with sync_playwright() as p:
        browser = fakecam.launch(p)

        # dark and light theme, the app reading a letter
        page = fakecam.open_app(browser, base)
        page.evaluate("window.__show = 'C'")
        page.wait_for_function("document.getElementById('sentence').value.endsWith('C')", timeout=15000)
        page.wait_for_timeout(300)
        page.screenshot(path=OUT + "app-dark.png")
        page.evaluate("window.__show = null")
        page.wait_for_timeout(600)
        page.click("#lightBtn")
        page.evaluate("window.__show = 'B'")
        page.wait_for_function("document.getElementById('sentence').value.endsWith('B')", timeout=15000)
        page.wait_for_timeout(300)
        page.screenshot(path=OUT + "app-light.png")

        # "Did you mean…?" after a misspelled word
        page.evaluate("window.__show = null")
        page.click("#darkBtn")
        page.evaluate("document.getElementById('sentence').value = 'I NEED HELLP '")
        page.wait_for_selector("#suggestList .sug")
        page.locator("#suggest").scroll_into_view_if_needed()
        page.evaluate("window.scrollBy(0, 120)")
        page.wait_for_timeout(500)
        page.screenshot(path=OUT + "did-you-mean.png")

        # sign guide and settings
        page.locator("#guide").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.locator("#guide").screenshot(path=OUT + "guide-settings.png")
        page.close()

        # camera permission denied: the help message
        page = browser.new_page(viewport={"width": 1280, "height": 760})
        page.add_init_script("localStorage.setItem('lang','en'); navigator.mediaDevices.getUserMedia = async () => "
                             "{ throw new DOMException('Permission denied', 'NotAllowedError'); };")
        page.goto(base + "index.html?theme=dark")
        page.click("#startBtn")
        page.wait_for_timeout(1500)
        page.screenshot(path=OUT + "permission-denied.png")
        page.close()

        # phone
        page = fakecam.open_app(browser, base, viewport=(390, 844))
        page.evaluate("window.__show = 'L'")
        page.wait_for_function("document.getElementById('sentence').value.endsWith('L')", timeout=15000)
        page.wait_for_timeout(300)
        page.screenshot(path=OUT + "phone.png")
        page.close()
        browser.close()
    server.shutdown()
    print("Saved screenshots in", OUT)


if __name__ == "__main__":
    main()
