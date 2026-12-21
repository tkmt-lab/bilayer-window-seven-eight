# Verification record

## Bundled replay

`python3 -B check_packet.py` and `python3 -OB check_packet.py` (from the repository root) perform:

1. SHA-256 verification of every tracked file listed in `MANIFEST.sha256`, rejecting empty, malformed, duplicate, missing or unregistered entries before comparison. Before replay, the checker validates the structure of `claims.json`, the six unique IDs, their locations, evidence paths and fixed reproduction commands. It does not interpret the prose or execute commands from JSON.
2. `replay/regenerate.py check`: rebuilds the seven-point table from `replay/data/seven-certificate.json` (Sturm certificate, 2,045 classes, 371 rows, 231 roots, 464 cells) cross-checked against `replay/data/seven-pilot.json.gz`, and the eight-point table from `replay/data/eight-certificate.json.gz` (16,999 classes, 1,770 rows, 1,203 roots, 2,408 cells). For eight points the bundled verifier `replay/verify.py` re-audits the certificate (canonical forms, 2,800,472 natural labellings against an ideal-count recursion, exact root isolators). The reader `replay/eight.py` checks `replay/data/eight-check.json` against the expected run identity, PASS status, integer zero error count, digests of the compressed certificate and verifier, and the recomputed statistics and component bounds. The per-cell projection must equal `replay/data/eight-cells.jsonl.gz` line by line. The regenerated `tables.json`, `tables.md` and `tables.tex` must equal the stored files byte for byte.
3. `replay/regenerate.py attack`: removing one representative, replacing the left root by the right root, and exchanging the two roots must each be reported as a difference.
4. `replay/check_section.py`: rebuilds both theorem tables of `paper.tex` from the two certificates and checks every normalized coefficient against the binomial expansion of $f_k$, the exterior witnesses and the minima at $e=1$.
5. `replay/appendix7.py`, `replay/read_endpoint.py witness|actions`: the seven-point left-endpoint example and the eight-point $e=1$ example (witness row 1274 with $A_1=-104$ versus the minimum $-136$ of row 1552).
6. `replay/check_index7.py`, `replay/check_index8.py`: every printed row of Theorem table 2 and of both certificate index tables in `paper.tex` is traced to the certificates and the regenerated tables.

The scripts use explicit checks with a nonzero exit, not bare `assert`, so behaviour under `python3 -B` and `python3 -OB` is the same; `-O` is passed on to every child.

## Independent verification summary

The main statements were checked by independent blind derivations (first stage without access to the research-side results) followed by a second-stage comparison:

| Target | Scope | Status |
|---|---|---|
| Seven-point window | All strict orders on 7 points; the set of $e$ where $T_7$ minimizes is $[(4-\sqrt6)/10,(5+\sqrt{10})/15]$ | Passed (stage 2) |
| Seven-point equality types | All minimizing directed types at every $e$ of the window | Passed (stage 2) |
| Eight-point window | All strict orders on 8 points; window $[(5-\sqrt{10})/15,(5+\sqrt{10})/15]$ | Passed (stage 2) |
| Eight-point equality types and $e=1$ | Interior (4,4) only; four types at each endpoint; $(3,2,3)$ unique at $e=1$ with $A_1=-136$ | Passed (stage 2) |
| Both sizes, theorem as stated | Window, all minimizers at the endpoints and in the interior (7: 5/2/4 types, 8: 4/1/4), minimum at $e=1$ (7: $-100$, 4 types; 8: $-136$, 1 type), strict exterior witnesses | Passed (stage 2) |

## Formalization

[formal/Window.lean](formal/Window.lean) contains proof scripts for a reduction. The full file has not been type-checked. Only a modified excerpt without Mathlib or Iso was checked with Lean 4.35.0. The window conclusions `window7` and `window8` assume `Catalogue`, `RootEvidence` and `Exterior`. The finite evidence remains unformalized. `L1_seven` and `L1_eight` state the full claims without proofs.

## AI assistance and responsibility

Codex helped reproduce the finite tables, compare the reported values, cross-check the eight-point ties and minimum at $e=1$, and revise the replay checks. Claude helped compare the action formula and related literature and assemble the claim list and release candidate. Tatsuhiko Takimoto is responsible for the work.

## Literature check (2026-12-19)

arXiv searches over all dates and the citation lists of the three main sources (OpenAlex and Semantic Scholar) were checked on 2026-12-19, together with the relevant pages of the closest layered-order studies. The checked sources derive the bilayer as a ground state from link counts, asymptotics or thermal simulations; no exact minimization over all strict orders at fixed $n$ was found. Journal versions and some repositories were not read, so no novelty or priority is claimed.
