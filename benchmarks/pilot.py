"""Generate a paired local pilot or score a participant's exported answers."""
import argparse
import base64
import json
import secrets
import statistics
from pathlib import Path

from motionpick.animation import render


def create(folder, count, easy=False):
    if not 1 <= count <= 100:
        raise ValueError("Choose between 1 and 100 trials")
    folder.mkdir(parents=True, exist_ok=False)
    batch = secrets.token_hex(8)
    answers, clips = [], []
    for _ in range(count):
        gif, answer = render(easy=easy)
        clips.append("data:image/gif;base64," + base64.b64encode(gif).decode())
        answers.append(answer)
    template = Path(__file__).with_name("pilot.html").read_text()
    (folder / "start.html").write_text(template.replace("__CLIPS__", json.dumps(clips))
                                     .replace("__BATCH__", batch))
    (folder / "key.json").write_text(json.dumps(dict(batch=batch, answers=answers)))
    print(folder / "start.html")


def score(folder, export):
    key = json.loads((folder / "key.json").read_text())
    run = json.loads(export.read_text())
    answers = key["answers"]
    rows = run["trials"]
    if run["batch"] != key["batch"] or len(rows) > len(answers):
        raise ValueError("Export does not match the puzzle batch")
    answered = [(i, r) for i, r in enumerate(rows) if r["choice"] is not None]
    correct = sum(r["choice"] == answers[i] for i, r in answered)
    times = [r["seconds"] for _, r in answered if r["seconds"] is not None]
    print(json.dumps(dict(planned=len(answers), started=len(rows), answered=len(answered),
                          correct=correct, abandoned=len(rows)-len(answered),
                          unstarted=len(answers)-len(rows),
                          median_answer_seconds=statistics.median(times) if times else None),
                     indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    gen = modes.add_parser("create")
    gen.add_argument("folder", type=Path)
    gen.add_argument("--count", type=int, default=5)
    gen.add_argument("--easy", action="store_true")
    report = modes.add_parser("score")
    report.add_argument("folder", type=Path)
    report.add_argument("export", type=Path)
    args = cli.parse_args()
    if args.mode == "create":
        create(args.folder, args.count, args.easy)
    else:
        score(args.folder, args.export)
