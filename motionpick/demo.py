"""Run a local-only interactive demo with python -m motionpick.demo."""
import base64
import json
import os
import secrets
import tempfile
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from . import MotionPick
from .interaction import signal_results


ENCODER_DIR = Path(os.environ.get("MOTIONPICK_ENCODER_DIR", Path.home() / "Library/Caches/motionpick/use-lite-v1"))
ENCODER_FILES = {"tf.min.js", "use.min.js", "model.json", "vocab.json",
                 *(f"group1-shard{index}of7" for index in range(1, 8))}
SEMANTIC_SCRIPTS = ('<script defer src="/encoder/tf.min.js"></script><script defer src="/encoder/use.min.js"></script>'
                    '<script defer src="/semantic.js"></script>') if all((ENCODER_DIR / f).is_file() for f in ENCODER_FILES) else ""

FORM = ('<form method="post" data-motionpick data-motionpick-repeat><label>Test message '
        '<input type="text" data-motionpick-rhythm data-repeat-message maxlength="512" autocomplete="off"></label><input type="hidden" name="repeat_matches"> '
        '<input type="hidden" name="semantic_matches"><button>Submit</button> <span data-semantic-status role="status"></span></form><script defer src="/interaction.js"></script><script defer src="/repetition.js"></script>'
        '<p>Use four or more distinct words. Submit similar messages three times in one minute to test the hold rule.</p>') + SEMANTIC_SCRIPTS


AGENT_PAGE = """<h1>Agent route</h1>
<p>Declare agent use to receive a JSON receipt. <a href="/api/agent">API details</a></p>
<button id="send">Submit as an agent</button><pre id="receipt" aria-live="polite"></pre>
<a href="/">Open normal form</a>
<script>
document.querySelector("#send").onclick = async function () {
  this.disabled = true;
  const output = document.querySelector("#receipt");
  try {
    const response = await fetch("/api/agent", {method:"POST",
      headers:{"Content-Type":"application/json"}, body:JSON.stringify({client:"agent"})});
    const receipt = await response.json();
    output.textContent = JSON.stringify(receipt, null, 2);
    if (receipt.decision) sessionStorage.setItem("motionpick.previous", JSON.stringify([
      receipt.route, receipt.client, receipt.decision, receipt.reason,
      "Not collected", "Not collected", "Not collected", "Not evaluated", "Not evaluated", "Not evaluated"]));
  } catch { output.textContent = "Request failed."; }
  finally { this.disabled = false; }
};
</script>"""


