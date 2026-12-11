"""Run a local-only interactive demo with python -m motionpick.demo."""
import base64
import secrets
import tempfile
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from . import MotionPick


class Handler(BaseHTTPRequestHandler):
    def page(self, body, cookie=None):
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", f"session={cookie}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(('<meta name="viewport" content="width=device-width,initial-scale=1">'
                          '<title>MotionPick demo</title><main>' + body + '</main>').encode())

    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        session = secrets.token_urlsafe(24)
        challenge = self.server.captcha.issue(session)
        image = base64.b64encode(challenge.gif).decode()
        buttons = " ".join(f'<button name="choice" value="{i}">{i}</button>' for i in range(1, 7))
        self.page(f'<h1>Follow the circled dot</h1><p>Which number does it land on? '
                  f'The animation repeats.</p><img alt="Six moving dots" src="data:image/gif;base64,{image}">'
                  f'<form method="post"><input type="hidden" name="id" value="{challenge.id}">'
                  f'{buttons}</form>', session)

    def do_POST(self):
        if self.path != "/":
            return self.send_error(404)
        size = self.headers.get("Content-Length", "")
        if not size.isdecimal() or len(size) > 4 or int(size) > 512:
            return self.send_error(400)
        data = parse_qs(self.rfile.read(int(size)).decode("ascii", "replace"))
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        choice = data.get("choice", [""])[0]
        success = ("session" in cookies and self.server.captcha.verify(
            cookies["session"].value, data.get("id", [""])[0],
            int(choice) if choice in list("123456") else 0))
        self.page(("<p>Passed.</p>" if success else "<p>Challenge failed or expired.</p>")
                  + '<a href="/">Try a new challenge</a>')


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 8080), Handler) as server:
        server.captcha = MotionPick(Path(directory) / "demo.sqlite")
        print("Open http://127.0.0.1:8080", flush=True)
        server.serve_forever()
