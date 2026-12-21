"""Regenerate the finite tables from the bundled certificates and run every reader.

Ported from the accepted replay driver. The interpreter flags of this process
(-B, and -O when given) are passed to every child, and each child must exit 0.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PYTHON = [sys.executable, "-B", *(["-O"] * sys.flags.optimize)]

# Each entry gets a fresh interpreter so that module names resolve as in the
# original command-line entries.
CHECKS = (
    ("regenerate.py", "check"),
    ("regenerate.py", "attack"),
    ("check_section.py",),
    ("appendix7.py",),
    ("read_endpoint.py", "witness"),
    ("read_endpoint.py", "actions"),
    ("check_index7.py",),
    ("check_index8.py",),
)


def main():
    for script, *args in CHECKS:
        print(f"\n$ replay/{script}", *args, flush=True)
        result = subprocess.run([*PYTHON, str(HERE / script), *args], cwd=HERE)
        if result.returncode != 0:
            raise ValueError(f"replay/{script} {' '.join(args)} exited with {result.returncode}")
    print(f"\nPASS: {len(CHECKS)} replay steps", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"REJECT {error}", file=sys.stderr)
        sys.exit(1)
