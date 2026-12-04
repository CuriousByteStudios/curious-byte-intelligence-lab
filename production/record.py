"""Capture the Intelligence Lab for the episode (Playwright, local static server, no API key).

  python3 production/record.py --screens      # README / promo screenshots  -> docs/screenshots/
  python3 production/record.py --videos       # 1920x1080 replays per experiment -> production/recordings/ (git-ignored)

Uses recording mode (?record=1&exp=...&autoplay=1) so replays are predictable. Refuses to capture fixture data,
so footage can never show fake answers as real results.
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.pop("OPENAI_API_KEY", None)
import serve  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

SHOTS = [("hero", "/", None), ("jugs", "/?record=1&exp=memorization&task=jug-1-modified", "#jugs"),
         ("bytish", "/?record=1&exp=alien_language", "#bytish"), ("patterns", "/?record=1&exp=patterns&task=p07", "#patterns"),
         ("confidence", "/?record=1&exp=confidence", "#confidence"), ("maze", "/?record=1&exp=maze&task=run3-changing", "#maze"),
         ("results", "/?record=1&exp=results", "#results")]
CLIPS = [("maze-run1", "/?record=1&exp=maze&task=run1-known&mode=ai&autoplay=1"),
         ("maze-run2", "/?record=1&exp=maze&task=run2-unknown&mode=ai&autoplay=1"),
         ("maze-run3", "/?record=1&exp=maze&task=run3-changing&mode=ai&autoplay=1")]


def main():
    summ = json.load(open(os.path.join(ROOT, "public", "data", "summary.json")))
    if summ.get("fixture"):
        raise SystemExit("public/data contains FIXTURE data — refusing to capture.")
    srv = serve.start(8791, False); base = "http://127.0.0.1:8791"
    with sync_playwright() as p:
        b = p.chromium.launch()
        if "--screens" in sys.argv:
            out = os.path.join(ROOT, "docs", "screenshots"); os.makedirs(out, exist_ok=True)
            pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            for name, path, sel in SHOTS:
                pg.goto(base + path); pg.wait_for_function("() => window.LAB && window.LAB.ready"); pg.wait_for_timeout(700)
                (pg.locator(sel) if sel else pg).screenshot(path=os.path.join(out, f"{name}.png"))
                print("shot", name)
        if "--videos" in sys.argv:
            if summ["status"] == "not_evaluated":
                raise SystemExit("No recorded AI results yet — nothing to replay. Run the research engine first.")
            out = os.path.join(HERE, "recordings"); os.makedirs(out, exist_ok=True)
            for name, path in CLIPS:
                ctx = b.new_context(viewport={"width": 1920, "height": 1080}, record_video_dir=out,
                                    record_video_size={"width": 1920, "height": 1080})
                pg = ctx.new_page(); pg.goto(base + path)
                pg.wait_for_function("() => window.LAB.replayDone === true", timeout=180000); pg.wait_for_timeout(1500)
                vid = pg.video.path(); ctx.close()
                os.replace(vid, os.path.join(out, f"{name}.webm")); print("clip", name)
        b.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
