"""Compare a paper table with its regenerated certificate projection; exercise negative controls."""

from collections import Counter
from copy import deepcopy


def _identity_differences(where, expected, actual):
    differences = []
    if len(expected) != len(actual):
        differences.append(f"{where} count {len(expected)} -> {len(actual)}")
    wanted, found = set(expected), set(actual)
    if wanted != found:
        differences.append(
            f"{where} set: missing {sorted(wanted - found)}, extra {sorted(found - wanted)}"
        )
    return differences


def _fields(expected, actual, exclude):
    return sorted(
        key for key in expected.keys() | actual.keys()
        if key not in exclude
        and (key not in expected or key not in actual or expected[key] != actual[key])
    )


def compare(expected, actual):
    """Return diagnostics for differences between two JSON-decoded lists of cases."""
    differences = []
    expected_ns = [case["n"] for case in expected]
    actual_ns = [case["n"] for case in actual]
    differences.extend(_identity_differences("size", expected_ns, actual_ns))
    for ref, got in zip(expected, actual):
        n = ref["n"]
        if got["n"] != n:
            differences.append(f"size order: expected {n}, got {got['n']}")
            continue

        keys = _fields(ref, got, {"regions", "boundaries"})
        if keys:
            differences.append(f"n={n} changed fields {keys}")

        bounds = ref["boundaries"]
        actual_bounds = got["boundaries"]
        roots = [b["root"] for b in bounds]
        actual_roots = [b["root"] for b in actual_bounds]
        where = f"n={n} boundary roots"
        differences.extend(_identity_differences(where, roots, actual_roots))
        if len(set(roots)) != len(set(actual_roots)):
            differences.append(f"{where} distinct count {len(set(roots))} -> {len(set(actual_roots))}")
        if roots != actual_roots:
            differences.append(f"{where} order {roots} -> {actual_roots}")
        for left, right in zip(bounds, actual_bounds):
            keys = _fields(left, right, set())
            if keys:
                differences.append(f"n={n} {left['side']} boundary changed fields {keys}")

        regions = [r["region"] for r in ref["regions"]]
        actual_regions = [r["region"] for r in got["regions"]]
        if regions != actual_regions:
            differences.append(f"n={n} regions {regions} -> {actual_regions}")
            continue
        for left, right in zip(ref["regions"], got["regions"]):
            where = f"n={n} {left['region']} cell {left['cell']}"
            keys = _fields(left, right, {"reps"})
            if keys:
                differences.append(f"{where} changed fields {keys}")
            expected_codes = [r["code"] for r in left["reps"]]
            actual_codes = [r["code"] for r in right["reps"]]
            differences.extend(_identity_differences(where, expected_codes, actual_codes))
            actual_by_code = {r["code"]: r for r in right["reps"]}
            if len(actual_by_code) != len(actual_codes):
                differences.append(f"{where} duplicated representative")
            for rep in left["reps"]:
                code = rep["code"]
                if code in actual_by_code:
                    keys = _fields(rep, actual_by_code[code], set())
                    if keys:
                        differences.append(f"{where} {code} changed fields {keys}")
    return differences


def attacks(cases):
    """Alter deep copies of each accepted projection and require the indicated rejection."""
    results = []
    for case in cases:
        expected = [case]
        n = case["n"]

        def reject(description, copy, required):
            differences = compare(expected, [copy])
            if any(not any(term in line for line in differences) for term in required):
                raise ValueError(f"n={n}: control failed for {description}: {differences}")
            results.append(f"n={n} {description}: " + "; ".join(differences))

        copy = deepcopy(case)
        left = next(r for r in copy["regions"] if r["region"] == "left")
        interior = next(r for r in copy["regions"] if r["region"] == "interior")
        interior_codes = {rep["code"] for rep in interior["reps"]}
        # Remove one endpoint-only representative. Keep any others in its statistics row.
        row_counts = Counter(rep["row"] for rep in left["reps"])
        candidates = [i for i, rep in enumerate(left["reps"]) if rep["code"] not in interior_codes]
        index = max(candidates, key=lambda i: row_counts[left["reps"][i]["row"]])
        omitted = left["reps"].pop(index)
        reject(f"omit left tie {omitted['code']} (row {omitted['row']})", copy,
               (" count ", " set: missing "))

        copy = deepcopy(case)
        left, right = copy["boundaries"]
        copied_left = dict(right, side=left["side"])
        copy["boundaries"][0] = copied_left
        reject(f"replace left root {left['root']} with right root {right['root']}", copy,
               (" distinct count ", " set: missing ", " order "))

        copy = deepcopy(case)
        left, right = copy["boundaries"]
        copy["boundaries"] = [dict(right, side=left["side"]), dict(left, side=right["side"])]
        reject("exchange left and right roots (same count and set)", copy, (" order ",))
    return results
