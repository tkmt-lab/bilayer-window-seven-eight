"""Trace the eight printed theorem rows through both finite tables and C8."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import gzip
import json
import re

from paths import HERE, DATA, fragment
ROOT = HERE.parent
STOCK = HERE
CERT = DATA / "eight-certificate.json.gz"
TABLE = HERE
REGIONS = {
    "left": ("L_n", "e=L_8"),
    "interior": ("(L_n,U_n)", "L_8<e<U_8"),
    "right": ("U_n", "e=U_8"),
    "endpoint": ("1", "e=1"),
}
SHAPE = r"\([\d,]+\)"
REP = r"\{([0-9a-f]{16})\}\{(" + SHAPE + r")\}"


def match(where, actual, expected):
    if actual != expected:
        raise ValueError(f"{where}: got {actual!r}, expected {expected!r}")


def shape(sizes):
    return "(" + ",".join(map(str, sizes)) + ")"


def theorem_rows():
    text = fragment("proof.tex")
    section = text.split(r"\label{sec:finite-window}")[1]
    table = section.split(r"\begin{tabular}")[2].split(r"\end{tabular}")[0]
    n = cell = parameter = None
    for line in table.splitlines():
        if "&" not in line or "$n$" in line:
            continue
        size, new_cell, new_parameter, entries = (field.strip() for field in line.split("&"))
        if size:
            n = int(size)
        if new_cell:
            cell = int(new_cell)
        if new_parameter:
            parameter = new_parameter.strip("$")
        if n == 8:
            row, tuples = entries.strip(" $\\").split(r"\!:\,")
            yield cell, parameter, int(row), re.findall(SHAPE, tuples)


def index_rows():
    for line in fragment("eight-index.tex").splitlines():
        if not re.match(r"\s*\d+\s*&", line):
            continue
        cell, parameter, row, entry = (field.strip() for field in line.split("&"))
        entry = entry.removesuffix(r"\\").rstrip()
        pattern = r"\\EightIndexRep" + REP + r"|\\EightIndexPair" + REP + REP
        if not re.fullmatch(pattern, entry):
            raise ValueError(f"unrecognized index entry: {entry}")
        yield int(cell), parameter.strip("$"), int(row), re.findall(REP, entry)


def md_rows(text, title):
    section = text.split("## " + title + "\n")[1].split("\n## ")[0]
    return [tuple(s.strip().strip("$`") for s in line.strip("|").split("|"))
            for line in section.splitlines() if line.startswith("| 8 |")]


def window_signs(cert, case, verifier):
    """The accepted consecutive events delimit the open gap; test its sample exactly."""
    numerator = verifier["numerator"]
    bounds = {}
    for boundary in case["boundaries"]:
        j = boundary["root"]
        fid, lo, hi = cert["roots"][j]
        factor = cert["factors"][fid]
        match(f"root {j}", (fid, lo, hi, factor),
              (boundary["factor_id"], boundary["lo"], boundary["hi"], boundary["factor"]))
        match(f"root {j} quadratic", factor, [1, -10, 15])
        a, b = Fraction(lo), Fraction(hi)
        if not (a < b and numerator(factor, a) * numerator(factor, b) < 0):
            raise ValueError(f"invalid isolator for root {j}")
        bounds[boundary["side"]] = (2*j + 1, a, b, factor)
    left, _, left_hi, _ = bounds["left"]
    right, right_lo, _, _ = bounds["right"]
    match("consecutive root cells", right, left + 2)
    if not left_hi < Fraction(1, 3) < right_lo:
        raise ValueError("quadratic vertex is outside the open gap")
    for region in case["regions"]:
        side, cell = region["region"], region["cell"]
        expected_cell = left + 1 if side == "interior" else bounds[side][0]
        match(f"{side} cell", cell, expected_cell)
        zeros = []
        for i, group in enumerate(cert["groups"]):
            d = group["D"]
            if side == "interior":
                value = numerator(d, Fraction(1, 3))
            else:
                _, a, b, factor = bounds[side]
                rem = verifier["remainder"](d, factor)
                # The remainder has degree at most one; equal strict signs suffice.
                value = numerator(rem, a)
                if rem and value * numerator(rem, b) <= 0:
                    raise ValueError(f"unresolved boundary sign at {cell}, row {i}")
            if value < 0:
                raise ValueError(f"negative D at {cell}, row {i}")
            if value == 0:
                zeros.append(i)
        match(f"zero rows at {cell}", zeros, cert["strata"][cell]["ties"])
        print(f"cell {cell}: {len(cert['groups']) - len(zeros)} positive, zeros {zeros}")


def decoded_reps(groups, row, verifier):
    reps = []
    for code, annotation in groups[row]["reps"]:
        intervals, layers, _, _ = verifier["audit_order"](code, 8)
        match(f"predecessor masks in row {row}: {code}", (intervals, layers),
              (groups[row]["I"], annotation))
        reps.append((code, shape(layers) if layers else None))
    return reps


def main():
    case, = [item for item in json.loads((TABLE / "tables.json").read_bytes())["cases"]
             if item["n"] == 8]
    verify_path = STOCK / "verify.py"
    for path in (CERT, verify_path):
        name = path.relative_to(ROOT).as_posix()
        match(name, sha256(path.read_bytes()).hexdigest(), case["inputs"][name])
    with gzip.open(CERT, "rt") as stream:
        cert = json.load(stream)
    verifier = run_path(str(verify_path))
    groups = cert["groups"]
    counts = case["counts"]
    match("sizes", (len(groups), sum(len(g["reps"]) for g in groups), len(cert["strata"])),
          (counts["statistics"], counts["classes"], counts["cells"]))
    window_signs(cert, case, verifier)
    md = (TABLE / "tables.md").read_text()
    expected_md = []
    proof = []
    index = []

    def record(cell, side, row, reps):
        # The theorem orders the tuples bottom-to-top lexicographically within a row.
        reps = sorted(reps, key=lambda rep: rep[1])
        parameter, index_parameter = REGIONS[side]
        proof.append((cell, parameter, row, [layers for _, layers in reps]))
        index.append((cell, index_parameter, row, reps))

    for region in case["regions"]:
        cell, side = region["cell"], region["region"]
        expanded = []
        for row in cert["strata"][cell]["ties"]:
            reps = decoded_reps(groups, row, verifier)
            record(cell, side, row, reps)
            for code, layers in reps:
                expanded.append((row, code, layers))
                expected_md.append(("8", side, str(cell), str(row), layers, code))
        observed = [(rep["row"], rep["code"], shape(rep["layers"])) for rep in region["reps"]]
        match(f"regions at {cell}", Counter(expanded), Counter(observed))
    match("All minimizing order types", Counter(md_rows(md, "All minimizing order types")),
          Counter(expected_md))

    cell = 2 * len(cert["roots"]) + 1
    beat = cert["strata"][cell]["beat"]
    values = [sum(group["D"]) for group in groups]
    least = min(values)
    winners = [i for i, value in enumerate(values) if value == least]
    match("one_min", winners, cert["one_min"])
    winner, = winners
    reps = decoded_reps(groups, winner, verifier)
    record(cell, "endpoint", winner, reps)
    (code, layers), = reps
    b_ref = 8 - 2 * 16
    b_min = b_ref + 2 * least
    witness, = [w for w in case["witnesses"] if w["domain"] == "e=1"]
    match("witnesses[e=1]", (witness["row"], witness["code"], shape(witness["layers"]),
                             witness["coeff"], witness["B1"], witness["B1_reference"]),
          (winner, code, layers, groups[winner]["D"], b_min, b_ref))
    md_one = [line for line in md_rows(md, "Strict witnesses outside the window") if line[1] == "e=1"]
    match("Markdown e=1 row and polynomial", md_one,
          [("8", "e=1", layers, str(winner), r"-54e^{2}+54e-5")])
    match("e=1 coefficients in ascending order", groups[winner]["D"], [-5, 54, -54])
    match("theorem rows", list(theorem_rows()), proof)
    match("index rows", list(index_rows()), index)
    print(f"{len(index)} printed rows, {sum(len(row[3]) for row in index)} directed occurrences")
    print(f"{len(groups)} coefficient sums, minimum {least}, rows {winners}, reps {reps}")

    beat_reps = decoded_reps(groups, beat, verifier)
    appendix = fragment("appendix.tex")
    appendix = appendix.split(r"\label{app:eight-endpoint}")[1]
    mask_table = re.findall(r"\\texttt\{([0-9a-f]{16})\} & \$\(([\d,]+)\)\$", appendix)
    match("appendix witness codes and decimal masks", mask_table,
          [(c, ",".join(map(str, bytes.fromhex(c)))) for c, _ in beat_reps])
    beat_action = 4 * (b_ref + 2 * values[beat])
    match("Attack: selected versus minimizing (row, D, A)",
          ((beat, values[beat], beat_action), (winner, least, 4*b_min)),
          ((1274, -1, -104), (1552, -5, -136)))
    print(f"Attack at {cell}: beat row {beat}, A1={beat_action}, reps {beat_reps}")
    print(f"minimum A1={4*b_min}, difference {beat_action - 4*b_min}")


if __name__ == "__main__":
    main()
