# Formal statement: balanced-bilayer window (n = 7, 8)

`Window.lean` (Lean 4 + Mathlib, namespace `BilayerWindow`) contains

- the reduction lemmas from the action comparison to sign conditions on
  interval-statistic rows (`action_sub` ... `minimum_types`),
- the endpoint lemmas `endpoints7`, `endpoints8`,
- the conditional windows `window7`, `window8` and `window7_clause`,
  `window8_clause`, which take the certificate data (`Catalogue`,
  `RootEvidence`, `Exterior`) as hypotheses,
- the section "L1 statement": the paper theorem for both sizes as
  propositions `L1_seven`, `L1_eight`, `L1` (statements only, not proved).

The correspondence table between paper clauses and Lean names is the
comment block at the end of the L1 section.

## Type-check status

The file as a whole has **not** been accepted by Lean. Mathlib build
artifacts could not be downloaded in the environment used for this release
(the Mathlib cache host was blocked by the network proxy), and Mathlib was not
built from source.

What was checked: Lean 4.35.0 (no Mathlib) accepted a Mathlib-free copy of
`OrderOn`, `layers`, `balanced`, `layerIndex`, `ordinalSum`,
`balanced7_layers` and `balanced8_layers`. That copy added
`notation "ℕ" => Nat` and dropped `Iso`. `#print axioms` showed no axioms
for the two `balanced*_layers` theorems. Under `import Mathlib` the
`decide` proofs could use different `Decidable` instances, so this is not a
check of the file.

To check: put `Window.lean` in a Lake project that depends on Mathlib
`v4.35.0` with toolchain `leanprover/lean4:v4.35.0`, run
`lake exe cache get`, then `lake env lean Window.lean`. Expect exit code 0,
no `sorry` warnings and the `#print axioms` output at the end of the file.
