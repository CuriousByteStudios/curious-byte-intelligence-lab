"""Public Intelligence Lab acceptance tests (Playwright, local static server).

MANDATORY API-INDEPENDENCE TEST: the site is served from a process with OPENAI_API_KEY removed; a real
browser completes all five challenge modules while every network request is monitored.
Runs twice: against the real public/data (whatever its evaluation status) and against labelled fixtures
(so the AI-replay paths are exercised even before real results exist).

    python3 -m unittest tests.test_site -v          (add CB_CHECK_EXTERNAL=1 to also probe external links)
"""
import json
import os
import re
import sys
import unittest
import urllib.request

os.environ.pop("OPENAI_API_KEY", None)          # the site must work with the key gone
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import serve  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

REPORT = os.path.join(HERE, "results")
# any request URL mentioning these fails; in code we look for integration signatures (the word "OpenAI" in the
# on-page model disclosure is allowed, an endpoint / SDK / key / auth header is not)
FORBIDDEN = re.compile(r"openai|anthropic|chat/completions|/v1/responses|apiKey|api_key", re.I)
INTEGRATION = re.compile(r"api\.openai\.com|from\s+['\"]openai|require\(['\"]openai|new\s+OpenAI|chat/completions|/v1/responses|"
                         r"Authorization|Bearer|apiKey|api_key|OPENAI_API_KEY|sk-[A-Za-z0-9]{8}", re.I)


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert "OPENAI_API_KEY" not in os.environ
        cls.servers = {"real": serve.start(8781, False), "fixture": serve.start(8782, True)}
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()
        os.makedirs(REPORT, exist_ok=True)
        cls.report = {}

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop()
        for s in cls.servers.values():
            s.shutdown()
        with open(os.path.join(REPORT, "site_test_report.json"), "w") as f:
            json.dump(cls.report, f, indent=1)

    # ------------------------------------------------------------------ helpers
    def open(self, which, path="/", viewport=(1440, 900), block=None):
        port = 8781 if which == "real" else 8782
        ctx = self.browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
        pg = ctx.new_page()
        reqs, errors = [], []
        pg.on("request", lambda r: reqs.append(r.url))
        pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
        pg.on("pageerror", lambda e: errors.append(str(e)))
        if block:
            pg.route(f"**/data/{block}", lambda route: route.fulfill(status=404, body="missing"))
        pg.goto(f"http://127.0.0.1:{port}{path}")
        pg.wait_for_function("() => window.LAB && window.LAB.ready", timeout=15000)
        return ctx, pg, reqs, errors

    def data(self, pg, name):
        return pg.evaluate(f"fetch('data/{name}').then(r => r.json())")

    # ------------------------------------------------------------------ the mandatory test
    def complete_all_modules(self, which):
        ctx, pg, reqs, errors = self.open(which)
        log = {}
        # -- no key prompt, no SDK
        self.assertEqual(pg.locator("input[type=password]").count(), 0)
        labels = " ".join(pg.locator("label, input, button").all_inner_texts())
        self.assertNotRegex(labels, re.compile(r"api[\s-]?key", re.I))
        for src in pg.evaluate("[...document.scripts].map(s => s.src)"):
            self.assertRegex(src, r"^http://127\.0\.0\.1:\d+/app\.js$")
        js = pg.evaluate("fetch('app.js').then(r => r.text())")
        code_only = re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S)
        self.assertIsNone(INTEGRATION.search(code_only), "AI/API integration found in app.js code")
        html = pg.content()
        self.assertIsNone(re.search(r"api\.openai\.com|OPENAI_API_KEY|sk-[A-Za-z0-9]{8}", html))

        # -- 1. water jugs: solve the familiar puzzle by hand, call the impossible one, replay solver + AI
        pg.click("#jug-picker .pick >> nth=0")
        for b in ["Fill A", "Pour A → B", "Empty B", "Pour A → B", "Fill A", "Pour A → B"]:
            pg.click(f"#jug-controls button:has-text('{b}')")
        self.assertIn("You did it in 6 steps", pg.inner_text("#jug-you"))
        pg.click("#jug-picker .pick >> nth=1")
        pg.click("text=Fill A"); pg.click("text=Empty A")  # forbidden by the new rule
        self.assertIn("Not allowed", pg.inner_text("#jug-status"))
        pg.click("#jug-impossible")
        self.assertIn("Right", pg.inner_text("#jug-you"))
        pg.click("#jug-picker .pick >> nth=3"); pg.click("#jug-truth")
        pg.wait_for_function("() => document.querySelector('#jug-replay .counter').textContent.startsWith('Solver') || /step [1-9]/.test(document.querySelector('#jug-replay .counter').textContent)", timeout=8000)
        pg.click("#jug-ai")
        log["jugs_ai"] = pg.inner_text("#jug-ai-box")[:80]

        # -- 2. Bytish: answer correctly, decoder animation, AI reveal
        bt = self.data(pg, "alien-language.json")
        pg.click("#bytish-picker .pick >> nth=4")
        pg.fill("#bytish-guess", str(bt["tasks"][4]["expected"]["answer"]))
        pg.click("#bytish-form button")
        self.assertIn("Correct", pg.inner_text("#bytish-you"))
        pg.click("#bytish-decoder")
        pg.wait_for_selector("#bytish-stack p.hand", timeout=15000)
        self.assertIn(f"= {bt['tasks'][4]['expected']['answer']}", pg.inner_text("#bytish-stack"))
        pg.click("#bytish-reveal")
        log["bytish_ai"] = pg.inner_text("#bytish-ai-box")[:80]

        # -- 3. Patterns: paint the right answer cell by cell, submit, reveal expected + AI
        pt = self.data(pg, "patterns.json")
        pg.click("#pat-picker .pick >> nth=6")
        want = pt["tasks"][6]["expected"]["output"]
        for r, row in enumerate(want):
            for c, v in enumerate(row):
                if v:
                    pg.click(f"#pat-palette .swatch >> nth={v}")
                    pg.click(f"#pat-editor .cell[data-r='{r}'][data-c='{c}']")
        pg.click("#pat-submit")
        self.assertIn("Perfect", pg.inner_text("#pat-you"))
        pg.click("#pat-expected"); pg.wait_for_timeout(2600)
        self.assertGreater(pg.locator("#pat-reveal .cell").count(), 0)
        pg.click("#pat-ai")
        log["patterns_ai"] = pg.inner_text("#pat-reveal")[-120:]

        # -- 4. Confidence: make a call, reveal, gauges render
        pg.click("#conf-picker .pick >> nth=2")
        pg.check("input[name=conf-verdict][value=insufficient]")
        pg.click("#conf-reveal")
        self.assertIn("You read it right", pg.inner_text("#conf-you"))
        self.assertGreater(pg.locator("#gauge-ai line").count(), 5)
        log["confidence_ai"] = pg.inner_text("#conf-ai-box")[:80]

        # -- 5. Maze: escape the known world with the keyboard; see the rock fall in the changing world; AI replay
        mz = self.data(pg, "maze.json")
        pg.click("#maze-picker .pick >> nth=0"); pg.click("#maze-tab-play")
        pg.locator("#maze").scroll_into_view_if_needed()
        keys = {"UP": "ArrowUp", "DOWN": "ArrowDown", "LEFT": "ArrowLeft", "RIGHT": "ArrowRight", "INTERACT": " "}
        pg.locator("body").click(position={"x": 5, "y": 5})
        pg.locator("#maze").scroll_into_view_if_needed()
        for a in mz["tasks"][0]["expected"]["shortest_solution"]:
            pg.keyboard.press(keys[a])
        self.assertIn("escaped in 16", pg.inner_text("#maze-thought"))
        pg.click("#maze-picker .pick >> nth=2")
        for b in ["RIGHT", "RIGHT", "INTERACT", "RIGHT", "RIGHT"]:
            pg.click(f".dpad [data-act={b}]")
        self.assertIn("rock fell", pg.inner_text("#maze-log"))
        self.assertGreater(pg.locator("#maze-svg path[fill='#8a8f98']").count(), 0)
        pg.click("#maze-picker .pick >> nth=1"); pg.click("#maze-tab-ai")
        if mz["tasks"][1]["status"] == "evaluated":
            pg.click("#maze-replay button[title=Play]")
            pg.wait_for_function("() => window.LAB.replayDone === true", timeout=60000)
            log["maze_ai"] = pg.inner_text("#maze-replay .counter")
        else:
            self.assertIn("Not Evaluated", pg.inner_text("#maze-replay"))
            log["maze_ai"] = "Not Evaluated"

        # -- scoreboard reflects the visitor's attempts
        self.assertIn("tried", pg.inner_text("#scoreboard"))
        # -- network: only our own static origin, never an AI endpoint
        hosts = {re.sub(r"^https?://([^/]+).*$", r"\1", u) for u in reqs}
        self.assertTrue(all(h.startswith("127.0.0.1") for h in hosts), hosts)
        self.assertFalse([u for u in reqs if FORBIDDEN.search(u)])
        self.assertEqual(errors, [], errors)
        self.report[f"modules_{which}"] = dict(requests=len(reqs), hosts=sorted(hosts), console_errors=errors, ai_views=log,
                                               key_in_env="OPENAI_API_KEY" in os.environ)
        ctx.close()

    def test_api_independence_real_data(self):
        self.complete_all_modules("real")

    def test_api_independence_fixture_data(self):
        self.complete_all_modules("fixture")

    def test_fixture_banner_only_for_fixtures(self):
        for which, visible in (("real", False), ("fixture", True)):
            ctx, pg, *_ = self.open(which)
            self.assertEqual(pg.is_visible("#fixture-banner"), visible, which)
            ctx.close()

    def test_missing_data_handling(self):
        for missing in ("maze.json", "summary.json"):
            ctx, pg, reqs, errors = self.open("real", block=missing)
            if missing == "maze.json":
                self.assertIn("Data unavailable", pg.inner_text("#maze"))
            else:
                self.assertIn("unavailable", pg.inner_text("#model-line"))
            self.assertGreater(pg.locator("#jug-controls button").count(), 0)
            self.assertEqual([e for e in errors if "404" not in e], [])
            ctx.close()
        self.report["missing_data"] = "ok"

    def test_responsive(self):
        out = {}
        for name, vp in (("desktop", (1440, 900)), ("laptop", (1280, 720)), ("tablet", (820, 1180)), ("mobile", (390, 844))):
            ctx, pg, _, errors = self.open("fixture", viewport=vp)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            self.assertLessEqual(sw, vp[0] + 1, f"{name}: horizontal overflow {sw}px")
            os.makedirs(os.path.join(REPORT, "screens"), exist_ok=True)
            pg.screenshot(path=os.path.join(REPORT, "screens", f"{name}.png"))
            out[name] = dict(scrollWidth=sw, errors=errors)
            self.assertEqual(errors, [])
            ctx.close()
        self.report["responsive"] = out

    def test_recording_mode(self):
        ctx, pg, _, errors = self.open("fixture", "/?record=1&exp=maze&task=run3-changing&mode=ai&autoplay=1&speed=4")
        self.assertFalse(pg.is_visible(".site-header"))
        self.assertFalse(pg.is_visible("#jugs"))
        self.assertTrue(pg.is_visible("#maze"))
        pg.wait_for_function("() => window.LAB.replayDone === true", timeout=60000)
        self.assertEqual(errors, [])
        ctx.close()
        self.report["recording_mode"] = "ok"

    def test_links(self):
        ctx, pg, *_ = self.open("real")
        hrefs = pg.evaluate("[...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))")
        internal = [h for h in hrefs if h.startswith("#")]
        for h in internal:
            if h != "#":
                self.assertEqual(pg.locator(h).count(), 1, f"broken anchor {h}")
        external = sorted({h for h in hrefs if h.startswith("http")})
        self.assertFalse([h for h in external if "openai" in h])
        status = {}
        if os.environ.get("CB_CHECK_EXTERNAL"):
            for u in external:
                try:
                    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (link check)"})
                    status[u] = urllib.request.urlopen(req, timeout=15).status
                except Exception as e:  # report, the assertion below decides
                    status[u] = getattr(e, "code", str(e)[:60])
            # medium.com / instagram.com answer automated clients with 403/429 (bot protection), not a broken link
            bot_walled = ("medium.com", "instagram.com")
            bad = {u: s for u, s in status.items() if not (isinstance(s, int) and s < 400)
                   and not (s in (403, 429) and any(b in u for b in bot_walled))}
            self.assertEqual(bad, {}, bad)
        self.report["links"] = dict(internal=len(internal), external=status or external)
        ctx.close()


if __name__ == "__main__":
    unittest.main()
