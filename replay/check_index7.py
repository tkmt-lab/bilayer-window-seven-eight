"""Replay the eight printed seven-point entries."""
import json
import re
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from paths import HERE, DATA, fragment
TABLE = HERE
from check_section import check_coefficients
from appendix7 import check, exact_sign, peel, seven
from regenerate import layers, poly


def same(actual, expected, name):
    """Compare multisets, retaining losses, additions, and multiplicities."""
    got, want = Counter(actual), Counter(expected)
    if got != want:
        raise ValueError(f"{name}: missing={list((want-got).elements())}, "
                         f"extra={list((got-want).elements())}")


def json_reps(records):
    return [(rep["row"], tuple(rep["layers"]), rep["code"]) for rep in records]


def certificate_reps(rows, ids):
    found = []
    for i in ids:
        for code in rows[i]["relations"]:
            masks = seven.decode(7, int(code, 16))
            sizes = tuple(map(len, peel(masks)))
            found.append((i, sizes, code))
    return found


def theorem_rows():
    text = fragment("proof.tex")
    block = text.split("Minimizing rows and all their layer tuples", 1)[1]
    block = block.split(r"\end{tabular}", 1)[0]
    n = cell = location = None
    entries = []
    for line in block.splitlines():
        if "&" not in line:
            continue
        size, c, e, body = (piece.strip() for piece in line.split("&"))
        if size:
            n, cell, location = int(size), int(c), e
        else:
            check(c == e == "", f"continuation {line}")
        if n == 7:
            match = re.fullmatch(r"\$(\d+)\\!:\\,(\([\d,]+\)(?:,\([\d,]+\))*)\$ \\\\", body)
            check(match, f"theorem row {line}")
            tuples = re.findall(r"\(([\d,]+)\)", match[2])
            entries.append((cell, location, int(match[1]),
                            tuple(sorted(tuple(map(int, t.split(","))) for t in tuples))))
    return entries


def index_rows():
    text = fragment("seven-index.tex")
    table = text.split(r"\begin{tabular}", 1)[1].split(r"\end{tabular}", 1)[0]
    body = table.split(r"\hline", 1)[1]
    entries = []
    for line in body.split(r"\\"):
        if not line.strip():
            continue
        cell, parameter, row, token, pairs = (s.strip() for s in line.split("&"))
        sign = re.fullmatch(r"\\texttt\{([0+-])\}", token)
        check(sign, f"index sign {token}")
        reps = []
        for pair in re.split(r"(?<=\$),\s*(?=\$)", pairs):
            match = re.fullmatch(r"\$\(([\d,]+)\)\\mapsto\\texttt\{([a-f0-9]+)\}\$", pair)
            check(match, f"index tuple/code {pair}")
            reps.append((tuple(map(int, match[1].split(","))), match[2]))
        entries.append((int(cell), parameter, int(row), sign[1], tuple(sorted(reps))))
    return entries


def markdown_rows(heading):
    text = (TABLE / "tables.md").read_text()
    part = text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
    return [tuple(s.strip() for s in line.strip("|").split("|"))
            for line in part.splitlines() if line.startswith("| 7 |")]


def boundary_cells(case, cert):
    """Keep the lower/upper assignment when joining the isolated roots."""
    markdown = []
    cells = []
    for side, coeff in (("left", [1, -8, 10]), ("right", [1, -10, 15])):
        bound, = (record for record in case["boundaries"] if record["side"] == side)
        root = bound["root"]
        lo, hi, factor, _ = cert["roots"][root]
        check([lo, hi, factor] == [bound["lo"], bound["hi"], bound["factor_id"]]
              and coeff == bound["factor"] == cert["factors"][factor], f"{side} root")
        axis = Fraction(-coeff[1], 2 * coeff[2])
        check(Fraction(hi) < axis if side == "left" else Fraction(lo) > axis,
              f"{side} quadratic branch")
        markdown.append(("7", side, str(root), str(factor), f"${poly(coeff)}$",
                         f"$({lo},{hi})$"))
        cells.append(2 * root + 1)
    same(markdown_rows("Boundary roots"), markdown, "tables.md boundary roots")
    return cells


