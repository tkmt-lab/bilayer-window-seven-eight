"""Locations inside the release package."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
PAPER = HERE.parent / "paper.tex"


def fragment(name):
    """Return the text between the paper.tex markers of one source fragment."""
    text = PAPER.read_text(encoding="utf-8")
    begin, end = f"% BEGIN FRAGMENT {name}\n", f"% END FRAGMENT {name}\n"
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError(f"paper.tex: fragment {name} must occur exactly once")
    body = text.split(begin, 1)[1].split(end, 1)[0]
    if not body.strip():
        raise ValueError(f"paper.tex: fragment {name} is empty")
    return body
