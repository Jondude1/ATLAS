"""Makes the hologram turntable sheet by driving the Gemini website, signed in as Jon.

His Gemini Pro subscription has no API, so this uses the website through a headless Chromium that keeps its own signed-in
profile. One prompt makes ONE image: a 5x3 contact sheet of the same object turning through a full 360 degrees, which the
phones cut into 15 frames and play as an animated hologram.

One-time setup on the hub (Nexus):
    (Arch/Omarchy)  sudo pacman -S chromium            # skip if Chromium or Chrome is already installed
                    python -m venv ~/.atlas/venv && ~/.atlas/venv/bin/pip install playwright
                    (no `playwright install` needed: it drives the system browser)
    python gemini_holo.py login      # opens a real browser window: sign in to Google/Gemini, then close it

Needs a Gemini web UI in English; Google changes that page now and then, so on any failure a screenshot and the page text
are saved to ~/.atlas/gemini-debug/ to make the selectors easy to fix.
"""
import asyncio
import base64
import os
import re
import sys
import time
from pathlib import Path

COLS, ROWS = 5, 3
HOME = Path(os.environ.get("ATLAS_HOME", "~/.atlas")).expanduser()
PROFILE = Path(os.environ.get("GEMINI_PROFILE", str(HOME / "gemini-profile"))).expanduser()
CACHE = HOME / "holograms"
DEBUG = HOME / "gemini-debug"
GEMINI_URL = "https://gemini.google.com/app"


BROWSER_ARGS = ["--password-store=basic", "--disable-blink-features=AutomationControlled"]


def system_browser():
    """The browser installed on the hub. The same one must be used to sign in and to run, or the saved login won't open."""
    import shutil
    for x in (os.environ.get("GEMINI_BROWSER"), "chromium", "google-chrome-stable", "google-chrome", "chromium-browser", "brave"):
        if x and shutil.which(x):
            return shutil.which(x)
    return None


class NotSignedIn(Exception):
    pass


class GeminiFailed(Exception):
    pass


def slug(subject: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", subject.lower()).strip("-")
    return s[:60] or "hologram"


def prompt_for(subject: str) -> str:
    n = COLS * ROWS
    step = 360 // n if 360 % n == 0 else round(360 / n, 1)
    return (
        f"Generate one single image, no text of any kind: a {COLS} columns by {ROWS} rows turnaround contact sheet of {subject}, "
        f"drawn as a glowing cyan and white holographic projection of light on a pure solid black (#000000) background. "
        f"The SAME object appears in all {n} cells, identical in size and style, centred in its cell, seen from the same slightly "
        f"raised camera angle, rotated about its vertical axis in even {step} degree steps from 0 to {360 - step} degrees, reading "
        f"left to right then top to bottom, so the {n} cells make one smooth full 360 degree turn. "
        f"All cells exactly equal in size, no borders, no gaps, no grid lines, no captions, nothing outside the cells."
    )


def cached(subject: str):
    p = CACHE / f"{slug(subject)}.png"
    return p if p.exists() and p.stat().st_size > 10_000 else None


async def _debug(page, why: str):
    try:
        DEBUG.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d-%H%M%S")
        await page.screenshot(path=str(DEBUG / f"{stamp}.png"))
        (DEBUG / f"{stamp}.txt").write_text(why + "\n\n" + (await page.inner_text("body"))[:4000])
    except Exception:
        pass


# Gemini's page changes; try several selectors for each thing.
INPUTS = ["div.ql-editor[contenteditable='true']", "rich-textarea div[contenteditable='true']", "div[role='textbox']"]
IMAGES = ["generated-image img", "single-image img", "img.image.loaded", "model-response img[src*='googleusercontent']",
          "message-content img[src*='googleusercontent']", "message-content img[src^='blob:']"]


async def generate_sheet(subject: str, timeout_s: int = 300) -> Path:
    """Returns the path of the sheet PNG (cached by subject). Raises NotSignedIn or GeminiFailed."""
    hit = cached(subject)
    if hit:
        return hit
    from playwright.async_api import async_playwright  # imported late so the hub runs without it
    CACHE.mkdir(parents=True, exist_ok=True)
    PROFILE.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as pw:
        exe = system_browser()
        ctx = await pw.chromium.launch_persistent_context(
            str(PROFILE), headless=True, viewport={"width": 1400, "height": 1000}, executable_path=exe,
            args=BROWSER_ARGS, ignore_default_args=["--enable-automation"])
        try:
            page = ctx.pages[0] if ctx.pages else await ctx.new_page()
            await page.goto(GEMINI_URL, wait_until="domcontentloaded", timeout=45_000)
            box = None
            for _ in range(20):
                if "accounts.google.com" in page.url:
                    raise NotSignedIn("Gemini needs signing in once: run `python gemini_holo.py login` on the hub.")
                for sel in INPUTS:
                    loc = page.locator(sel).first
                    if await loc.count():
                        box = loc
                        break
                if box:
                    break
                await asyncio.sleep(1)
            if not box:
                await _debug(page, "no prompt box found")
                raise NotSignedIn("Couldn't find Gemini's prompt box (not signed in, or the page changed).")
            before = sum([await page.locator(s).count() for s in IMAGES])
            await box.click()
            await page.keyboard.insert_text(prompt_for(subject))
            await page.keyboard.press("Enter")
            deadline = time.time() + timeout_s
            src = None
            while time.time() < deadline:
                await asyncio.sleep(3)
                for sel in IMAGES:
                    loc = page.locator(sel)
                    n = await loc.count()
                    if n and sum([await page.locator(s).count() for s in IMAGES]) > before:
                        cand = await loc.last.get_attribute("src")
                        if cand and (cand.startswith("blob:") or "googleusercontent" in cand):
                            src = cand
                            break
                if src:
                    break
            if not src:
                await _debug(page, "no image appeared")
                raise GeminiFailed("Gemini didn't produce an image in time.")
            await asyncio.sleep(3)  # let it finish loading at full size
            if "googleusercontent" in src:
                src = re.sub(r"=s\d+.*$", "", src) + "=s2048"
            b64 = await page.evaluate(
                """async (u) => { const r = await fetch(u); const b = await r.blob();
                   return await new Promise(res => { const f = new FileReader(); f.onload = () => res(f.result.split(',')[1]); f.readAsDataURL(b); }); }""",
                src)
            data = base64.b64decode(b64)
            if len(data) < 10_000:
                await _debug(page, "image too small")
                raise GeminiFailed("Gemini's image came back empty.")
            out = CACHE / f"{slug(subject)}.png"
            out.write_bytes(data)
            return out
        finally:
            await ctx.close()


def login():
    """Opens the same profile in a normal Chrome window so Jon can sign in once (Google blocks sign-in inside automation)."""
    import subprocess
    PROFILE.mkdir(parents=True, exist_ok=True)
    exe = system_browser()
    if not exe:
        sys.exit("Install Chromium first: sudo pacman -S chromium")
    print("Sign in to Gemini in the window that opens, then close it.")
    subprocess.call([exe, f"--user-data-dir={PROFILE}", *BROWSER_ARGS[:1], GEMINI_URL])


if __name__ == "__main__":
    if sys.argv[1:] == ["login"]:
        login()
    elif len(sys.argv) > 2 and sys.argv[1] == "make":
        print(asyncio.run(generate_sheet(" ".join(sys.argv[2:]))))
    else:
        print(__doc__)
