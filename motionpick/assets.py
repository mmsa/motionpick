"""Install MotionPick's existing-form collector into an application's static directory."""
import argparse
from importlib.resources import files
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    target = args.directory / "motionpick-correction.js"
    target.write_bytes(files("motionpick").joinpath("correction.js").read_bytes())
    print(target)
    target = args.directory / "motionpick-assess.js"
    package = files("motionpick")
    target.write_bytes(b"(() => {\n" + package.joinpath("assessment.cjs").read_bytes()
                       + package.joinpath("behavior.js").read_bytes()
                       + package.joinpath("interaction.js").read_bytes() + b"\n})();\n")
    print(target)


if __name__ == "__main__":
    main()
