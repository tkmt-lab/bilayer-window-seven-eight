"""Read the returned evidence. Standard-library verifier, also usable in stock/operate.py."""
import argparse
from collections import defaultdict
from fractions import Fraction
from functools import lru_cache
import gzip
from hashlib import sha256
from itertools import permutations, product
import json
from math import comb, factorial, gcd, lcm
from pathlib import Path


def need(condition, message):
    if not condition:
        raise ValueError(message)


def natural_count(n):
    """Count subsets of the fixed upper triangle that are transitive, without isomorphism."""
    def visit(size, ideals):
        if size == n-1:
            return len(ideals)
        ways = 0
        bit = 1 << size
        for support in ideals:
            larger = [bit | mask for mask in ideals if (support | mask) == mask]
            ways += visit(size+1, ideals + larger)
        return ways
    return visit(0, [0])


def audit_order(code, n):
    pred = bytes.fromhex(code)
    need(len(pred) == n and all(p < 1 << n for p in pred), "relation shape")
    upper = [set() for _ in pred]
    lower = [{i for i in range(n) if mask & (1 << i)} for mask in pred]
    intervals = [0] * (n-1)
    for v, past in enumerate(lower):
        need(v not in past and all(lower[u] <= past for u in past), "strict transitivity")
        for u in past:
            upper[u].add(v)
    for v, past in enumerate(lower):
        for u in past:
            intervals[len(upper[u] & past)] += 1
    # Peel minimal antichains and require every earlier vertex below every later one.
    done = set()
    layers = []
    while len(done) < n:
        block = {v for v in range(n) if v not in done and lower[v] <= done}
        if any(lower[v] != done for v in block):
            layers = None
            break
        layers.append(len(block))
        done.update(block)

    # Enumerate color-preserving orders and count the stabilizer of the best
    # successor matrix. Skip a whole twin block with its factorial multiplicity.
    buckets = defaultdict(list)
    for v in range(n):
        color = (sorted(len(lower[w]) for w in upper[v]), sorted(len(upper[w]) for w in lower[v]))
        buckets[tuple(color[0]), tuple(color[1])].append(v)
    choices = []
    symmetry = 1
    for color in sorted(buckets):
        block = buckets[color]
        if all(upper[v] == upper[block[0]] and lower[v] == lower[block[0]] for v in block):
            symmetry *= factorial(len(block))
            choices.append([block])
        else:
            choices.append(permutations(block))
    best = None
    multiplicity = 0
    for blocks in product(*choices):
        order = [v for block in blocks for v in block]
        indices = {v: 1 << j for j,v in enumerate(order)}
        word = bytes(sum(indices[w] for w in upper[v]) for v in order)
        if best is None or word < best:
            best, multiplicity = word, 1
        elif word == best:
            multiplicity += 1
    aut = symmetry * multiplicity

    @lru_cache(None)
    def extensions(used):
        if used == (1 << n)-1:
            return 1
        return sum(extensions(used | (1 << v)) for v,p in enumerate(pred)
                   if not (used >> v & 1) and not p & ~used)
    weight, rem = divmod(extensions(0), aut)
    need(rem == 0, "nonintegral natural orbit")
    return intervals, layers, best, weight


def trim(p):
    p = list(p)
    while p and p[-1] == 0:
        p.pop()
    return p


