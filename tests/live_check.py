"""Post-deploy check of the live Render site, with no API key anywhere:
   env -u OPENAI_API_KEY python3 tests/live_check.py https://<your-site>.onrender.com
Passes only if the page loads real (non-fixture) results, every request stays on the site's own origin,
the CSP header is served, and there are no console errors."""
import os, sys
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

os.environ.pop("OPENAI_API_KEY", None)
url = sys.argv[1].rstrip("/") + "/"
origin = urlparse(url).netloc
bad, errors = [], []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.on("request", lambda r: urlparse(r.url).netloc != origin and not r.url.startswith("data:") and bad.append(r.url))
    pg.on("console", lambda m: m.type == "error" and errors.append(m.text))
    resp = pg.goto(url)
    csp = resp.headers.get("content-security-policy", "")
    pg.wait_for_function("() => window.LAB && window.LAB.ready", timeout=30000)
    summ = pg.evaluate("fetch('data/summary.json').then(r => r.json())")
    for exp in ["memorization", "alien_language", "patterns", "confidence", "maze"]:
        pg.goto(f"{url}?record=1&exp={exp}"); pg.wait_for_function("() => window.LAB.ready")
    b.close()
checks = {
    "status 200": resp.status == 200,
    "CSP connect-src 'self' header": "connect-src 'self'" in csp,
    "real evaluated data (not fixture)": summ.get("status") == "evaluated" and not summ.get("fixture"),
    "no third-party requests": not bad,
    "no console errors": not errors,
}
for k, v in checks.items(): print(("PASS " if v else "FAIL ") + k)
if bad: print("  third-party:", bad[:5])
if errors: print("  console:", errors[:5])
sys.exit(0 if all(checks.values()) else 1)