def main():
    case, = (c for c in json.loads((TABLE / "tables.json").read_bytes())["cases"] if c["n"] == 7)
    cert = json.loads((DATA / "seven-certificate.json").read_bytes())
    rows = cert["statistics"]
    check_coefficients(rows, 7)
    all_codes = [c for row in rows for c in row["relations"]]
    check(len(set(all_codes)) == len(all_codes) == case["counts"]["classes"], "classes")
    check(len(rows) == case["counts"]["statistics"], "statistics")
    left, right = boundary_cells(case, cert)
    top = 2*len(cert["roots"])+1
    cells = (left, left+1, right, top)
    check(right == left+2 and top+1 == case["counts"]["cells"], "root/cell indexing")
    check(all(len(r["signs"]) == top+1 for r in rows), "sign word length")
    nonnegative = [c for c in range(top+1) if all(r["signs"][c] != "-" for r in rows)]
    check(nonnegative == list(cells[:3]), "window")
    regions = {r["cell"]: r for r in case["regions"]}
    same((r["cell"] for r in case["regions"]), cells[:3], "regions")
    check(Fraction(cert["roots"][left//2][1]) < Fraction(1, 3)
          < Fraction(cert["roots"][right//2][0]), "interior sample")
    one = case["epsilon_one"]
    values = [sum(row["D"]) for row in rows]
    least = min(values)
    baseline = 7-2*(7**2//4)
    check((one["baseline_B"], one["B"]) == (baseline, baseline+2*least), "B at 1")

    quantifier = {left: "$e=L_7$", left+1: r"every $e\in(L_7,U_7)$",
                  right: "$e=U_7$", top: "$e=1$"}
    index = []
    proof = []
    md = []
    endpoint = []
    for cell, role, location in zip(cells, ("left", "interior", "right", "domain endpoint"),
                                    ("$L_n$", "$(L_n,U_n)$", "$U_n$", "$1$"), strict=True):
        signs = [r["signs"][cell] for r in rows]
        if cell in (left, right):
            lo, hi, f, _ = cert["roots"][(cell-1)//2]
            actual = [exact_sign(r["D"], cert["factors"][f], Fraction(lo), Fraction(hi))
                      for r in rows]
        else:
            sample = Fraction(1, 3) if cell != top else 1
            at_sample = [sum(d*sample**j for j, d in enumerate(r["D"])) for r in rows]
            actual = ["+" if v > 0 else "-" if v < 0 else "0" for v in at_sample]
        check(actual == signs, f"signs[{cell}] from D")

        if cell == top:
            ids = [i for i, v in enumerate(values) if v == least]
            source = one["minima"]
        else:
            region = regions[cell]
            ids = [i for i, s in enumerate(signs) if s == "0"]
            check(region["region"] == role and "-" not in signs, f"region {cell}")
            same(region["zero_rows"], ids, f"{role}.zero_rows")
            source = region["reps"]
        reps = certificate_reps(rows, ids)
        same(json_reps(source), reps, f"cell {cell} row/layers/code")
        print(f"{cell} {role}: +/0/- = {signs.count('+')}/{signs.count('0')}/{signs.count('-')}")
        for i in ids:
            group = [(sizes, code) for j, sizes, code in reps if j == i]
            index.append((cell, quantifier[cell], i, signs[i], tuple(sorted(group))))
            proof.append((cell, location, i, tuple(sorted(sizes for sizes, _ in group))))
            print(f"  {i} sign={signs[i]} D={rows[i]['D']} {group}")
        if cell == top:
            endpoint = reps
        else:
            md.extend(("7", role, str(cell), str(i), f"${layers(sizes)}$", f"`{code}`")
                      for i, sizes, code in reps)
    same(markdown_rows("All minimizing order types"), md, "tables.md representatives")
    indexed = index_rows()
    same(indexed, index, "index.tex (cell, quantifier, row, sign, directed tuples/codes)")
    printed = theorem_rows()
    same(printed, proof, "theorem (cell, location, row, directed tuples)")
    check([(p[0], p[2]) for p in indexed] == [(p[0], p[2]) for p in printed],
          "index follows the printed theorem order")

    witness, = (w for w in case["witnesses"] if w["domain"] == "e=1")
    md_witness = [r for r in markdown_rows("Strict witnesses outside the window") if r[1] == "$e=1$"]
    i = witness["row"]
    code = witness["code"]
    key, = json_reps([witness])
    same(md_witness, [("7", "$e=1$", f"${layers(key[1])}$", str(i), f"${poly(rows[i]['D'])}$")],
         "tables.md endpoint witness")
    check(witness["coeff"] == rows[i]["D"] and values[i] < 0 and key in endpoint,
          "endpoint witness")
    sturm_key, = json_reps([witness["sturm_witness"]])
    start, end, raw_code = cert["outside"][-1]
    check(start == end == top and sturm_key[2] == raw_code and sturm_key in endpoint,
          "outside and sturm_witness at 1")
    print(f"MD witness={key}, C7.outside witness={sturm_key}")
    print(f"rows={len(rows)}, classes={len(all_codes)}, theorem rows={len(proof)}, "
          f"appearances={sum(len(p[3]) for p in proof)}, least sum={least}, B1={one['B']}")

    reduced = [r for r in endpoint if r[0] != 344]
    check(key in reduced, f"witness lost in attack: row {i} {code}")
    try:
        same(reduced, json_reps(one["minima"]), "attack remove row 344")
    except ValueError as err:
        print(f"witness {key} survives; {err}")
    else:
        raise ValueError("loss of row 344 went undetected")


if __name__ == "__main__":
    main()
