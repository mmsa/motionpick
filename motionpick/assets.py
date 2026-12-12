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


if __name__ == "__main__":
    main()
