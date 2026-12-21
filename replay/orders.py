"""Strict relations in natural labels. Bit j*(j-1)//2+i means i <_P j."""
from collections import defaultdict
from itertools import permutations, product
from time import perf_counter
from resource import RUSAGE_SELF, getrusage


def shift(j):
    return j * (j - 1) // 2


def decode(n, code):
    return tuple((code >> shift(j)) & ((1 << j) - 1) for j in range(n))


def closed(pred):
    return all(pred[i] & ~pred[j] == 0 for j in range(len(pred))
               for i in range(j) if pred[j] & (1 << i))


def encode_order(pred, order):
    code = 0
    for j, vertex in enumerate(order):
        for i in range(j):
            if pred[vertex] & (1 << order[i]):
                code |= 1 << (shift(j) + i)
    return code


def canonical(pred):
    # Comparable vertices have strictly increasing predecessor counts.
    blocks = defaultdict(list)
    for i, mask in enumerate(pred):
        successors = sum((row >> i) & 1 for row in pred)
        blocks[mask.bit_count(), -successors].append(i)
    orders = product(*(permutations(blocks[k]) for k in sorted(blocks)))
    return min(encode_order(pred, sum(parts, ())) for parts in orders)


def levels(bound):
    if not 1 <= bound <= 7:
        raise ValueError("size outside 1..7")
    previous = [0]  # empty order
    for n in range(1, bound + 1):
        found = set()
        for code in previous:
            pred = decode(n - 1, code)
            for ideal in range(1 << (n - 1)):
                child = pred + (ideal,)
                if closed(child):
                    found.add(canonical(child))
        previous = sorted(found)
        yield previous


def intervals(n, code):
    pred = decode(n, code)
    if not closed(pred):
        raise ValueError(f"nontransitive n={n}, relation={code:x}")
    counts = [0] * (n - 1)
    for j in range(n):
        for i in range(j):
            if pred[j] & (1 << i):
                k = sum((pred[h] >> i) & (pred[j] >> h) & 1 for h in range(n))
                counts[k] += 1
    return tuple(counts)


def small_orbit_check(n, codes):
    # Independent exhaustive upper-triangular matrices and all n! relabellings.
    slots = [(i, j) for j in range(n) for i in range(j)]
    expected = set()
    for mask in range(1 << len(slots)):
        rel = {pair for bit, pair in enumerate(slots) if mask & (1 << bit)}
        if all((i, k) in rel for i, j in rel for h, k in rel if j == h):
            expected.add(mask)
    seen = set()
    for code in codes:
        rel = [pair for bit, pair in enumerate(slots) if code & (1 << bit)]
        orbit = set()
        for p in permutations(range(n)):
            mapped = {(p[i], p[j]) for i, j in rel}
            if all(i < j for i, j in mapped):
                orbit.add(sum(1 << slots.index(pair) for pair in mapped))
        if orbit & seen:
            raise ValueError(f"duplicate orbit at n={n}, relation={code:x}")
        seen.update(orbit)
    if expected != seen:
        raise ValueError(f"first mismatched n={n}, relation={min(expected ^ seen):x}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("n", type=int, choices=range(1, 8))
    args = parser.parse_args()
    start = perf_counter()
    for n, reps in enumerate(levels(args.n), 1):
        if n <= 5:
            small_orbit_check(n, reps)
        print(n, len(reps), f"{perf_counter()-start:.3f} s cumulative",
              f"{getrusage(RUSAGE_SELF).ru_maxrss} KiB (Linux)")
