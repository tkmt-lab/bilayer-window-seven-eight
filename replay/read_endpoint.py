"""Read the two claims for cell 2407 from the accepted eight-point certificate."""
import argparse
import gzip
import json
from pathlib import Path

from paths import HERE, DATA

CERT = DATA / "eight-certificate.json.gz"
TABLE = HERE / "tables.json"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def predecessors(code):
    return [
        {i for i in range(8) if mask & (1 << i)}
        for mask in bytes.fromhex(code)
    ]


def show_past(past):
    return " ".join("{" + ",".join(map(str, sorted(s))) + "}" for s in past)


def witness(cert):
    cell = 2 * len(cert["roots"]) + 1
    stratum = cert["strata"][cell]
    print(f"{len(cert['roots'])} interior roots, endpoint cell {cell}: {stratum}")
    row = stratum["beat"]
    group = cert["groups"][row]
    print(f"groups[{row}] I={group['I']} D={group['D']}")
    for code, note in group["reps"]:
        past = predecessors(code)
        print(code, json.dumps(note), "past sizes", sorted(map(len, past)))
        print("  past:", show_past(past))


def minimum(cert):
    groups = cert["groups"]
    values = [sum(g["D"]) for g in groups]
    least = min(values)
    rows = [i for i, value in enumerate(values) if value == least]
    reps = [(i, code) for i in rows for code, _ in groups[i]["reps"]]
    print(f"{len(groups)} rows, {sum(len(g['reps']) for g in groups)} representatives")
    print(f"min D(1)={least}, rows={rows}, representatives={reps}")
    print(f"one_min={cert['one_min']}, agrees={rows == cert['one_min']}")
    require(rows == cert["one_min"], "one_min differs from the least coefficient sums")

    layer_sizes = {}
    for row, code in reps:
        past = predecessors(code)
        print(f"{code} past:", show_past(past))
        earlier = set()
        layers = []
        while len(earlier) < len(past):
            layer = {j for j, s in enumerate(past) if j not in earlier and s <= earlier}
            require(layer and all(past[j] == earlier for j in layer), f"non-complete layer in {code}")
            layers.append(sorted(layer))
            earlier.update(layer)
        print("complete layers:", layers)
        layer_sizes[row, code] = list(map(len, layers))
    return layer_sizes


def actions(cert):
    row = cert["strata"][-1]["beat"]
    reps = minimum(cert)
    case, = (case for case in json.loads(TABLE.read_text())["cases"] if case["n"] == 8)
    entry, = (w for w in case["witnesses"] if w["domain"] == "e=1")
    base = 8 - 2 * (4 * 4)
    print(f"T8: D(1)=0 B1={base} A1={4 * base}")
    (winner, code), = reps
    vals = []
    for i in (row, winner):
        group = cert["groups"][i]
        d = sum(group["D"])
        i0, i1, i2 = group["I"][:3]
        require(d == 16 - (i0 - 2 * i1 + i2), f"row {i}: D(1) differs from I_0-2I_1+I_2")
        b = base + 2 * d
        vals.append((d, b, 4 * b))
        print(f"row {i}: I={group['I']} D={group['D']} D(1)={d} B1={b} A1={4 * b}")
    print("beat minus minimum (D, B1, A1):", tuple(x - y for x, y in zip(*vals)))
    require(entry == dict(domain="e=1", row=winner, code=code,
                          layers=reps[winner, code], coeff=cert["groups"][winner]["D"],
                          B1=vals[1][1], B1_reference=base), "tables.json e=1 witness differs")
    print("n=8 witnesses, e=1:", json.dumps(entry))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("witness", "minimum", "actions"))
    args = parser.parse_args()
    with gzip.open(CERT, "rt") as source:
        certificate = json.load(source)
    {"witness": witness, "minimum": minimum, "actions": actions}[args.step](certificate)
