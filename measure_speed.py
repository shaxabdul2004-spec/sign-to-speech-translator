"""How fast can words be signed with the app? Saves docs/speed.json.

Run:  .venv\\Scripts\\python.exe measure_speed.py

This measures the app's own speed limit. A fake camera (fakecam.py) shows the sign-guide photos and
switches to the next letter the moment the app has accepted the previous one, so it is a perfect,
instant signer. Real people need extra time to form each hand shape, so they are slower than this.
Each word is timed like typing speed: from the moment its first letter is shown until the app has
finished the word (hands down for 1.5 s), and (letters + 1 space) / 5 = words.

The words only use letters whose photos the model reads correctly. Double letters (WELL) need a
short "hands down" (0.7 s) between the two letters, like in real use.
The hand tracker runs on the computer's processor, so the result depends a little on the computer.
"""
import json
import time

from playwright.sync_api import sync_playwright

import fakecam

WORDS = ["HEY", "BYE", "FEW", "WEB", "LEG", "FLEW", "WELL", "BELL", "YELL", "HELL"]
TYPING_WPM = 36.2  # average phone typing speed, Palin et al. 2019 (MobileHCI), 37,000 volunteers


def sentence(page):
    return page.input_value("#sentence")


def wait_until(page, check, timeout=6.0):
    end = time.perf_counter() + timeout
    while time.perf_counter() < end:
        if check(sentence(page)):
            return True
        page.wait_for_timeout(15)
    return False


def sign_word(page, word):
    start_text = sentence(page)
    start = time.perf_counter()
    typed = ""
    for i, letter in enumerate(word):
        if i and letter == word[i - 1]:  # the same letter twice: lower the hand briefly, like a real user
            page.evaluate("window.__show = null")
            page.wait_for_timeout(700)
        page.evaluate(f"window.__show = '{letter}'")
        typed += letter
        if not wait_until(page, lambda s: s == start_text + typed):
            page.evaluate("window.__show = null")
            return None
    page.evaluate("window.__show = null")
    if not wait_until(page, lambda s: s == start_text + word + " ", timeout=4):
        return None
    return time.perf_counter() - start


def main():
    base, server = fakecam.serve_docs()
    results = []
    with sync_playwright() as p:
        browser = fakecam.launch(p)
        page = fakecam.open_app(browser, base)
        for word in WORDS:
            seconds = sign_word(page, word)
            if seconds is None:
                print(f"{word}: not read correctly, skipped")
            else:
                wpm = (len(word) + 1) / 5 / (seconds / 60)
                results.append({"word": word, "seconds": round(seconds, 2), "wpm": round(wpm, 1)})
                print(f"{word}: {seconds:.2f} s = {wpm:.1f} words per minute")
            page.click("#clearBtn")
            page.wait_for_timeout(300)
        browser.close()
    server.shutdown()
    chars = sum(len(r["word"]) + 1 for r in results)
    secs = sum(r["seconds"] for r in results)
    out = {
        "what": "The app's own speed limit: a fake camera that changes hand shape instantly (measure_speed.py). Real signers are slower.",
        "words": results,
        "wpm": round(chars / 5 / (secs / 60), 1),
        "letters_per_minute": round(sum(len(r["word"]) for r in results) / (secs / 60), 1),
        "settings": {"hold_ms": 500, "finish_word_ms": 1500},
        "typing_reference": {"wpm": TYPING_WPM, "source": "Palin et al. 2019, 'How do people type on mobile devices?', MobileHCI"},
    }
    with open("docs/speed.json", "w") as file:
        json.dump(out, file, indent=1)
    print(f"Speed limit of the app: {out['wpm']} words per minute ({out['letters_per_minute']} letters per minute). "
          f"Phone typing: about {TYPING_WPM}. Saved docs/speed.json")


if __name__ == "__main__":
    main()
