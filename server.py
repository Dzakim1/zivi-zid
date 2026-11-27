"""Static server for the Zivi zid test, plus PUT /save/<name> to store the compiled .mind file."""
import http.server, os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8862


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_PUT(self):
        if not self.path.startswith("/save/"):
            self.send_error(404); return
        name = os.path.basename(self.path[len("/save/"):])
        if not (name.endswith(".mind") or name == "placement.json"):
            self.send_error(400); return
        data = self.rfile.read(int(self.headers["Content-Length"]))
        with open(os.path.join(ROOT, name), "wb") as f:
            f.write(data)
        self.send_response(200); self.end_headers(); self.wfile.write(b"ok")


http.server.ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