def diagnostics(result, interaction, matches=None, semantic=None):
    signals = signal_results(interaction)
    rows = [("Route", "Normal form"), ("Client", "Unknown"), ("Decision", result.status), ("Reason", result.reason)]
    for name, key in (("Click timing", "clicks"), ("Mouse movement", "moves"), ("Typing rhythm", "keys")):
        rows.append((name, signals.get(key, "Unavailable")))
    shadow = "Would challenge" if signals.get("keys") == "Flagged" else "Would pass"
    rows.append(("Typing alone (comparison only)", shadow))
    for label, count_text in (("Repeated messages", matches), ("Similar meaning", semantic)):
        verdict = "Not evaluated"
        if count_text and count_text.isascii() and count_text.isdecimal() and len(count_text) <= 2:
            count = int(count_text)
            if count <= 32:
                action = "Would hold" if count >= 2 else "Would pass"
                verdict = f"{action} ({count} earlier similar)"
        rows.append((f"{label} (comparison only)", verdict))
    # Only fixed labels and server-generated categories are rendered or retained.
    table = "".join(f"<tr><th scope=row>{label}</th><td>{value}</td></tr>" for label, value in rows)
    return ('<table id="results"><caption>Submission comparison</caption>'
            '<thead><tr><th>Measure</th><th>Latest</th></tr></thead>'
            f'<tbody>{table}</tbody></table>'
            """<script>
            try {
              const table = document.querySelector("#results");
              const rows = Array.from(table.tBodies[0].rows);
              const current = rows.map(row => row.cells[1].textContent);
              const key = "motionpick.previous";
              const previous = JSON.parse(sessionStorage.getItem(key));
              if (Array.isArray(previous) && previous.length === rows.length) {
                const heading = document.createElement("th");
                heading.textContent = "Previous";
                table.tHead.rows[0].append(heading);
                rows.forEach((row, i) => row.insertCell().textContent = previous[i]);
              }
              sessionStorage.setItem(key, JSON.stringify(current));
            } catch {}
            </script>""")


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
                          '<title>MotionPick demo</title><style>body{font:1rem/1.5 system-ui;margin:2rem} th,td{padding:.25rem .6rem;text-align:left}table{margin:1rem 0}</style><main>' + body + '</main>').encode())

    def json_response(self, payload, status=200, retry_after=0):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        if retry_after:
            self.send_header("Retry-After", str(retry_after))
        self.end_headers()
        self.wfile.write(json.dumps(payload).encode())

    def do_GET(self):
        if self.path == "/reaction":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; form-action 'none'; connect-src 'none'")
            self.end_headers()
            self.wfile.write(Path(__file__).with_name("reaction.html").read_bytes())
            return
        if self.path == "/reaction-model.js":
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"const reactionModel = " + Path(__file__).with_name("reaction-xgb.json").read_bytes() + b";")
            return
        if self.path.startswith("/encoder/"):
            name = self.path[len("/encoder/"):]
            if name not in ENCODER_FILES or not (ENCODER_DIR / name).is_file():
                return self.send_error(404)
            asset = (ENCODER_DIR / name).read_bytes()
            self.send_response(200)
            mime = {".js": "text/javascript", ".json": "application/json"}
            self.send_header("Content-Type", mime.get(Path(name).suffix, "application/octet-stream"))
            self.send_header("Content-Length", str(len(asset)))
            self.send_header("Cache-Control", "private, max-age=86400")
            self.end_headers()
            self.wfile.write(asset)
            return
        if self.path == "/api/agent":
            return self.json_response({"method": "POST", "path": "/api/agent",
                                       "content_type": "application/json", "body": {"client": "agent"},
                                       "scope": "demo agent receipt", "limit": self.server.captcha.max_attempts,
                                       "window_seconds": self.server.captcha.window})
        if self.path == "/agent":
            return self.page(AGENT_PAGE)
        if self.path in ("/interaction.js", "/repetition.js", "/semantic.js", "/reaction.js"):
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.end_headers()
            self.wfile.write(Path(__file__).with_name(self.path[1:]).read_bytes())
            return
        if self.path != "/":
            return self.send_error(404)
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        session = None if "session" in cookies else secrets.token_urlsafe(24)
        self.page('<h1>MotionPick demo</h1>' + FORM + '<p><a href="/agent">Agent route</a> · <a href="/reaction">Correction task</a></p>', session)

    def challenge_page(self, challenge, report):
        image = base64.b64encode(challenge.gif).decode()
        buttons = " ".join(f'<button name="choice" value="{i}">{i}</button>' for i in range(1, 7))
        self.page(f'<h1>Follow the circled dot</h1><p>Which number does it land on? '
                  f'The animation repeats.</p><img alt="Six moving dots" src="data:image/gif;base64,{image}">'
                  f'<form method="post"><input type="hidden" name="id" value="{challenge.id}">'
                  f'{buttons}</form>' + report)

    def do_POST(self):
        if self.path not in ("/", "/api/agent"):
            return self.send_error(404)
        size = self.headers.get("Content-Length", "")
        if not size.isdecimal() or len(size) > 4 or int(size) > 512:
            return self.send_error(400)
        body = self.rfile.read(int(size))
        if self.path == "/api/agent":
            if self.headers.get_content_type() != "application/json":
                return self.json_response({"error": "Expected application/json"}, 415)
            try:
                payload = json.loads(body)
            except (ValueError, UnicodeError, RecursionError):
                payload = None
            if payload != {"client": "agent"}:
                return self.json_response({"error": "Expected the documented agent declaration"}, 400)
            result = self.server.captcha.submit_agent(self.client_address[0])
            return self.json_response({"route": "Agent API", "client": "Self-declared agent",
                                       "decision": result.status, "reason": result.reason},
                                      429 if result.retry_after else 200, result.retry_after)
        data = parse_qs(body.decode("ascii", "replace"))
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        choice = data.get("choice", [""])[0]
        if "session" not in cookies or not cookies["session"].value:
            return self.send_error(400, "Open the form first")
        interaction = data.get("motionpick_interaction", [None])[0]
        result = self.server.captcha.submit(
            cookies["session"].value, data.get("id", [None])[0],
            int(choice) if choice in list("123456") else None,
            rate_key=self.client_address[0], interaction=interaction)
        report = diagnostics(result, interaction, data.get("repeat_matches", [None])[0],
                             data.get("semantic_matches", [None])[0])
        if result.status == "challenge":
            return self.challenge_page(result.challenge, report)
        if result.status == "rate_limited":
            return self.page(f'<p>Too many attempts. Try again in {result.retry_after} seconds.</p>'
                             '<a href="/">Back to form</a>' + report, status=429, retry_after=result.retry_after)
        self.page("<p>Submission accepted.</p>" + report + FORM)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory, ThreadingHTTPServer(("127.0.0.1", 8080), Handler) as server:
        server.captcha = MotionPick(Path(directory) / "demo.sqlite")
        print("Open http://127.0.0.1:8080", flush=True)
        server.serve_forever()
