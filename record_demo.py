"""Record the README demo GIF from the real app: a fake camera shows the sign-guide photos (fakecam.py).

Usage:  .venv\\Scripts\\python.exe record_demo.py docs/demo.gif HEY
Needs:  pip install playwright pillow  (and Microsoft Edge, or `playwright install chromium`)
"""
import io
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

import fakecam


def record(out, word):
    base, server = fakecam.serve_docs()
    frames = []
    with sync_playwright() as p:
        browser = fakecam.launch(p)
        page = fakecam.open_app(browser, base)
        box = page.locator("main").bounding_box()
        clip = {"x": box["x"], "y": 0, "width": min(box["width"], 1280 - box["x"]), "height": 760}

        def shot(n, gap=120):
            for _ in range(n):
                frames.append(Image.open(io.BytesIO(page.screenshot(clip=clip))).convert("RGB"))
                page.wait_for_timeout(gap)

        shot(4)
        for letter in word:
            page.evaluate(f"window.__show = '{letter}'")
            shot(14)
            page.evaluate("window.__show = null")
            shot(4)
        shot(45)  # hands down: the word, then the sentence, is finished
        print("sentence:", page.input_value("#sentence"))
        browser.close()
    server.shutdown()
    small = [f.resize((800, round(f.height * 800 / f.width)), Image.LANCZOS).quantize(colors=128, method=Image.Quantize.MEDIANCUT) for f in frames]
    durations = [140] * (len(small) - 1) + [2500]
    small[0].save(out, save_all=True, append_images=small[1:], duration=durations, loop=0, optimize=True)
    print(len(frames), "frames ->", out)


if __name__ == "__main__":
    record(sys.argv[1] if len(sys.argv) > 1 else "docs/demo.gif", sys.argv[2] if len(sys.argv) > 2 else "HEY")
