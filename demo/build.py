"""Run python3 demo/build.py to generate a standalone page in build/demo."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
version = next(line.split('"')[1] for line in (root / "pyproject.toml").read_text().splitlines()
               if line.startswith("version = "))
out = root / "build/demo"
out.mkdir(parents=True, exist_ok=True)
client = "\n".join((root / "motionpick" / name).read_text()
                   for name in ("assessment.cjs", "behavior.js", "interaction.js"))
template = (root / "demo/index.html").read_text()
(out / "index.html").write_text(template.replace("{{VERSION}}", version)
                               .replace("/* CLIENT */", client)
                               .replace("<!-- LICENSE -->", "<!--\n" + (root / "LICENSE").read_text() + "-->"))
