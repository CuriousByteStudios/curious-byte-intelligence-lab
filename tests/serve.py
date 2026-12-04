"""Serve the static site for tests. --fixtures overlays tests/fixtures/data at /data (dev only; never deployed).
The process environment is scrubbed of OPENAI_API_KEY before serving."""
import functools, http.server, os, sys, threading
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.pop("OPENAI_API_KEY", None)

class H(http.server.SimpleHTTPRequestHandler):
    fixtures = False
    def translate_path(self, path):
        p = path.split("?")[0]
        if self.fixtures and p.startswith("/data/"):
            return os.path.join(ROOT, "tests", "fixtures", "data", p[6:])
        return os.path.join(ROOT, "public", p.lstrip("/"))
    def log_message(self, *a): pass

def start(port=8765, fixtures=False):
    cls = type("Hx", (H,), {"fixtures": fixtures})
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), cls)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    start(port, "--fixtures" in sys.argv); print(f"http://127.0.0.1:{port}"); threading.Event().wait()
