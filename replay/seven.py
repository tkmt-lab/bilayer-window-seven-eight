"""Reconstruct the seven-point table from the two certificates in the gate report."""
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
import gzip
import json
import re
import sys

from paths import HERE, DATA
ROOT = HERE.parent
STURM = Path("replay")
PILOT = Path("replay/data")
from orders import canonical, decode


def check(ok, where):
    if not ok:
        raise ValueError(f"seven-point mismatch at {where}")


def complete_layers(code):
    """Decode an ordinal sum of antichains and verify every predecessor set."""
    pred = decode(7, int(code, 16))
    used = 0
    sizes = []
    while used != (1 << len(pred)) - 1:
        layer = [i for i, p in enumerate(pred) if p == used and not used & (1 << i)]
        check(layer, f"non-complete layer in relation {code}, below-mask {used:x}")
        sizes.append(len(layer))
        used |= sum(1 << i for i in layer)
    return sizes


def build():
    # The two raw-byte digests below are the accepted stored bytes (see PROVENANCE.json).
    source_paths = (PILOT / "seven-certificate.json", PILOT / "seven-pilot.json.gz")
    source_hashes = (
        "e919988dc57474ccfb40d96826fd8088b06cb0309a314bb61a37b777e0182b86",
        "32d5d70e05f93d9da809a1fe99155db3c0a4e650a010a058b8e9d8f245dc6ef2",
    )
    inputs = {}
    orders_path = STURM / "orders.py"
    inputs[str(orders_path)] = sha256((ROOT / orders_path).read_bytes()).hexdigest()
    data = []
    for path, expected in zip(source_paths, source_hashes, strict=True):
        raw = (ROOT / path).read_bytes()
        actual = sha256(raw).hexdigest()
        check(actual == expected, f"{path}: expected {expected}, got {actual}")
        inputs[str(path)] = actual
        data.append(json.loads(gzip.decompress(raw) if path.suffix == ".gz" else raw))
    cert, pilot = data
    check(cert["n"] == pilot["n"] == 7, "n")
    rows, groups = cert["statistics"], pilot["groups"]
    by_profile = {tuple(r["I"]): i for i, r in enumerate(rows)}
    check(len(rows) == len(by_profile) == len(groups) and
          by_profile.keys() == {tuple(g["I"]) for g in groups}, "profile partition")

    # Index both encodings by their order-oriented canonical class. A dual may differ.
    pilot_rows = []
    rep_index = {}
    for g in groups:
        i = by_profile[tuple(g["I"])]
        pilot_rows.append(i)
        row = rows[i]
        check(row["D"] == (g["D"] or [0]), f"statistics[{i}].D")
        converted = {}
        for pilot_code, sizes in g["reps"]:
            sturm_code = format(canonical(bytes.fromhex(pilot_code)), "x")
            check(sturm_code not in rep_index, f"duplicate representative {sturm_code}")
            converted[sturm_code] = (i, pilot_code, sizes)
            rep_index[sturm_code] = converted[sturm_code]
        actual = row["relations"]
        check(len(actual) == len(converted) and set(actual) == converted.keys(),
              f"statistics[{i}].relations: count {len(actual)}/{len(converted)}, "
              f"symmetric difference {sorted(set(actual) ^ converted.keys())[:2]}")

    def rep(code):
        i, pilot_code, expected_layers = rep_index[code]
        layers = complete_layers(code)
        check(layers == expected_layers, f"pilot layer annotation for {code}")
        return dict(code=code, layers=layers, row=i, pilot_code=pilot_code, I=rows[i]["I"])

    # Align the separate root catalogues by exact factors and overlapping boxes.
    last = Fraction(0)
    for k, ((lo, hi, f, _), (j, u, v)) in enumerate(zip(cert["roots"], pilot["roots"], strict=True)):
        lo, hi, u, v = map(Fraction, (lo, hi, u, v))
        check(last < min(lo, u) and max(lo, u) <= min(hi, v) and max(hi, v) < 1
              and cert["factors"][f] == pilot["factors"][j], f"roots[{k}]")
        last = max(hi, v)

    regions = []
    for cell, state in enumerate(pilot["strata"]):
        signs = [row["signs"][cell] for row in rows]
        if "beat" in state:
            check(signs[pilot_rows[state["beat"]]] == "-", f"strata[{cell}].beat")
            continue
        expected = sorted(pilot_rows[g] for g in state["ties"])
        zeros = [i for i, s in enumerate(signs) if s == "0"]
        check("-" not in signs and expected == zeros, f"strata[{cell}].ties")
        reps = [rep(c) for i in zeros for c in rows[i]["relations"]]
        regions.append(dict(cell=cell, zero_rows=zeros, reps=sorted(reps, key=lambda r: r["layers"])))

    check(len(regions) == 3, "component strata")
    left, interior, right = [r["cell"] for r in regions]
    check(left % 2 == 1 and [left + 1, left + 2] == [interior, right] and
          pilot["components"] == [[left, right]], "single closed component")
    for role, region in zip(("left", "interior", "right"), regions, strict=True):
        region["region"] = role
    check([[r["cell"], r["cell"], sorted(p["code"] for p in r["reps"])] for r in regions]
          == cert["minimal"], "minimal (cell ranges and full representative sets)")

    # Match the left/right radical identities by polynomial AND side of its axis.
    boundaries = []
    for side, cell, polynomial, small_root, tex in (
        ("left", left, [1, -8, 10], True, r"\frac{4-\sqrt{6}}{10}"),
        ("right", right, [1, -10, 15], False, r"\frac{5+\sqrt{10}}{15}"),
    ):
        k = (cell - 1) // 2
        lo, hi, f, _ = cert["roots"][k]
        factor = cert["factors"][f]
        check(factor == polynomial, f"{side} factor {factor}")
        axis = Fraction(-factor[1], 2 * factor[2])
        check(Fraction(hi) < axis if small_root else axis < Fraction(lo), f"{side} branch")
        boundaries.append(dict(side=side, root=k, factor_id=f, factor=factor,
                               lo=lo, hi=hi, tex=tex))

    # The summary and the Sturm certificate sometimes select different witnesses.
    # Check each independently against every sign in its stated part of (0,1].
    cells = len(pilot["strata"])
    witnesses = []
    for (domain, start, end, layers), (a, b, certificate_code) in zip((
        ("0<e<L", 0, left - 1, [2, 3, 2]),
        ("U<e<1", right + 1, cells - 2, [2, 4, 1]),
        ("e=1", cells - 1, cells - 1, [3, 2, 2]),
    ), cert["outside"], strict=True):
        check((a, b) == (start, end), f"outside[{domain}] coverage")
        matches = [c for c, (_, _, name) in rep_index.items() if name == layers]
        check(len(matches) == 1, f"{domain} witness layers {layers}")
        witness = rep(matches[0])
        for selected in (witness["code"], certificate_code):
            row = rows[rep_index[selected][0]]
            check(row["signs"][start:end + 1] == "-" * (end - start + 1),
                  f"{domain} {selected} negative cells {start}..{end}")
        row = rows[witness["row"]]
        witness.update(domain=domain, coeff=row["D"], cells=[start, end],
                       sturm_witness=rep(certificate_code))
        witnesses.append(witness)

    # At e=1 the upper exterior witness ties the baseline, so compare a new row.
    check(sum(witnesses[1]["coeff"]) == 0, "right witness at e=1")
    target = cells - 1
    value = min(sum(r["D"]) for r in rows)
    winners = [rep(code) for row in rows if sum(row["D"]) == value for code in row["relations"]]
    pilot_one = {code for j in pilot["one_min"] for code, _ in groups[j]["reps"]}
    check(value == sum(witnesses[-1]["coeff"]) < 0 and
          {w["pilot_code"] for w in winners} == pilot_one, f"minimum at cell {target}")
    baseline = cert["n"] - 2 * (cert["n"] ** 2 // 4)
    return dict(n=cert["n"], counts=dict(classes=len(rep_index), statistics=len(rows),
                                         roots=len(cert["roots"]), cells=cells),
                regions=regions, boundaries=boundaries, witnesses=witnesses, inputs=inputs,
                epsilon_one=dict(minima=winners, B=baseline + 2 * value, baseline_B=baseline))
