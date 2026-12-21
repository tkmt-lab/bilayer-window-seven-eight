"""Rebuild paper fragments from the two accepted certificates. No network needed."""
import argparse
import json
import sys
from pathlib import Path

import controls
import eight
import seven

HERE = Path(__file__).resolve().parent


def poly(coeff):
    terms = []
    for degree, number in reversed(list(enumerate(coeff))):
        if not number:
            continue
        power = "" if degree == 0 else "e" if degree == 1 else "e^{" + str(degree) + "}"
        magnitude = "" if degree and abs(number) == 1 else str(abs(number))
        sign = "-" if number < 0 else "+" if terms else ""
        terms.append(sign + magnitude + power)
    return "".join(terms) or "0"


def layers(values):
    return "(" + ",".join(map(str, values)) + ")"


def source_math(value):
    # Put the source conventions in math mode in both output formats.
    for plain, math in (("4e times B_e", "$4e B_e$"),
                        ("r > 0", "$r>0$"),
                        ("S_(k+2) = n I_k / r", "$S_{k+2}=nI_k/r$")):
        value = value.replace(plain, math)
    return value


def paper(cases, papers, tex):
    lines = []

    def section(title):
        lines.extend([r"\subsubsection*{" + title + "}" if tex else "## " + title, ""])

    def table(head, rows, layout):
        if tex:
            lines.extend([r"\par\noindent\begingroup\small\setlength{\tabcolsep}{4pt}", r"\begin{tabular}{" + layout + "}", r"\hline"])
            lines.extend([" & ".join(head) + r" \\", r"\hline"])
            lines.extend(" & ".join(map(str, row)) + r" \\" for row in rows)
            lines.extend([r"\hline", r"\end{tabular}\endgroup\par", ""])
        else:
            lines.append("| " + " | ".join(head) + " |")
            lines.append("|" + "---|" * len(head))
            lines.extend("| " + " | ".join(map(str, row)) + " |" for row in rows)
            lines.append("")

    section("Balanced complete bilayers on seven and eight points")
    lines.extend([r"At fixed $n$, compare all strict partial orders up to order-preserving isomorphism. "
                  r"A nonisomorphic dual counts separately. For $0<e\leq 1$, the window $[L,R]$ "
                  r"consists of the parameters where the balanced complete bilayer minimizes $B_e$. "
                  r"Layer sizes below are listed from bottom to top. The dimension label specifies the action coefficients. "
                  r"The orders may have arbitrary order dimension.", ""])
    overview, bounds, ties, witness = [], [], [], []
    for case in cases:
        n, counts = case["n"], case["counts"]
        left, right = case["boundaries"]
        overview.append([n, counts["classes"], counts["statistics"], counts["cells"],
                         "$" + left["tex"] + "$", "$" + right["tex"] + "$"])
        for b in case["boundaries"]:
            ends = [b["lo"], b["hi"]]
            if tex:
                ends = [r"\frac{" + x.replace("/", "}{") + "}" for x in ends]
            bounds.append([n, b["side"], b["root"], b["factor_id"], "$" + poly(b["factor"]) + "$",
                           "$(" + ",".join(ends) + ")$"])
        for reg in case["regions"]:
            for rep in reg["reps"]:
                code = rep["code"]
                ties.append([n, reg["region"], reg["cell"], rep["row"],
                             "$" + layers(rep["layers"]) + "$",
                             r"\texttt{" + code + "}" if tex else chr(96) + code + chr(96)])
        for w in case["witnesses"]:
            domain = w["domain"].replace("U", "R").replace(", ", r"\ \mathrm{or}\ ")
            witness.append([n, "$" + domain + "$", "$" + layers(w["layers"]) + "$",
                            w["row"], "$" + poly(w["coeff"]) + "$"])
    table(["$n$", "Orders", "Statistics", "Cells", "$L$", "$R$"], overview, "rrrrll")
    section("Boundary roots")
    lines.extend(["Root, cell and statistic row indices start at zero within each certificate. "
                  "The rational intervals isolate individual roots.", ""])
    table(["$n$", "Side", "Root", "Factor ID", "Factor", "Isolating interval"], bounds, "rlrrll")
    section("All minimizing order types")
    lines.extend(["The seven-point code packs the strict relation in triangular bits. "
                  "The eight-point code lists strict predecessor masks in vertex order, one byte each.", ""])
    table(["$n$", "Region", "Cell", "Row", "Layers", "Relation code"], ties, "rlrrll")
    section("Strict witnesses outside the window")
    lines.extend([r"Each row gives a competitor with $D=(B_e(P)-B_e(T_n))/(2e)<0$ "
                  r"throughout the indicated domain. Here $T_n$ is the balanced complete bilayer.", ""])
    table(["$n$", "Domain", "Layers", "Row", "$D$"], witness, "rllrl")
    for case in cases:
        n = case["n"]
        one, = (w for w in case["witnesses"] if w["domain"] == "e=1")
        baseline = n - 2 * (n ** 2 // 4)
        value = baseline + 2 * sum(one["coeff"])
        lines.extend([f"For $n={n}$ at $e=1$, the listed witness has $B_1={value}$ "
                      f"and the balanced bilayer has $B_1={baseline}$.", ""])
    section("Comparison with the three original studies")
    for p in papers:
        title = p["authors"] + ", arXiv:" + p["arxiv"]
        lines.extend([r"\noindent\textbf{" + title + "}" if tex else "**" + title + "**", ""])
        table(["Aspect", "Details"], [[k.capitalize(), source_math(p[k])] for k in
                                      ["locator", "sample", "observable", "comparison"]],
              r"@{}lp{0.72\linewidth}@{}")
    return "\n".join(lines).rstrip() + "\n"


def literature_inputs():
    from hashlib import sha256
    name = "replay/data/literature.json"
    return {name: sha256((HERE / "data/literature.json").read_bytes()).hexdigest()}


def validate_table(actual, expected, where):
    """Check the full shape before controls.compare indexes the stored cases."""
    if type(actual) is not type(expected):
        raise ValueError(f"{where}: expected {type(expected).__name__}")
    if isinstance(expected, dict):
        eight.fields(actual, expected, where)
        for key, value in expected.items():
            path = f"{where}.{key}"
            if where.endswith((".inputs", ".literature_inputs")):
                eight.digest(actual[key], path)
                eight.match(path, actual[key], value)
            else:
                validate_table(actual[key], value, path)
    elif isinstance(expected, list):
        if not actual:
            raise ValueError(f"{where}: empty list")
        if len(actual) != len(expected):
            raise ValueError(f"{where}: count {len(expected)} -> {len(actual)}")
        for i, (item, ref) in enumerate(zip(actual, expected)):
            path = f"{where}[{i}]"
            if isinstance(ref, dict) and "cell" in ref:
                path += f" (cell {ref['cell']})"
            validate_table(item, ref, path)
    elif isinstance(actual, str) and not actual.strip():
        raise ValueError(f"{where}: blank string")
    elif isinstance(actual, int):
        eight.match(where, actual, expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["write", "check", "attack"])
    args = parser.parse_args()
    if args.mode == "check":
        stored = eight.decode_json((HERE / "tables.json").read_bytes(), "replay/tables.json")
    eight_case = eight.build()
    cases = [seven.build(), eight_case]
    papers = eight.decode_json((HERE / "data/literature.json").read_bytes(), "literature.json")
    output = {"cases": cases, "literature": papers, "literature_inputs": literature_inputs()}
    products = {"tables.json": json.dumps(output, indent=2, ensure_ascii=False) + "\n",
                "tables.md": paper(cases, papers, False), "tables.tex": paper(cases, papers, True)}
    if args.mode == "attack":
        for diagnostic in controls.attacks(cases):
            print(diagnostic)
        return
    if args.mode == "check":
        validate_table(stored, output, "replay/tables.json")
        errors = controls.compare(cases, stored["cases"])
        if errors:
            raise ValueError("replay/tables.json: " + errors[0])
    for name, content in products.items():
        path = HERE / name
        if args.mode == "write":
            path.write_text(content, encoding="utf-8")
        elif path.read_bytes() != content.encode():
            raise ValueError(f"generated bytes differ: replay/{name}")
    print(args.mode, ", ".join(products))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        print(f"REJECT {exc}", file=sys.stderr)
        sys.exit(1)
