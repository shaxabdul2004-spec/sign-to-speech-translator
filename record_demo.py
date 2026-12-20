"""Record a demo GIF of the app: a fake camera shows the sign-guide photos (e.g. H, E, Y) and screenshots become a GIF.

Usage: serve docs/ first (cd docs; python -m http.server 8765), then: python record_demo.py demo.gif HEY
Needs: pip install playwright pillow, and Microsoft Edge installed.
"""
import io, sys, time
from PIL import Image
from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8765/index.html?theme=dark"
OUT = sys.argv[1]
FAKE_CAM = """
(() => {
  const c = document.createElement('canvas'); c.width = 640; c.height = 480;
  const g = c.getContext('2d');
  const imgs = {};
  for (const L of 'HEYLBW') { const i = new Image(); i.src = 'signs/' + L + '.png'; imgs[L] = i; }
  window.__show = null;
  function draw() {
    const grad = g.createLinearGradient(0, 0, 0, 480); grad.addColorStop(0, '#c9c3b8'); grad.addColorStop(1, '#a9a39a');
    g.fillStyle = grad; g.fillRect(0, 0, 640, 480);
    const i = imgs[window.__show];
    if (i && i.complete) { const h = 380, w = i.width * h / i.height; g.drawImage(i, 320 - w / 2, 60, w, h); }
    requestAnimationFrame(draw);
  }
  draw();
  navigator.mediaDevices.getUserMedia = async () => c.captureStream(25);
  navigator.mediaDevices.enumerateDevices = async () => [{ kind: 'videoinput', deviceId: 'demo', label: 'Demo camera', groupId: '' }];
})();
"""
frames = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    page = b.new_page(viewport={"width": 1280, "height": 760}, device_scale_factor=1)
    page.add_init_script("localStorage.setItem('lang','en');" + FAKE_CAM)
    page.goto(URL)
    page.wait_for_timeout(1500)
    page.click("text=Start camera")
    page.wait_for_function("document.getElementById('status') && !/loading|Loading/.test(document.body.innerText.slice(0, 4000)) || true")
    page.wait_for_timeout(12000)  # model download
    clip = None
    def shot(n=1, gap=120):
        for _ in range(n):
            png = page.screenshot(clip=clip)
            frames.append(Image.open(io.BytesIO(png)).convert("RGB"))
            page.wait_for_timeout(gap)
    box = page.locator("main").bounding_box() or {"x": 220, "y": 0, "width": 1060, "height": 760}
    clip = {"x": box["x"], "y": 0, "width": min(box["width"], 1280 - box["x"]), "height": 760}
    shot(4)
    for L in sys.argv[2]:
        page.evaluate(f"window.__show = '{L}'")
        shot(14)
        page.evaluate("window.__show = null")
        shot(4)
    shot(45)   # hands down: word complete, then sentence complete
    print("sentence:", page.input_value("#sentence"))
    b.close()
frames[0].save(OUT, save_all=True, append_images=frames[1:], duration=140, loop=0, optimize=True)
print(len(frames), "frames ->", OUT)
