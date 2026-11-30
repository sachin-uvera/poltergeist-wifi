"""Screenshots of the 3D room for review: desktop and phone, saved to a temp folder.

    uv run --with playwright python apps/grandma-ghost/_3d_shot.py [SITE_URL] [OUT_DIR] [QUERY]
"""
import os
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

SITE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8092").rstrip("/")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else os.path.join(tempfile.gettempdir(), "gg_3d_shots"))
QUERY = sys.argv[3] if len(sys.argv) > 3 else "rec=none"
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as pw:
    b = pw.chromium.launch(channel="msedge", headless=True,
                           args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    for name, vw, vh, mobile in (("desktop", 1280, 760, False), ("phone", 390, 844, True)):
        ctx = b.new_context(viewport={"width": vw, "height": vh}, is_mobile=mobile, has_touch=mobile,
                            device_scale_factor=1)
        p = ctx.new_page()
        p.goto(f"{SITE}/?{QUERY}")
        p.wait_for_function("!document.body.classList.contains('view-3d-pending')", timeout=8000)
        if os.environ.get("SHOT_EVAL"):          # e.g. renderRoom([{x:.5,y:.5}], 'present', [])
            p.evaluate(os.environ["SHOT_EVAL"])
        p.wait_for_timeout(int(os.environ.get("SHOT_WAIT_MS", "2500")))
        p.locator("#room").screenshot(path=str(OUT / f"{name}.png"))
        ctx.close()
    b.close()
print("saved to", OUT)
