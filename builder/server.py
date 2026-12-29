"""The local web server."""
import json
import secrets
import shutil
import time
import webbrowser
import urllib.error
import urllib.parse
import urllib.request
from http.server import ThreadingHTTPServer
from http.server import BaseHTTPRequestHandler
from .actions import action, extension
from .config import HITS, HOSTS, LOCK, PORT, ROOT, STATIC
from .store import info, token
from .versions import loader_versions


class App(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, code=200, kind="application/json"):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def recent(self):
        while HITS and HITS[0] < time.time() - 60:
            HITS.popleft()
        return len(HITS)

    def modrinth(self, path):
        req = urllib.request.Request("https://api.modrinth.com/v2/" + path,
                                     headers={"User-Agent": "modpack-builder/2.0 (personal use)"})
        for attempt in range(3):
            HITS.append(time.time())
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    return self.reply(r.read())
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt == 2:
                    return self.reply({"error": f"Modrinth returned {e.code}"}, e.code)
                time.sleep(int(e.headers.get("X-Ratelimit-Reset", 10)) + 1)

    def do_GET(self):
        if self.headers.get("Host") not in HOSTS:
            return self.reply({}, 403)
        try:
            names = sorted(p.parent.name for p in ROOT.glob("*/pack.toml"))
            if self.path == "/":
                self.reply((STATIC / "index.html").read_bytes(), kind="text/html; charset=utf-8")
            elif self.path in ("/app.js", "/style.css"):
                kind = "text/javascript" if self.path.endswith(".js") else "text/css"
                self.reply((STATIC / self.path[1:]).read_bytes(), kind=kind + "; charset=utf-8")
            elif self.path == "/packs":
                self.reply({"packs": [info(ROOT / n) for n in names]})
            elif self.path.startswith("/pack/"):
                name = urllib.request.unquote(self.path[6:])
                self.reply(info(ROOT / name) if name in names else {"mods": []})
            elif self.path.startswith("/loaders?"):
                q = dict(urllib.parse.parse_qsl(self.path[9:]))
                self.reply(loader_versions(q.get("loader"), q.get("mc", "")))
            elif self.path == "/token":
                self.reply({"token": token()})
            elif self.path == "/rate":
                self.reply({"n": self.recent()})
            elif self.path.startswith("/api/"):
                self.modrinth(self.path[5:])
            else:
                self.reply({}, 404)
        except Exception as e:
            self.reply({"error": str(e)}, 500)

    def do_POST(self):
        if self.headers.get("Host") not in HOSTS or self.headers.get("Content-Type") != "application/json":
            return self.reply({}, 403)
        try:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/ext":
                if not secrets.compare_digest(self.headers.get("X-Token", "").encode(), token().encode()):
                    return self.reply({"error": "Wrong pairing code."}, 403)
                return self.reply(extension(data))
            with LOCK:
                self.reply({"msg": action(data)})
        except Exception as e:
            self.reply({"error": str(e)}, 500)


def main():
    if not shutil.which("packwiz"):
        raise SystemExit("packwiz was not found on your PATH.")
    server = ThreadingHTTPServer(("127.0.0.1", PORT), App)
    print(f"Open http://127.0.0.1:{PORT} (Ctrl+C to stop)")
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    server.serve_forever()
