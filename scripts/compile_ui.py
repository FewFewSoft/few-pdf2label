"""Compile Qt Designer forms from the locked development environment."""

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UI_DIR = ROOT / "app" / "ui"
GENERATED_DIR = UI_DIR / "generated"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check generated files without writing them.")
    args = parser.parse_args()
    forms = sorted(UI_DIR.glob("*.ui"))
    if not args.check:
        GENERATED_DIR.mkdir(exist_ok=True)

    expected: set[str] = set()
    stale: list[str] = []
    for form in forms:
        result = subprocess.run(
            ["pyside6-uic", "--no-autoconnection", form.relative_to(ROOT).as_posix()],
            cwd=ROOT,
            check=True,
            stdout=subprocess.PIPE,
            encoding="utf-8",
        )
        output = GENERATED_DIR / f"ui_{form.stem}.py"
        expected.add(output.name)
        # Text-mode subprocess output uses LF on every platform.
        generated = result.stdout.encode("utf-8")
        if not args.check:
            output.write_bytes(generated)
        elif not output.is_file() or output.read_bytes() != generated:
            stale.append(output.name)

    if args.check:
        orphaned = sorted(path.name for path in GENERATED_DIR.glob("ui_*.py") if path.name not in expected)
        if stale:
            print("Regenerate: " + ", ".join(stale))
        if orphaned:
            print("Remove obsolete generated files: " + ", ".join(orphaned))
        return int(bool(stale or orphaned))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
