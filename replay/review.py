"""Per-cell projection of the eight-point certificate (excerpt of the accepted review replay)."""


def cell_records(cert):
    # root_audit already proved completeness and disjointness. Only zero
    # polynomials vanish on open cells. At a root add every owner of its factor.
    groups = cert["groups"]
    constant_ties = {i for i, g in enumerate(groups) if not g["D"]}
    owners = [[] for _ in cert["factors"]]
    for i, g in enumerate(groups):
        for factor, _ in g["powers"]:
            owners[factor].append(i)
    for idx, state in enumerate(cert["strata"]):
        ties = constant_ties.copy()
        if idx == len(cert["strata"])-1:
            ties = {i for i, g in enumerate(groups) if sum(g["D"]) == 0}
        elif idx % 2:
            factor = cert["roots"][(idx-1)//2][0]
            ties.update(owners[factor])
        in_window = "ties" in state
        if in_window and sorted(ties) != state["ties"]:
            raise ValueError(f"cell {idx}: recomputed ties differ from strata.ties")
        yield dict(cell=idx, in_window=in_window,
                   equal_reference=[code for i in sorted(ties) for code, _ in groups[i]["reps"]],
                   below_reference=None if in_window else groups[state["beat"]]["reps"][0][0])
