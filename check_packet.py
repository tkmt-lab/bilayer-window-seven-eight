"""Verify MANIFEST.sha256, then regenerate the finite tables and run all bundled readers."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parent

REQUIRED_FILES = {
    ".github/workflows/check.yml",
    ".gitignore",
    ".zenodo.json",
    "AGENTS.md",
    "Apache-2.0.txt",
    "CC-BY-4.0.txt",
    "CHANGELOG.md",
    "CITATION.cff",
    "LICENSE",
    "PROVENANCE.json",
    "README.md",
    "TABLES.md",
    "VERIFICATION-RECORD.md",
    "changes.md",
    "check_packet.py",
    "claims.json",
    "formal/README.md",
    "formal/Window.lean",
    "paper.pdf",
    "paper.tex",
    "replay/appendix7.py",
    "replay/check_index7.py",
    "replay/check_index8.py",
    "replay/check_section.py",
    "replay/controls.py",
    "replay/data/eight-cells.jsonl.gz",
    "replay/data/eight-certificate.json.gz",
    "replay/data/eight-check.json",
    "replay/data/literature.json",
    "replay/data/seven-certificate.json",
    "replay/data/seven-pilot.json.gz",
    "replay/eight.py",
    "replay/orders.py",
    "replay/paths.py",
    "replay/read_endpoint.py",
    "replay/regenerate.py",
    "replay/review.py",
    "replay/run.py",
    "replay/seven.py",
    "replay/tables.json",
    "replay/tables.md",
    "replay/tables.tex",
    "replay/verify.py",
}
EXPECTED_SUMMARY = "PASS: 8 replay steps"


def require(cond, message):
    if not cond:
        raise ValueError(message)


def check_manifest():
    lines = (ROOT / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines()
    require(lines, "MANIFEST.sha256: empty")
    entries = {}
    for line in lines:
        match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
        require(match is not None, f"MANIFEST.sha256: malformed line {line!r}")
        digest, rel = match.groups()
        require(rel not in entries, f"MANIFEST.sha256: duplicate path {rel!r}")
        require(rel in REQUIRED_FILES, f"MANIFEST.sha256: unregistered path {rel!r}")
        entries[rel] = digest
    missing = REQUIRED_FILES - entries.keys()
    require(not missing, f"MANIFEST.sha256: missing {sorted(missing)!r}")
    for rel, expected in sorted(entries.items()):
        actual = sha256((ROOT / rel).read_bytes()).hexdigest()
        require(actual == expected, f"MANIFEST.sha256: SHA-256 mismatch for {rel}")
    return len(entries)


# Only these references belong to each claim. No commands come from the JSON.
WINDOW = "paper.tex#sec:finite-window"
FIRST = WINDOW + " (Theorem, first theorem table, Proof)"
TABLE = "replay/tables.json"
REFERENCES = {
    "C1": ([FIRST], ["replay/data/seven-certificate.json", "replay/data/seven-pilot.json.gz",
                     "replay/seven.py", TABLE, "TABLES.md"]),
    "C2": ([FIRST], ["replay/data/eight-certificate.json.gz", "replay/data/eight-check.json",
                     "replay/data/eight-cells.jsonl.gz", "replay/verify.py", "replay/review.py",
                     "replay/eight.py", TABLE, "TABLES.md"]),
    "C3": ([WINDOW + " (second theorem table)", "paper.tex#sec:certificate-index"],
           [TABLE, "replay/tables.md", "TABLES.md", "replay/check_index7.py", "replay/check_index8.py"]),
    "C4": ([WINDOW + " (second theorem table, last proof paragraph)", "paper.tex#app:eight-endpoint"],
           [TABLE, "replay/read_endpoint.py", "replay/check_section.py"]),
    "C5": ([WINDOW + " (Proof: excluding the complement)", "paper.tex#sec:assembly-limits"],
           [TABLE, "replay/seven.py", "replay/eight.py"]),
    "C6": (["README.md#reproduction", "VERIFICATION-RECORD.md"],
           ["check_packet.py", "replay/run.py", "MANIFEST.sha256"]),
}
COMMANDS = ("python3 -B check_packet.py", "python3 -OB check_packet.py")


def text(value, where):
    require(isinstance(value, str) and value.strip(), f"{where}: expected nonblank string")


def nonempty(value, where):
    require(isinstance(value, list) and value, f"{where}: expected nonempty array")


def strings(values, where):
    nonempty(values, where)
    for i, value in enumerate(values):
        text(value, f"{where}[{i}]")
    require(len(set(values)) == len(values), f"{where}: duplicate entry")


def check_claims():
    # Share the strict JSON reader with the replay after manifest verification.
    from replay.eight import decode_json, fields

    name = "claims.json"
    data = decode_json((ROOT / name).read_bytes(), name)
    prose = ("model", "domain", "formalization")
    lists = ("not_claimed", "remaining_obligations")
    fields(data, (*prose, *lists, "claims"), name)
    for key in prose:
        text(data[key], f"{name}.{key}")
    for key in lists:
        strings(data[key], f"{name}.{key}")
    nonempty(data["claims"], "claims.json.claims")
    seen = set()
    paper = (ROOT / "paper.tex").read_text(encoding="utf-8")
    labels = set(re.findall(r"\\(?:label|LabelNextHeading)\{([^}]+)\}", paper))
    readme = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    heading = "## Reproduction"
    require(heading in readme, "claims.json: README.md missing #reproduction")
    start = readme.index(heading) + 1
    stop = next((i for i in range(start, len(readme)) if readme[i].startswith("## ")), len(readme))
    require(all(cmd in readme[start:stop] for cmd in COMMANDS),
            "claims.json: README.md#reproduction missing commands")
    scalar = ("id", "statement", "assumptions", "conclusion", "evidence_type", "reproduce")
    for i, row in enumerate(data["claims"]):
        where = f"{name}.claims[{i}]"
        fields(row, (*scalar, "locations", "evidence_files"), where)
        for key in scalar:
            text(row[key], f"{where}.{key}")
        cid = row["id"]
        require(cid in REFERENCES, f"{where}.id: unregistered {cid!r}")
        require(cid not in seen, f"{where}.id: duplicate {cid!r}")
        seen.add(cid)
        for key, expected in zip(("locations", "evidence_files"), REFERENCES[cid]):
            ref = f"{where}.{key}"
            strings(row[key], ref)
            actual = set(row[key])
            require(actual == set(expected),
                    f"{ref}: missing {sorted(set(expected)-actual)}, unregistered {sorted(actual-set(expected))}")
            for item in expected:
                path, _, anchor = item.partition("#")
                require((ROOT / path).is_file(), f"{ref}: missing {path}")
                if path == "paper.tex":
                    require(anchor.split()[0] in labels, f"{ref}: missing label {anchor}")
        require(row["reproduce"] == " && ".join(COMMANDS), f"{where}.reproduce: unregistered command")
    missing = REFERENCES.keys() - seen
    require(not missing, f"{name}.claims: missing {sorted(missing)}")


def check_tables_copy():
    require((ROOT / "TABLES.md").read_bytes() == (ROOT / "replay/tables.md").read_bytes(),
            "TABLES.md differs from replay/tables.md")


def check_replay():
    python = [sys.executable, "-B", *(["-O"] * sys.flags.optimize)]
    result = subprocess.run([*python, str(ROOT / "replay/run.py")], cwd=ROOT,
                            text=True, capture_output=True)
    sys.stdout.write(result.stdout)
    if result.returncode != 0:
        detail = [line for line in result.stderr.replace(str(ROOT) + "/", "").splitlines() if line.strip()]
        raise ValueError("replay/run.py failed: " + ("\n".join(detail) or "no diagnostic"))
    lines = result.stdout.strip().splitlines()
    require(lines and lines[-1] == EXPECTED_SUMMARY, f"unexpected replay summary: {lines[-1:]!r}")


def check():
    count = check_manifest()
    check_claims()
    check_tables_copy()
    check_replay()
    print(f"PASS: manifest ({count} files), tables, theorem table 2, certificate indexes and readers matched")


if __name__ == "__main__":
    try:
        check()
    except (OSError, ValueError, TypeError) as exc:
        print(f"REJECT {exc}", file=sys.stderr)
        sys.exit(1)
