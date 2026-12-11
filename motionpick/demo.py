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


FORM = ('<form method="post" data-motionpick><label>Optional typing sample '
        '<input type="text" data-motionpick-rhythm autocomplete="off"></label> '
        '<button>Submit</button></form><script defer src="/interaction.js"></script>')


class Handler(BaseHTTPRequestHandler):
    def page(self, body, cookie=None, status=HTTPStatus.OK, retry_after=None):
        self.send_response(status)
        if retry_after:
            self.send_header("Retry-After", str(retry_after))
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if cookie:
            self.send_header("Set-Cookie", f"session={cookie}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(('<meta name="viewport" content="width=device-width,initial-scale=1">'
                          '<title>MotionPick demo</title><main>' + body + '</main>').encode())

    def do_GET(self):
        if self.path == "/interaction.js":
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.end_headers()
            self.wfile.write(Path(__file__).with_name("interaction.js").read_bytes())
            return
        if self.path != "/":
            return self.send_error(404)
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        session = None if "session" in cookies else secrets.token_urlsafe(24)
        self.page("<h1>MotionPick demo</h1>" + FORM, session)

    def challenge_page(self, challenge):
        image = base64.b64encode(challenge.gif).decode()
        buttons = " ".join(f'<button name="choice" value="{i}">{i}</button>' for i in range(1, 7))
        self.page(f'<h1>Follow the circled dot</h1><p>Which number does it land on? '
                  f'The animation repeats.</p><img alt="Six moving dots" src="data:image/gif;base64,{image}">'
                  f'<form method="post"><input type="hidden" name="id" value="{challenge.id}">'
                  f'{buttons}</form>')

    def do_POST(self):
        if self.path != "/":
            return self.send_error(404)
        size = self.headers.get("Content-Length", "")
        if not size.isdecimal() or len(size) > 4 or int(size) > 512:
            return self.send_error(400)
        data = parse_qs(self.rfile.read(int(size)).decode("ascii", "replace"))
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        choice = data.get("choice", [""])[0]
        if "session" not in cookies or not cookies["session"].value:
            return self.send_error(400, "Open the form first")
        result = self.server.captcha.submit(
            cookies["session"].value, data.get("id", [None])[0],
            int(choice) if choice in list("123456") else None,
            rate_key=self.client_address[0], interaction=data.get("motionpick_interaction", [None])[0])
        if result.status == "challenge":
            return self.challenge_page(result.challenge)
        if result.status == "rate_limited":
            return self.page(f'<p>Too many attempts. Try again in {result.retry_after} seconds.</p>'
                             '<a href="/">Back to form</a>', status=429, retry_after=result.retry_after)
        self.page("<p>Submission accepted.</p>" + FORM)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 8080), Handler) as server:
        server.captcha = MotionPick(Path(directory) / "demo.sqlite")
        print("Open http://127.0.0.1:8080", flush=True)
        server.serve_forever()
