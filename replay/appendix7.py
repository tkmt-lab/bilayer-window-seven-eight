"""Replay the seven-point left endpoint."""
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

from paths import HERE, DATA
TABLE = HERE
import seven
from regenerate import paper


def check(condition, field):
    if not condition:
        raise ValueError(f"mismatch at {field}")


def left(records, field):
    match, = (record for record in records if record[field] == "left")
    return match


def exact_sign(coeff, factor, lo, hi):
    """Reduce D modulo the quadratic. Bound the linear remainder on the box."""
    c, b, a = factor
    constant = slope = Fraction(0)
    for term in reversed(coeff):
        constant, slope = term - c * slope / a, constant - b * slope / a
    if constant == slope == 0:
        return "0"
    values = [constant + slope * x for x in (lo, hi)]
    check(values[0] * values[1] > 0, f"sign of linear remainder {values}")
    return "+" if values[0] > 0 else "-"


def expand(row, factors):
    product = [row["scale"]]
    for index, power in row["powers"]:
        factor = factors[index]
        for _ in range(power):
            result = [0] * (len(product) + len(factor) - 1)
            for i, x in enumerate(product):
                for j, y in enumerate(factor):
                    result[i + j] += x * y
            product = result
    return product


def peel(masks):
    used = 0
    layers = []
    while used.bit_count() < len(masks):
        minimal = [i for i, pred in enumerate(masks)
                   if not (used >> i) & 1 and not pred & ~used]
        check(minimal and all(masks[i] == used for i in minimal),
              f"predecessors at {masks}, below mask {used}")
        layers.append(minimal)
        used |= sum(1 << i for i in minimal)
    return layers


def left_lines(markdown):
    return [line for line in markdown.splitlines() if line.startswith("| 7 | left |")]


def main():
    stored, = (case for case in json.loads((TABLE / "tables.json").read_bytes())["cases"]
               if case["n"] == 7)
    region = left(stored["regions"], "region")
    cell = region["cell"]
    cert = json.loads((DATA / "seven-certificate.json").read_bytes())
    rows = cert["statistics"]
    root, parity = divmod(cell - 1, 2)
    check(parity == 0 and cert["n"] == 7, "point-cell selector")
    lower, upper, index, _ = cert["roots"][root]
    lo, hi = map(Fraction, (lower, upper))
    factor = cert["factors"][index]
    c, b, a = factor
    axis = Fraction(-b, 2 * a)
    check(0 < lo < hi < axis and a > 0 and
          a * lo**2 + b * lo + c > 0 > a * hi**2 + b * hi + c, "quadratic root")
    print(f"n=7 region=left cell={cell} root={root} factor={index} {factor}")
    print(f"box=({lo},{hi}) axis={axis} branch=smaller")

    signs = []
    zeros = []
    for i, row in enumerate(rows):
        sign = row["signs"][cell]
        check(sign == exact_sign(row["D"], factor, lo, hi), f"statistics[{i}].signs[{cell}]")
        signs.append(sign)
        if sign == "0":
            zeros.append(i)
    counts = Counter(signs)
    print(f"rows={len(signs)} positive={counts['+']} zero={counts['0']} negative={counts['-']} zero_rows={zeros}")
    check(counts["-"] == 0 and region["zero_rows"] == zeros, "zero_rows")

    full = {}
    first = set()
    for i in zeros:
        row = rows[i]
        check(expand(row, cert["factors"]) == row["D"], f"statistics[{i}].powers")
        print(f"row={i} D={row['D']} scale={row['scale']} powers={row['powers']}")
        for j, code in enumerate(row["relations"]):
            masks = seven.decode(7, int(code, 16))
            layers = peel(masks)
            sizes = tuple(map(len, layers))
            check(code not in full, f"duplicate {code}")
            full[code] = (i, sizes)
            if j == 0:
                first.add(code)
            print(f"  {code} pred_masks={masks} layers={layers}")
    wanted = {rep["code"]: (rep["row"], tuple(rep["layers"])) for rep in region["reps"]}
    print(f"codes certificate/table={len(full)}/{len(region['reps'])} "
          f"certificate-only={sorted(full.keys() - wanted.keys())} "
          f"table-only={sorted(wanted.keys() - full.keys())}")
    check(len(wanted) == len(region["reps"]) and wanted == full, "table row/layers/code")

    rebuilt = seven.build()
    new_region = left(rebuilt["regions"], "region")
    new_boundary = left(rebuilt["boundaries"], "side")
    check(new_region == region, "tables.json regions[left] including pilot_code and I")
    check(new_boundary == left(stored["boundaries"], "side"), "tables.json boundaries[left]")
    rebuilt_md = paper([rebuilt], [], False)
    stored_md = (TABLE / "tables.md").read_text()
    for markdown in (rebuilt_md, stored_md):
        overview, = (line for line in markdown.splitlines()
                     if line.startswith("| 7 |") and line.split("|")[2].strip().isdigit())
        check(overview.split("|")[5].strip() == "$" + new_boundary["tex"] + "$", "tables.md L")
    md = left_lines(rebuilt_md)
    check(md == left_lines(stored_md), "tables.md left boundary/types")
    print(f"L={new_boundary['tex']}   {new_boundary['lo']} < L < {new_boundary['hi']}")
    for line in md:
        print(line)
    print(f"first-only kept={sorted(first)} lost={sorted(full.keys() - first)} extra={sorted(first - full.keys())}")
    for code in sorted(full.keys() - first):
        i, sizes = full[code]
        print(f"  lost {code} row={i} layers={sizes}")


if __name__ == "__main__":
    main()
