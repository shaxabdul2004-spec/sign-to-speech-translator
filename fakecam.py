"""Drive the real web app in a browser with a fake camera, for the demo GIF, the speed test and the tests.

The fake camera shows the sign-guide photos (docs/signs/<letter>.png) on a plain background.
window.__show = "H" shows the H photo; window.__show = null shows no hand.
Needs: pip install playwright  (and Microsoft Edge, or `playwright install chromium`).
"""
import functools
import http.server
import os
import threading

DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs")

FAKE_CAMERA = """
(() => {
  const c = document.createElement('canvas'); c.width = 640; c.height = 480;
  const g = c.getContext('2d');
  const imgs = {};
  for (const L of 'ABCDEFGHIKLMNOPQRSTUVWXY') { const i = new Image(); i.src = 'signs/' + L + '.png'; imgs[L] = i; }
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


def serve_docs():
    """Serve docs/ on a free local port. Returns (base_url, server); call server.shutdown() when done."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=DOCS))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_address[1]}/", server


def launch(playwright):
    """Microsoft Edge if it is installed (Windows), else Playwright's own Chromium (CI)."""
    try:
        if os.environ.get("TEST_BROWSER") == "chromium":  # to try what GitHub Actions uses
            raise RuntimeError
        return playwright.chromium.launch(channel="msedge", headless=True)
    except Exception:  # no Edge (e.g. on GitHub Actions): Chromium with software graphics for the hand tracker
        return playwright.chromium.launch(headless=True, args=["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])


def open_app(browser, base_url, lang="en", viewport=(1280, 760)):
    """Open the app with the fake camera, press Start camera, and wait until the AI has loaded."""
    page = browser.new_page(viewport={"width": viewport[0], "height": viewport[1]}, device_scale_factor=1)
    page.add_init_script(f"localStorage.setItem('lang', '{lang}');" + FAKE_CAMERA)
    page.goto(base_url + "index.html?theme=dark")
    page.click("#startBtn")
    page.wait_for_function("document.documentElement.dataset.ai === 'ready'", timeout=90000)
    page.wait_for_timeout(800)  # first camera frames
    return page