def difference(I, n):
    out = [(n//2)*(n-n//2)] + [0]*(n-2)
    for k, count in enumerate(I):
        # Expand the three terms of f_k separately, omitting negative powers.
        for shift, scale in enumerate([1, -2*k, comb(k,2)]):
            for j in range(k-shift+1):
                out[j+shift] -= count*scale*comb(k-shift,j)*(-1)**j
    return trim(out)


def multiply(a, b):
    if not a or not b:
        return []
    c = [0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            c[i+j] += x*y
    return c


def remainder(a, b):
    """Rational long division. Return positive primitive scaling of the remainder."""
    a = list(a)
    while len(a) >= len(b):
        lead = Fraction(a[-1], b[-1])
        offset = len(a)-len(b)
        for i,v in enumerate(b):
            a[i+offset] -= lead*v
        a = trim(a)
    denom = lcm(*(v.denominator for v in a))
    nums = [int(v*denom) for v in a]
    common = gcd(*nums)
    return [v//common for v in nums]


def polynomial_gcd(a, b):
    while b:
        a, b = b, remainder(a, b)
    return a


def sturm(p):
    chain = [p, [i*p[i] for i in range(1, len(p))]]
    while True:
        rest = remainder(chain[-2], chain[-1])
        if not rest:
            break
        chain.append([-v for v in rest])
    need(len(chain[-1]) == 1, "non-squarefree factor: gcd(f,f') has positive degree")
    return chain


def numerator(p, x):
    # Homogeneous Horner evaluation at x=a/b, b>0.
    v, den = 0, 1
    for c in reversed(p):
        v = v*x.numerator + c*den
        den *= x.denominator
    return v


def variation(chain, x):
    signs = [v > 0 for p in chain if (v := numerator(p,x))]
    return sum(a != b for a,b in zip(signs, signs[1:]))


def root_audit(factors, roots):
    chains = []
    expected = []
    for p in factors:
        need(len(p) >= 2 and p[-1] > 0 and gcd(*p) == 1, "primitive factor")
        chain = sturm(p)
        expected.append(variation(chain,0)-variation(chain,1)-int(sum(p)==0))
        chains.append(chain)
    previous = 0
    counts = [0]*len(chains)
    bounds = []
    for j, lo, hi in roots:
        lo, hi = Fraction(lo), Fraction(hi)
        need(0 <= j < len(chains) and previous < lo <= hi < 1, "root order/overlap")
        previous = hi
        p, chain = factors[j], chains[j]
        if lo == hi:
            need(numerator(p,lo)==0, "false rational root")
        else:
            need(numerator(p,lo) and numerator(p,hi) and
                 variation(chain,lo)-variation(chain,hi)==1, "root isolation")
        counts[j] += 1
        bounds.append((lo,hi))
    need(counts == expected, "missing or extra interior root (Sturm count)")
    return bounds


def audit(cert, n, query=None):
    need(cert["n"] == n, "unit size")
    groups, factors, roots = (cert[k] for k in ("groups","factors","roots"))
    seen, profiles = set(), set()
    mass = 0
    at_factor = defaultdict(set)
    for i,g in enumerate(groups):
        profile = tuple(g["I"])
        need(len(profile)==n-1 and profile not in profiles and g["reps"], "interval group")
        profiles.add(profile)
        for code, layer in g["reps"]:
            I, layers, key, weight = audit_order(code,n)
            need(key not in seen, "duplicate isomorphism class")
            seen.add(key)
            need(tuple(I)==profile and layers==layer, "intervals or complete layers")
            mass += weight
        d = difference(profile,n)
        need(g["D"]==d, "action coefficients")
        computed = trim([g["scalar"]])
        ids = set()
        for j, power in g["powers"]:
            need(0 <= j < len(factors) and j not in ids and 1 <= power < n, "factor index")
            ids.add(j)
            at_factor[j].add(i)
            for _ in range(power):
                computed = multiply(computed, factors[j])
        need(computed == d and (d or not ids), "factor product")
    natural = natural_count(n)
    need(mass == natural, "missing natural labeling")
    need(len(seen) == {4:16,5:63,6:318,7:2045,8:16999}[n], "reference count")
    need(set(at_factor)==set(range(len(factors))), "unused factor")

    bounds = root_audit(factors,roots)
    # A common algebraic root has one global event. Certify the common divisor
    # directly in Q[x] for the groups participating in each shared event factor.
    for j in {entry[0] for entry in roots}:
        owners = iter(sorted(at_factor[j]))
        common = groups[next(owners)]["D"]
        for owner in owners:
            common = polynomial_gcd(common, groups[owner]["D"])
        need(not remainder(common, factors[j]), "common-root gcd")

    strata = cert["strata"]
    need(len(strata)==2*len(roots)+2, "missing sign stratum")
    components, selected = [], None
    def check_state(idx, values):
        nonlocal selected
        beat = [i for i,v in enumerate(values) if v<0]
        ties = [i for i,v in enumerate(values) if v==0]
        state = strata[idx]
        if beat:
            need(set(state)=={"beat"} and state["beat"] in beat, "outside witness")
        else:
            need(state=={"ties":ties}, "incomplete minimizing representatives")
            if components and components[-1][1]==idx-1:
                components[-1][1]=idx
            else:
                components.append([idx,idx])
        if idx==query:
            selected = dict(index=idx, ties=[groups[i]["reps"] for i in ties],
                            beating=[groups[i]["reps"] for i in beat])

    last = Fraction(0)
    for j in range(len(bounds)+1):
        right = bounds[j][0] if j < len(bounds) else Fraction(1)
        sample = (last+right)/2
        vals = [numerator(g["D"],sample) for g in groups]
        check_state(2*j, vals)
        if j < len(bounds):
            for i in at_factor[roots[j][0]]:
                vals[i] = 0
            check_state(2*j+1, vals)
            last = bounds[j][1]
    vals = [sum(g["D"]) for g in groups]
    check_state(len(strata)-1, vals)
    lowest = min(vals)
    need(cert["one_min"]==[i for i,v in enumerate(vals) if v==lowest], "epsilon=1 minimizers")
    need(components==cert["components"], "window components")
    if query is not None:
        need(selected is not None, "stratum index")
        print(json.dumps(selected))
    return dict(classes=len(seen), natural_labelings=natural, profiles=len(groups),
                roots=len(roots), strata=len(strata), components=components)


def check_files(out, query=None):
    here = Path(__file__).resolve().parent
    stock = Path(__file__).name == "verify.py"
    units = here/("units.json" if stock else "eight_units.json")
    run = here/("run.py" if stock else "eight_run.py")
    header = json.loads((out/"result.json").read_bytes())
    unit = header["unit"]
    n = json.loads(units.read_bytes())[unit]["n"]
    need(header["row"]=="r082-eight" and header["n"]==n and
         (unit,n) in {("pilot",7),("u001",8)}, "unexpected input")
    blob = (out/"eight.json.gz").read_bytes()
    need(len(blob)<=1900000, "certificate size")
    for key,data in [("sha256",blob),("units_sha256",units.read_bytes()),("run_sha256",run.read_bytes())]:
        need(sha256(data).hexdigest()==header[key], key)
    cert = json.loads(gzip.decompress(blob))
    stats = audit(cert,n,query)
    check = dict(status="PASS", row=header["row"], unit=unit, execution_errors=0,
                 evidence_sha256=header["sha256"], verify_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                 **stats)
    (out/"CHECK.json").write_text(json.dumps(check,indent=2)+"\n")
    print(json.dumps(check))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    parser.add_argument("--stratum", type=int)
    args = parser.parse_args()
    check_files(args.out,args.stratum)
