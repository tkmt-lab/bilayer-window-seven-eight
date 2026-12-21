"""Project the checked n=8 production certificate onto the paper tables."""
import gzip
import json
import re
from fractions import Fraction
from hashlib import sha256
from runpy import run_path

if __package__:
    from .paths import HERE, DATA
else:
    from paths import HERE, DATA

ROOT = HERE.parent
REVIEW = HERE
STOCK = HERE
RETURN = DATA


def match(label, actual, expected):
    if actual != expected:
        raise ValueError(f"{label}: got {actual!r}, expected {expected!r}")


def decode_json(raw, name):
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"duplicate key {key!r}")
            obj[key] = value
        return obj

    def invalid(token):
        raise ValueError(f"invalid number {token}")

    try:
        return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)
    except (ValueError, RecursionError) as exc:
        raise ValueError(f"{name}: {exc}") from exc


def fields(obj, expected, where):
    if not isinstance(obj, dict) or not obj:
        raise ValueError(f"{where}: expected nonempty object")
    missing = sorted(set(expected) - obj.keys())
    extra = sorted(obj.keys() - set(expected))
    if missing or extra:
        raise ValueError(f"{where}: missing {missing}, unregistered {extra}")


def digest(value, where):
    if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
        raise ValueError(f"{where}: expected SHA-256 hex digest")


def check_record(path, evidence_hash, verifier_hash):
    name = path.relative_to(ROOT).as_posix()
    record = decode_json(path.read_bytes(), name)
    source = dict(status="PASS", row="r082-eight", unit="u001", execution_errors=0,
                  evidence_sha256=evidence_hash, verify_sha256=verifier_hash)
    counts = ("classes", "natural_labelings", "profiles", "roots", "strata")
    fields(record, (*source, *counts, "components"), name)
    for key, value in source.items():
        where = f"{name}.{key}"
        if key.endswith("_sha256"):
            digest(record[key], where)
        if type(record[key]) is not type(value) or record[key] != value:
            raise ValueError(f"{where}: expected {type(value).__name__} {value!r}, got {record[key]!r}")
    for key in counts:
        if type(record[key]) is not int or record[key] <= 0:
            raise ValueError(f"{name}.{key}: expected positive integer")
    parts = record["components"]
    if not isinstance(parts, list) or len(parts) != 1:
        raise ValueError(f"{name}.components: expected one interval")
    pair = parts[0]
    if (not isinstance(pair, list) or len(pair) != 2 or
            any(type(x) is not int for x in pair) or not 0 <= pair[0] <= pair[1] < record["strata"]):
        raise ValueError(f"{name}.components[0]: expected ordered integer cell indices in range")
    return record


def build():
    certificate = RETURN / "eight-certificate.json.gz"
    cells = RETURN / "eight-cells.jsonl.gz"
    files = [certificate, cells, RETURN / "eight-check.json", STOCK / "verify.py", REVIEW / "review.py"]
    hashes = {p: sha256(p.read_bytes()).hexdigest() for p in files}
    path = RETURN / "eight-check.json"
    check = check_record(path, hashes[certificate], hashes[STOCK / "verify.py"])
    cert = decode_json(gzip.decompress(certificate.read_bytes()), certificate.name)
    verify = run_path(str(STOCK / "verify.py"))
    stats = verify["audit"](cert, 8)
    for field, value in stats.items():
        match(f"{path.name}.{field}", check[field], value)

    groups = cert["groups"]
    replay = run_path(str(REVIEW / "review.py"))
    with gzip.open(cells, "rt") as accepted:
        for record, line in zip(replay["cell_records"](cert), accepted, strict=True):
            where = f"{cells.name} cell {record['cell']}"
            stored = decode_json(line, where)
            fields(stored, record, where)
            for key, value in record.items():
                if type(stored[key]) is not type(value):
                    raise ValueError(f"{where}.{key}: expected {type(value).__name__}")
                match(f"{where}.{key}", stored[key], value)

    (left, right), = stats["components"]
    match("n=8 single interior cell", right - left, 2)
    regions = []
    for cell, region, label in zip(range(left, right + 1), ("left", "interior", "right"), ("L", "(L,R)", "R")):
        reps = [dict(row=i, code=code, layers=layers)
                for i in cert["strata"][cell]["ties"] for code, layers in groups[i]["reps"]]
        regions.append(dict(region=region, cell=cell, reps=reps))

    boundaries = []
    for cell, side, sign in ((left, "left", "-"), (right, "right", "+")):
        match(f"{side} is a root cell", cell % 2, 1)
        root = (cell - 1) // 2
        factor_id, lo, hi = cert["roots"][root]
        factor = cert["factors"][factor_id]
        match(f"n=8 root {root} defining polynomial", factor, [1, -10, 15])
        vertex = Fraction(-factor[1], 2 * factor[2])
        if side == "left":
            match(f"n=8 root {root} below vertex", Fraction(hi) < vertex, True)
        else:
            match(f"n=8 root {root} above vertex", Fraction(lo) > vertex, True)
        tex = rf"(5{sign}\sqrt{{10}})/15"
        boundaries.append(dict(side=side, root=root, factor_id=factor_id, factor=factor,
                               lo=lo, hi=hi, tex=tex))

    # The witness has exact difference -4(1-e)^2 h. The quadratic opens up,
    # so its sign is positive on both exterior pieces determined by its roots.
    witness, = (rep for rep in regions[0]["reps"] if rep["layers"] == [2, 4, 2])
    coeff = groups[witness["row"]]["D"]
    match("n=8 exterior witness polynomial", coeff, verify["multiply"]([-4, 8, -4], boundaries[0]["factor"]))
    minima = [sum(group["D"]) for group in groups]
    smallest = min(minima)
    one_reps = [dict(row=i, code=code, layers=layers)
                for i, value in enumerate(minima) if value == smallest
                for code, layers in groups[i]["reps"]]
    one, = one_reps
    b_ref = 8 - 2 * (8 * 8 // 4)
    b_one = b_ref + 2 * smallest
    match("n=8 accepted e=1 labels", one["layers"], [3, 2, 3])
    match("n=8 accepted B_1 at e=1", b_one, -34)
    return dict(n=8, counts=dict(classes=stats["classes"], statistics=stats["profiles"],
                                 roots=stats["roots"], cells=stats["strata"]),
                regions=regions, boundaries=boundaries,
                witnesses=[dict(domain="0<e<L, R<e<1", **witness, coeff=coeff),
                           dict(domain="e=1", **one, coeff=groups[one["row"]]["D"],
                                B1=b_one, B1_reference=b_ref)],
                inputs={p.relative_to(ROOT).as_posix(): digest for p, digest in hashes.items()})
