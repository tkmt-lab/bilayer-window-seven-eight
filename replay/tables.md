## Balanced complete bilayers on seven and eight points

At fixed $n$, compare all strict partial orders up to order-preserving isomorphism. A nonisomorphic dual counts separately. For $0<e\leq 1$, the window $[L,R]$ consists of the parameters where the balanced complete bilayer minimizes $B_e$. Layer sizes below are listed from bottom to top. The dimension label specifies the action coefficients. The orders may have arbitrary order dimension.

| $n$ | Orders | Statistics | Cells | $L$ | $R$ |
|---|---|---|---|---|---|
| 7 | 2045 | 371 | 464 | $\frac{4-\sqrt{6}}{10}$ | $\frac{5+\sqrt{10}}{15}$ |
| 8 | 16999 | 1770 | 2408 | $(5-\sqrt{10})/15$ | $(5+\sqrt{10})/15$ |

## Boundary roots

Root, cell and statistic row indices start at zero within each certificate. The rational intervals isolate individual roots.

| $n$ | Side | Root | Factor ID | Factor | Isolating interval |
|---|---|---|---|---|---|
| 7 | left | 217 | 212 | $10e^{2}-8e+1$ | $(81291/524288,162583/1048576)$ |
| 7 | right | 218 | 209 | $15e^{2}-10e+1$ | $(71323/131072,570585/1048576)$ |
| 8 | left | 1166 | 1688 | $15e^{2}-10e+1$ | $(2354785/19220409,2026009/16536848)$ |
| 8 | right | 1167 | 1688 | $15e^{2}-10e+1$ | $(14510839/26666893,12484830/22943651)$ |

## All minimizing order types

The seven-point code packs the strict relation in triangular bits. The eight-point code lists strict predecessor masks in vertex order, one byte each.

| $n$ | Region | Cell | Row | Layers | Relation code |
|---|---|---|---|---|---|
| 7 | left | 435 | 369 | $(1,3,3)$ | `7bfcb` |
| 7 | left | 435 | 370 | $(2,3,2)$ | `ffcde` |
| 7 | left | 435 | 369 | $(3,3,1)$ | `1f9df8` |
| 7 | left | 435 | 367 | $(3,4)$ | `39df8` |
| 7 | left | 435 | 367 | $(4,3)$ | `7bfc0` |
| 7 | interior | 436 | 367 | $(3,4)$ | `39df8` |
| 7 | interior | 436 | 367 | $(4,3)$ | `7bfc0` |
| 7 | right | 437 | 368 | $(1,4,2)$ | `ffc4b` |
| 7 | right | 437 | 368 | $(2,4,1)$ | `1f8cde` |
| 7 | right | 437 | 367 | $(3,4)$ | `39df8` |
| 7 | right | 437 | 367 | $(4,3)$ | `7bfc0` |
| 8 | left | 2333 | 1767 | $(4,4)$ | `000000000f0f0f0f` |
| 8 | left | 2333 | 1768 | $(3,4,1)$ | `000000070707077f` |
| 8 | left | 2333 | 1768 | $(1,4,3)$ | `00010101011f1f1f` |
| 8 | left | 2333 | 1769 | $(2,4,2)$ | `0000030303033f3f` |
| 8 | interior | 2334 | 1767 | $(4,4)$ | `000000000f0f0f0f` |
| 8 | right | 2335 | 1767 | $(4,4)$ | `000000000f0f0f0f` |
| 8 | right | 2335 | 1768 | $(3,4,1)$ | `000000070707077f` |
| 8 | right | 2335 | 1768 | $(1,4,3)$ | `00010101011f1f1f` |
| 8 | right | 2335 | 1769 | $(2,4,2)$ | `0000030303033f3f` |

## Strict witnesses outside the window

Each row gives a competitor with $D=(B_e(P)-B_e(T_n))/(2e)<0$ throughout the indicated domain. Here $T_n$ is the balanced complete bilayer.

| $n$ | Domain | Layers | Row | $D$ |
|---|---|---|---|---|
| 7 | $0<e<L$ | $(2,3,2)$ | 370 | $40e^{3}-72e^{2}+36e-4$ |
| 7 | $R<e<1$ | $(2,4,1)$ | 368 | $-30e^{4}+80e^{3}-72e^{2}+24e-2$ |
| 7 | $e=1$ | $(3,2,2)$ | 343 | $-36e^{2}+36e-4$ |
| 8 | $0<e<L\ \mathrm{or}\ R<e<1$ | $(2,4,2)$ | 1769 | $-60e^{4}+160e^{3}-144e^{2}+48e-4$ |
| 8 | $e=1$ | $(3,2,3)$ | 1552 | $-54e^{2}+54e-5$ |

For $n=7$ at $e=1$, the listed witness has $B_1=-25$ and the balanced bilayer has $B_1=-17$.

For $n=8$ at $e=1$, the listed witness has $B_1=-34$ and the balanced bilayer has $B_1=-24$.

## Comparison with the three original studies

**Surya, arXiv:1110.6244v1**

| Aspect | Details |
|---|---|
| Locator | p. 3, Eqs. (2)-(3), pp. 2-4, 6-8 |
| Sample | Intersections of two linear orders sampled by finite-temperature MCMC at N = 50. |
| Observable | Thermal averages of the action and order observables give numerical evidence for two phases. |
| Comparison | The dimensionless action equals $4e B_e$. This positive factor preserves ties and pointwise rankings. |

**Glaser, O'Connor and Surya, arXiv:1706.06432v2**

| Aspect | Details |
|---|---|
| Locator | Sec. 2.2, Eqs. (1)-(2), Sec. 3.1, pp. 9-10, Secs. 4-5 |
| Sample | Intersections of two linear orders, with N = 20 to 90 over the simulation series. |
| Observable | Finite-size scaling of thermal averages and the heat-capacity peak. Eq. (7) estimates the random-order contribution. Eq. (8) gives the bilayer contribution. |
| Comparison | The individual bilayer action is exact. The large-N comparison with typical three-layer orders leaves the finite equality classes undetermined. |

**Eichhorn, Mack, Le and Wagner, arXiv:2605.27514v1**

| Aspect | Details |
|---|---|
| Locator | Sec. III.B, p. 25, Eq. (16), Sec. IV, Eqs. (32)-(34), Fig. 12, App. B |
| Sample | Nine generated classes, with n = 2048 in the main comparison. |
| Observable | Distances and discrimination probabilities between sampled classes using interval spectra and other graph observables. |
| Comparison | For comparable-pair count $r>0$, the endpoint-inclusive spectrum satisfies $S_{k+2}=nI_k/r$. Recovering the raw interval counts requires r. |
