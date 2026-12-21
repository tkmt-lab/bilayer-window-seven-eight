# Minimization windows for balanced complete bilayers on seven and eight points

Among **all** strict partial orders on $n=7$ or $n=8$ points (any order dimension, nonisomorphic duals counted separately), for which smoothing parameters $0<e\le 1$ does the balanced complete bilayer $T_n=(\lfloor n/2\rfloor,\lceil n/2\rceil)$ minimize the two-dimensional smoothed Benincasa–Dowker action, and which orders tie with it?

- **Action.** With raw open-interval counts $I_k$, $q=1-e$ and $f_k=q^k-2keq^{k-1}+\binom{k}{2}e^2q^{k-2}$, the dimensionless action is $A_e=4eB_e$ with $B_e=n-2e\sum_k I_kf_k(e)$. Each $f_k$ is a polynomial, so $e=1$ is included by polynomial extension.
- **Theorem ([paper.pdf](paper.pdf), Section 2, “The balanced-bilayer window on seven and eight elements”).** The minimization windows are the closed intervals
  - $W_7=[(4-\sqrt6)/10,\ (5+\sqrt{10})/15]$ over all 2,045 directed isomorphism classes (371 interval-count rows),
  - $W_8=[(5-\sqrt{10})/15,\ (5+\sqrt{10})/15]$ over all 16,999 classes (1,770 rows).
- **All minimizing directed types** (layer sizes bottom to top):

| $n$ | left endpoint | interior | right endpoint | $e=1$ (minimum $A_1$) |
|---|---|---|---|---|
| 7 | (3,4), (4,3), (1,3,3), (3,3,1), (2,3,2) | (3,4), (4,3) | (3,4), (4,3), (1,4,2), (2,4,1) | (2,2,3), (3,2,2), (1,2,2,2), (2,2,2,1): $-100$ |
| 8 | (4,4), (1,4,3), (3,4,1), (2,4,2) | (4,4) | (4,4), (1,4,3), (3,4,1), (2,4,2) | (3,2,3) only: $-136$ |

- On the open exterior intervals the paper gives strict competitors only (for example the eight-point witness of certificate row 1274 has $A_1=-104$, which is not the minimum $-136$). Full tables: [TABLES.md](TABLES.md). Scope and evidence per claim: [claims.json](claims.json), [VERIFICATION-RECORD.md](VERIFICATION-RECORD.md).

## Scope, formalization and what is not claimed

- **Finite scope.** Only $n=7$ and $n=8$ and $0<e\le1$. Windows for $n\ge 9$ and their dependence on size are open.
- **Not claimed.** The full minimizer sets on the open exterior intervals; thermal averages, measures on orders, physical boundary conditions or continuum limits; a physical meaning of $e=1$; novelty or priority. No earlier statement of these finite classifications was found in the literature checked on 2026-12-19 (arXiv search, citation lists of the three main sources), but this is not a priority claim.
- **Formalization.** [formal/Window.lean](formal/Window.lean) contains proof scripts for a reduction. The full file has not been type-checked. Only a modified excerpt without Mathlib or Iso was checked with Lean 4.35.0. The window conclusions `window7` and `window8` assume `Catalogue`, `RootEvidence` and `Exterior`. The finite evidence remains unformalized. `L1_seven` and `L1_eight` state the full claims without proofs.

See [changes.md](changes.md) for the six reading notes and the corresponding revisions.

## Reproduction

Requires Python 3.10+ (standard library only). From the repository root, run:

```sh
python3 -B check_packet.py
python3 -OB check_packet.py
```

Both commands verify `MANIFEST.sha256` (including the stored bytes of the certificates in `replay/data/`), check the six claim IDs, required fields, references and reproduction commands in `claims.json`, then run `replay/run.py`, which

1. regenerates `replay/tables.json`, `replay/tables.md` and `replay/tables.tex` from the seven-point Sturm certificate and the eight-point production certificate and compares them byte for byte (the eight-point step re-runs the bundled verifier over all 16,999 representatives and 2,800,472 natural labellings and checks the source, zero error count, digests and recomputed statistics in `eight-check.json`);
2. runs the table negative controls (remove one representative, replace the left root by the right root, exchange the two roots) and requires each to be detected;
3. runs the certificate readers: the theorem tables of `paper.tex` against both certificates and all normalized coefficients, the seven-point left-endpoint example, the eight-point $e=1$ witness and minimum, and both certificate index tables of `paper.tex`.

Expected final line (exit code `0`):

```text
PASS: manifest (43 files), tables, theorem table 2, certificate indexes and readers matched
```

**Negative control.** In a temporary copy, change the theorem table row `8 & 2407 & $1$ & $1552\!:\,(3,2,3)$ \\` in `paper.tex` to row `1274` and update its line in `MANIFEST.sha256`; both commands exit with status `1` and print `REJECT`. Changing any tracked byte without updating the manifest is rejected by the manifest check.

Build the PDF from a clean directory containing only `paper.tex`. Run the following command three times with TeX Live. PDF bytes may vary with the toolchain.

```sh
SOURCE_DATE_EPOCH=1766102400 FORCE_SOURCE_DATE=1 pdflatex -no-shell-escape -interaction=nonstopmode -halt-on-error paper.tex
```

## AI assistance and responsibility

Codex helped reproduce the finite tables, compare the reported values, cross-check the eight-point ties and minimum at $e=1$, and revise the replay checks. Claude helped compare the action formula and related literature and assemble the claim list and release candidate. Tatsuhiko Takimoto is responsible for the work.

## Acknowledgments

This work builds on the smoothed action and finite-order studies of Surya (`arXiv:1110.6244v1`), Glaser, O'Connor and Surya (`arXiv:1706.06432v2`), and Eichhorn, Mack, Le and Wagner (`arXiv:2605.27514v1`).

## License

- Code (`*.py`, `replay/*.py`, `formal/Window.lean` and `.github/workflows/check.yml`): Apache-2.0 ([Apache-2.0.txt](Apache-2.0.txt))
- Article, text, tables and certificate data (`paper.tex`, `paper.pdf`, `*.md`, `*.json`, `*.tex`, `*.gz`): CC BY 4.0 ([CC-BY-4.0.txt](CC-BY-4.0.txt))

## Contact

Tatsuhiko Takimoto — `research@tatsuhikotakimoto.com` or GitHub Issues on this repository.
