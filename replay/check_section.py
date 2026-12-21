"""Rebuild the two proof tables and check the normalization and exterior witnesses."""
import argparse
from fractions import Fraction
import gzip
import json
from math import comb
from pathlib import Path
import sys

from paths import HERE, DATA, fragment
import seven
import eight


def raw_rows(n):
    if n == 7:
        path = DATA / "seven-certificate.json"
        return json.loads(path.read_bytes())["statistics"]
    with gzip.open(DATA / "eight-certificate.json.gz", "rt") as stream:
        return json.load(stream)["groups"]


def check_coefficients(rows, n):
    # Binomial expansion of f_k, including the coefficients at 0 and n-2.
    for idx, row in enumerate(rows):
        profile = row["I"]
        expected = []
        for j in range(n - 1):
            moment = sum(comb(k, j) * profile[k] for k in range(j, n - 1))
            coefficient = -(-1)**j * comb(j + 2, 2) * moment
            if j == 0:
                coefficient += n*n // 4
            expected.append(coefficient)
        actual = row["D"]
        padded = actual + [0] * (n - 1 - len(actual))
        if padded != expected:
            raise ValueError(f"n={n}, row={idx}: {actual} vs {expected}")


def check_attack(rows, n):
    witness, rival = (368, 344) if n == 7 else (1769, 1552)
    e = Fraction(99, 100)
    def value(idx):
        return sum(c * e**j for j, c in enumerate(rows[idx]["D"]))
    dw, dr = value(witness), value(rival)
    if not dr < dw < 0 or sum(rows[witness]["D"]) != 0:
        raise ValueError(f"exterior witness at n={n}, rows {witness}/{rival}")
    return f"n={n}, e={e}: D[{rival}]={dr} < D[{witness}]={dw} < 0"


def top_minima(rows, n):
    values = [sum(row["D"]) for row in rows]
    least = min(values)
    reps = []
    for i, (row, value) in enumerate(zip(rows, values, strict=True)):
        if value != least:
            continue
        if n == 7:
            layers = [seven.complete_layers(code) for code in row["relations"]]
        else:
            layers = [sizes for _, sizes in row["reps"]]
        reps.extend(dict(row=i, layers=sizes) for sizes in layers)
    return least, reps


def table_row(fields):
    return " & ".join(map(str, fields)) + r" \\"


def render(cases, upper):
    lines = [r"\begin{center}\small", r"\begin{tabular}{rrrrrcc}",
             table_row(["$n$", "Classes", "Rows", "Roots", "Cells", "$L_n$", "$U_n$"]),
             r"\hline"]
    for case in cases:
        counts = case["counts"]
        bounds = [r"$" + b["tex"] + "$" for b in case["boundaries"]]
        lines.append(table_row([case["n"], counts["classes"], counts["statistics"],
                                counts["roots"], counts["cells"], *bounds]))
    lines += [r"\end{tabular}\end{center}", "",
              r"\begin{center}\small", r"\begin{tabular}{rcll}",
              table_row(["$n$", "Cell", "$e$", "Minimizing rows and all their layer tuples"]),
              r"\hline"]
    locations = {"left": "$L_n$", "interior": "$(L_n,U_n)$", "right": "$U_n$"}
    for case in cases:
        n = case["n"]
        regions = [(r["cell"], locations[r["region"]], r["reps"]) for r in case["regions"]]
        regions.append((case["counts"]["cells"] - 1, "$1$", upper[n]))
        for cell, location, reps in regions:
            by_row = {}
            for rep in sorted(reps, key=lambda x: (x["row"], x["layers"])):
                layers = ",".join(map(str, rep["layers"]))
                by_row.setdefault(rep["row"], []).append(f"({layers})")
            groups = [rf"{i}\!:\," + ",".join(names) for i, names in by_row.items()]
            # Use one line per statistic when several profiles tie.
            for j, group in enumerate(groups):
                prefix = [n, cell, location] if j == 0 else ["", "", ""]
                lines.append(table_row([*prefix, "$" + group + "$"]))
        lines.append(r"\hline")
    lines.append(r"\end{tabular}\end{center}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--print-tables", action="store_true")
    args = parser.parse_args()
    cases = [seven.build(), eight.build()]
    upper, notes = {}, []
    for case in cases:
        n = case["n"]
        rows = raw_rows(n)
        check_coefficients(rows, n)
        notes.append(check_attack(rows, n))
        least, upper[n] = top_minima(rows, n)
        notes.append(f"n={n}, e=1: min D={least}, classes={len(upper[n])}")
    tables = render(cases, upper)
    if args.print_tables:
        print(tables)
        return
    proof = fragment("proof.tex")
    start = "% BEGIN certificate tables\n"
    end = "% END certificate tables\n"
    if proof.count(start) != 1 or proof.count(end) != 1 or proof.split(start)[1].split(end)[0] != tables + "\n":
        raise ValueError("paper.tex proof table block differs from the two certificates")
    print(*notes, "Proof tables and all normalized coefficients agree.", sep="\n")


if __name__ == "__main__":
    main()
