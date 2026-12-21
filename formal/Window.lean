import Mathlib

/-! Finite comparison for the two-dimensional smoothed BD action.
    No restriction on the order dimension. The catalogue and sign data
    are parameters; the file contains no catalogue for n = 7 or 8. -/
namespace BilayerWindow

structure OrderOn (n : ℕ) where
  lt : Fin n → Fin n → Prop
  decLt : DecidableRel lt
  irrefl : ∀ x, ¬ lt x x
  trans : ∀ x y z, lt x y → lt y z → lt x z

attribute [instance] OrderOn.decLt

def Iso {n : ℕ} (P Q : OrderOn n) : Prop :=
  ∃ f : Fin n ≃ Fin n, ∀ x y, P.lt x y ↔ Q.lt (f x) (f y)

def layers (n cut : ℕ) : OrderOn n where
  lt x y := x.val < cut ∧ cut ≤ y.val
  decLt := fun _ _ => inferInstance
  irrefl := by intro x h; exact (Nat.not_lt_of_ge h.2) h.1
  trans := by intro x y z h k; exact ⟨h.1, k.2⟩

def balanced (n : ℕ) := layers n (n / 2)

variable {n m s : ℕ}

abbrev Stats (n : ℕ) := Fin n → ℕ

def openCount (P : OrderOn n) (x y : Fin n) : ℕ :=
  Fintype.card {z : Fin n // P.lt x z ∧ P.lt z y}

def histogram (P : OrderOn n) : Stats n := fun k =>
  Fintype.card {xy : Fin n × Fin n //
    P.lt xy.1 xy.2 ∧ openCount P xy.1 xy.2 = k.val}

private def restrictEquiv {α β : Type*} {p : α → Prop} {q : β → Prop}
    (f : α ≃ β) (h : ∀ x, p x ↔ q (f x)) : Subtype p ≃ Subtype q where
  toFun x := ⟨f x, (h x).mp x.property⟩
  invFun y := ⟨f.symm y, (h _).mpr (by simpa using y.property)⟩
  left_inv x := Subtype.ext (f.symm_apply_apply x.val)
  right_inv y := Subtype.ext (f.apply_symm_apply y.val)

theorem histogram_iso {P Q : OrderOn n} (h : Iso P Q) : histogram P = histogram Q := by
  obtain ⟨f, hf⟩ := h
  have hcount (x y : Fin n) : openCount P x y = openCount Q (f x) (f y) :=
    Fintype.card_congr (restrictEquiv f (fun z => and_congr (hf x z) (hf z y)))
  funext k
  unfold histogram
  apply Fintype.card_congr
  apply restrictEquiv (f.prodCongr f)
  intro xy
  change (P.lt xy.1 xy.2 ∧ openCount P xy.1 xy.2 = k.val) ↔
    (Q.lt (f xy.1) (f xy.2) ∧ openCount Q (f xy.1) (f xy.2) = k.val)
  rw [hf, hcount]

/-- Polynomial at e = 1 as well. Natural subtraction in the exponents is
    harmless at k = 0,1 because the missing terms have zero coefficients. -/
noncomputable def weight (k : ℕ) (e : ℝ) : ℝ :=
  (1 - e)^k - 2 * (k : ℝ) * e * (1 - e)^(k - 1) +
    (Nat.choose k 2 : ℝ) * e^2 * (1 - e)^(k - 2)

noncomputable def score (v : Stats n) (e : ℝ) : ℝ :=
  ∑ k, (v k : ℝ) * weight k.val e

noncomputable def action (P : OrderOn n) (e : ℝ) : ℝ :=
  (n : ℝ) - 2 * e * score (histogram P) e

noncomputable def gap (v : Stats n) (e : ℝ) : ℝ :=
  score (histogram (balanced n)) e - score v e

def Minimum (P : OrderOn n) (e : ℝ) : Prop := ∀ Q, action P e ≤ action Q e
def Tied (P : OrderOn n) (e : ℝ) : Prop := action P e = action (balanced n) e

theorem action_sub (P : OrderOn n) (e : ℝ) :
    action P e - action (balanced n) e = (2 * e) * gap (histogram P) e := by
  unfold action gap
  ring

theorem compare_gap (P : OrderOn n) {e : ℝ} (he : 0 < e) :
    action (balanced n) e ≤ action P e ↔ 0 ≤ gap (histogram P) e := by
  have hp : 0 < 2 * e := by linarith
  calc
    _ ↔ 0 ≤ action P e - action (balanced n) e := sub_nonneg.symm
    _ ↔ _ := by
      rw [action_sub]
      constructor
      · intro h
        by_contra! hn
        exact (not_lt_of_ge h) (mul_neg_of_pos_of_neg hp hn)
      · exact mul_nonneg hp.le

theorem tied_gap (P : OrderOn n) {e : ℝ} (he : 0 < e) :
    Tied P e ↔ gap (histogram P) e = 0 := by
  have hp : 2 * e ≠ 0 := ne_of_gt (by linarith)
  unfold Tied
  rw [← sub_eq_zero, action_sub, mul_eq_zero]
  simp [hp]

structure Catalogue (n m s : ℕ) where
  rep : Fin m → OrderOn n
  row : Fin m → Fin s
  vector : Fin s → Stats n
  counts : ∀ i, histogram (rep i) = vector (row i)
  cover : ∀ P, ∃ i, Iso P (rep i)
  uniqueIndex : ∀ P i j, Iso P (rep i) → Iso P (rep j) → i = j

theorem min_of_rows (C : Catalogue n m s) {e : ℝ} (he : 0 < e)
    (signs : ∀ i, 0 ≤ gap (C.vector (C.row i)) e) : Minimum (balanced n) e := by
  intro P
  obtain ⟨i, hi⟩ := C.cover P
  apply (compare_gap P he).mpr
  rw [histogram_iso hi, C.counts]
  exact signs i

/-- Analytic obligations for each distinct statistics row. Division at an
    endpoint is unnecessary. The cofactor must be positive AT the endpoints too. -/
structure RootEvidence (C : Catalogue n m s) (a b : ℝ) where
  flat : Finset (Fin s)
  leftMult : Fin s → ℕ
  rightMult : Fin s → ℕ
  cofactor : Fin s → ℝ → ℝ
  factor : ∀ j e, e ∈ Set.Icc a b → gap (C.vector j) e =
    if j ∈ flat then 0 else
      cofactor j e * ((e-a)^(leftMult j) * (b-e)^(rightMult j))
  positive : ∀ j, j ∉ flat → ∀ e ∈ Set.Icc a b, 0 < cofactor j e

variable {C : Catalogue n m s} {a b : ℝ}

def RootHit (S : RootEvidence C a b) (j : Fin s) (e : ℝ) : Prop :=
  j ∈ S.flat ∨ (e = a ∧ S.leftMult j ≠ 0) ∨ (b = e ∧ S.rightMult j ≠ 0)

private theorem power_zero (x : ℝ) (k : ℕ) :
    x^k = 0 ↔ x = 0 ∧ k ≠ 0 := by
  by_cases hx : x = 0
  · subst x
    cases k <;> simp
  · simp [hx, pow_ne_zero k hx]

theorem row_nonneg (S : RootEvidence C a b) (j : Fin s) {e : ℝ}
    (h : e ∈ Set.Icc a b) : 0 ≤ gap (C.vector j) e := by
  rw [S.factor j e h]
  by_cases hf : j ∈ S.flat
  · simp [hf]
  · rw [if_neg hf]
    exact mul_nonneg (S.positive j hf e h).le
      (mul_nonneg (pow_nonneg (sub_nonneg.mpr h.1) _) (pow_nonneg (sub_nonneg.mpr h.2) _))

theorem row_zero (S : RootEvidence C a b) (j : Fin s) {e : ℝ}
    (h : e ∈ Set.Icc a b) : gap (C.vector j) e = 0 ↔ RootHit S j e := by
  rw [S.factor j e h]
  by_cases hf : j ∈ S.flat
  · simp [RootHit, hf]
  · simp only [if_neg hf, mul_eq_zero, ne_of_gt (S.positive j hf e h),
      false_or, power_zero, sub_eq_zero, RootHit, hf]

/-- Outside the proposed window the certificate supplies a strictly
    better representative at every admissible parameter (including e = 1). -/
def Exterior (C : Catalogue n m s) (a b : ℝ) : Prop :=
  ∀ e : ℝ, 0 < e → e ≤ 1 → e ∉ Set.Icc a b →
    ∃ i, gap (C.vector (C.row i)) e < 0

theorem exact_window (S : RootEvidence C a b) (out : Exterior C a b)
    {e : ℝ} (he : 0 < e) (h1 : e ≤ 1) :
    Minimum (balanced n) e ↔ e ∈ Set.Icc a b := by
  constructor
  · intro hmin
    by_contra hn
    obtain ⟨i, hi⟩ := out e he h1 hn
    have hg := (compare_gap (C.rep i) he).mp (hmin (C.rep i))
    rw [C.counts] at hg
    exact (not_lt_of_ge hg) hi
  · intro h
    exact min_of_rows C he (fun i => row_nonneg S (C.row i) h)

/-- A zero row can contain several different indices. Uniqueness here is
    only for the index of a GIVEN labelled order P. -/
theorem tie_types (S : RootEvidence C a b) (P : OrderOn n) {e : ℝ}
    (he : 0 < e) (h : e ∈ Set.Icc a b) :
    Tied P e ↔ ∃! i, Iso P (C.rep i) ∧ RootHit S (C.row i) e := by
  constructor
  · intro ht
    obtain ⟨i, hi⟩ := C.cover P
    have hz := (tied_gap P he).mp ht
    rw [histogram_iso hi, C.counts] at hz
    exact ⟨i, ⟨hi, (row_zero S _ h).mp hz⟩,
      fun j hj => C.uniqueIndex P j i hj.1 hi⟩
  · rintro ⟨i, ⟨hi, hit⟩, _⟩
    apply (tied_gap P he).mpr
    rw [histogram_iso hi, C.counts]
    exact (row_zero S _ h).mpr hit

theorem minimum_types (S : RootEvidence C a b) (P : OrderOn n) {e : ℝ}
    (he : 0 < e) (h : e ∈ Set.Icc a b) :
    Minimum P e ↔ ∃! i, Iso P (C.rep i) ∧ RootHit S (C.row i) e := by
  have hb := min_of_rows C he (fun i => row_nonneg S (C.row i) h)
  rw [← tie_types S P he h]
  constructor
  · intro hm
    exact le_antisymm (hm (balanced n)) (hb P)
  · intro ht Q
    exact le_trans (le_of_eq ht) (hb Q)

noncomputable def left7 : ℝ := (4 - Real.sqrt 6) / 10
noncomputable def right7 : ℝ := (5 + Real.sqrt 10) / 15

/-- The isolating intervals select the intended roots of the two quadratics. -/
theorem endpoints7 :
    (10 * left7^2 - 8 * left7 + 1 = 0 ∧ 0 < left7 ∧ left7 < 1/4) ∧
    (15 * right7^2 - 10 * right7 + 1 = 0 ∧ 1/3 < right7 ∧ right7 < 1) := by
  have h6 := Real.sq_sqrt (show (0 : ℝ) ≤ 6 by norm_num)
  have h10 := Real.sq_sqrt (show (0 : ℝ) ≤ 10 by norm_num)
  have h6lo : (2 : ℝ) < Real.sqrt 6 := by
    by_contra! h
    nlinarith only [h6, mul_nonneg (sub_nonneg.mpr h) (show 0 ≤ 2 + Real.sqrt 6 by positivity)]
  have h6hi : Real.sqrt 6 < (4 : ℝ) := by
    by_contra! h
    nlinarith only [h6, mul_nonneg (sub_nonneg.mpr h) (show 0 ≤ Real.sqrt 6 + 4 by positivity)]
  have h10lo : (0 : ℝ) < Real.sqrt 10 := by positivity
  have h10hi : Real.sqrt 10 < (10 : ℝ) := by
    by_contra! h
    nlinarith only [h10, mul_nonneg (sub_nonneg.mpr h) (show 0 ≤ Real.sqrt 10 + 10 by positivity)]
  unfold left7 right7
  constructor <;> constructor
  · nlinarith only [h6]
  · constructor <;> linarith
  · nlinarith only [h10]
  · constructor <;> linarith

theorem window7 {C7 : Catalogue 7 m s} (S : RootEvidence C7 left7 right7)
    (out : Exterior C7 left7 right7) {e : ℝ} (he : 0 < e) (h1 : e ≤ 1) :
    Minimum (balanced 7) e ↔ e ∈ Set.Icc left7 right7 :=
  exact_window S out he h1


/-! ## Eight-element endpoints and conditional window

    Both eight-element endpoints are the two roots of `15x² - 10x + 1`.
    The upper endpoint coincides with the seven-element upper endpoint. -/

noncomputable def left8 : ℝ := (5 - Real.sqrt 10) / 15
noncomputable def right8 : ℝ := (5 + Real.sqrt 10) / 15

/-- The isolating intervals `(0, 1/3)` and `(1/3, 1)` select the two roots of
    the same quadratic. Not yet accepted by Lean (proof text only). -/
theorem endpoints8 :
    (15 * left8^2 - 10 * left8 + 1 = 0 ∧ 0 < left8 ∧ left8 < 1/3) ∧
    (15 * right8^2 - 10 * right8 + 1 = 0 ∧ 1/3 < right8 ∧ right8 < 1) := by
  have h10 := Real.sq_sqrt (show (0 : ℝ) ≤ 10 by norm_num)
  have h10lo : (0 : ℝ) < Real.sqrt 10 := by positivity
  have h10hi : Real.sqrt 10 < (5 : ℝ) := by
    by_contra! h
    nlinarith only [h10, mul_nonneg (sub_nonneg.mpr h) (show 0 ≤ Real.sqrt 10 + 5 by positivity)]
  unfold left8 right8
  constructor <;> constructor
  · nlinarith only [h10]
  · constructor <;> linarith
  · nlinarith only [h10]
  · constructor <;> linarith

/-- Not yet accepted by Lean (proof text only). -/
theorem window8 {C8 : Catalogue 8 m s} (S : RootEvidence C8 left8 right8)
    (out : Exterior C8 left8 right8) {e : ℝ} (he : 0 < e) (h1 : e ≤ 1) :
    Minimum (balanced 8) e ↔ e ∈ Set.Icc left8 right8 :=
  exact_window S out he h1

/-! ## L1 statement

    This section STATES the paper theorem for n = 7 and n = 8 as
    propositions (`def ... : Prop`). Nothing in this section proves them.
    The only theorems here are small bridges (`dimMinimum_iff`,
    `windowClause_of_evidence`, `window7_clause`, `window8_clause`,
    `balanced7_layers`, `balanced8_layers`); the window bridges still take
    the certificate data `Catalogue`, `RootEvidence` and `Exterior` as
    hypotheses. -/

/-- The paper's action `A_e = S_2d / ħ = 4e · B_e`; `action` is `B_e`.
    Since `4e > 0` on the domain, both have the same minimizers
    (`dimMinimum_iff`, not yet accepted by Lean). -/
noncomputable def dimAction (P : OrderOn n) (e : ℝ) : ℝ := 4 * e * action P e

/-- `P` minimizes `A_e` over ALL strict partial orders on `Fin n`
    (no dimension restriction). -/
def DimMinimum (P : OrderOn n) (e : ℝ) : Prop :=
  ∀ Q : OrderOn n, dimAction P e ≤ dimAction Q e

/-- Not yet accepted by Lean (proof text only). -/
theorem dimMinimum_iff (P : OrderOn n) {e : ℝ} (he : 0 < e) :
    DimMinimum P e ↔ Minimum P e := by
  have hp : 0 < 4 * e := by linarith
  constructor
  · intro h Q
    by_contra! hlt
    have hq := h Q
    unfold dimAction at hq
    nlinarith [mul_pos hp (sub_pos.mpr hlt)]
  · intro h Q
    unfold dimAction
    exact mul_le_mul_of_nonneg_left (h Q) hp.le

/-- Layer index of the position `x` when `0, 1, 2, ...` is cut into
    consecutive blocks of the given sizes, bottom block first: the number of
    nonempty prefixes of `sizes` whose sum is at most `x`. -/
def layerIndex (sizes : List ℕ) (x : ℕ) : ℕ :=
  ((List.range sizes.length).filter
    (fun i => decide ((sizes.take (i + 1)).sum ≤ x))).length

/-- The complete layered order (ordinal sum of antichains) with the given
    layer sizes from bottom to top: `x < y` iff the layer of `x` is strictly
    below the layer of `y`. Used only with `sizes.sum = n`. -/
def ordinalSum (sizes : List ℕ) : OrderOn n where
  lt x y := layerIndex sizes x.val < layerIndex sizes y.val
  decLt := fun _ _ => inferInstance
  irrefl := fun _ => Nat.lt_irrefl _
  trans := fun _ _ _ h k => Nat.lt_trans h k

/-- `T_7 = (3,4)`: the file's `balanced 7` is the layered order `(3,4)`.
    Accepted by core Lean 4.35.0 only in a Mathlib-free copy (README.md). -/
theorem balanced7_layers :
    ∀ x y : Fin 7, (balanced 7).lt x y ↔ (ordinalSum [3, 4] : OrderOn 7).lt x y := by
  decide

/-- `T_8 = (4,4)`. Same check status as `balanced7_layers`. -/
theorem balanced8_layers :
    ∀ x y : Fin 8, (balanced 8).lt x y ↔ (ordinalSum [4, 4] : OrderOn 8).lt x y := by
  decide

/-- `P` is directed-isomorphic to one of the listed layered orders. -/
def IsLayeredType (P : OrderOn n) (types : List (List ℕ)) : Prop :=
  ∃ t ∈ types, Iso P (ordinalSum t)

/-- Window clause: `{e ∈ (0,1] | T_n minimizes A_e} = [L, U]`. -/
def WindowClause (n : ℕ) (L U : ℝ) : Prop :=
  {e : ℝ | 0 < e ∧ e ≤ 1 ∧ DimMinimum (balanced n) e} = Set.Icc L U

/-- Equality clause: all minimizing directed order types at `e = L`,
    throughout the open interior, at `e = U`, and at the domain endpoint
    `e = 1`. -/
def TypesClause (n : ℕ) (L U : ℝ)
    (atLeft inner atRight atOne : List (List ℕ)) : Prop :=
  (∀ P : OrderOn n, DimMinimum P L ↔ IsLayeredType P atLeft) ∧
  (∀ e : ℝ, L < e → e < U →
    ∀ P : OrderOn n, DimMinimum P e ↔ IsLayeredType P inner) ∧
  (∀ P : OrderOn n, DimMinimum P U ↔ IsLayeredType P atRight) ∧
  (∀ P : OrderOn n, DimMinimum P 1 ↔ IsLayeredType P atOne)

/-- Value clause: on the window the minimum is `A_e(T_n) = 4e(n - 2e M_n)`,
    and at `e = 1` the minimum of `A_1` over all orders is `v1`, attained by
    the layered order `w1`. -/
def ValueClause (n : ℕ) (L U : ℝ) (M : ℕ) (v1 : ℝ) (w1 : List ℕ) : Prop :=
  (∀ e ∈ Set.Icc L U, dimAction (balanced n) e = 4 * e * ((n : ℝ) - 2 * e * (M : ℝ))) ∧
  (∀ P : OrderOn n, v1 ≤ dimAction P 1) ∧
  dimAction (ordinalSum w1 : OrderOn n) 1 = v1

/-- The paper theorem for seven elements (statement only). -/
def L1_seven : Prop :=
  WindowClause 7 left7 right7 ∧
  TypesClause 7 left7 right7
    [[3, 4], [4, 3], [1, 3, 3], [3, 3, 1], [2, 3, 2]]
    [[3, 4], [4, 3]]
    [[3, 4], [4, 3], [1, 4, 2], [2, 4, 1]]
    [[2, 2, 3], [3, 2, 2], [1, 2, 2, 2], [2, 2, 2, 1]] ∧
  ValueClause 7 left7 right7 12 (-100) [3, 2, 2]

/-- The paper theorem for eight elements (statement only). -/
def L1_eight : Prop :=
  WindowClause 8 left8 right8 ∧
  TypesClause 8 left8 right8
    [[4, 4], [1, 4, 3], [3, 4, 1], [2, 4, 2]]
    [[4, 4]]
    [[4, 4], [1, 4, 3], [3, 4, 1], [2, 4, 2]]
    [[3, 2, 3]] ∧
  ValueClause 8 left8 right8 16 (-136) [3, 2, 3]

/-- The full paper theorem (statement only; not proved in this file). -/
def L1 : Prop := L1_seven ∧ L1_eight

/-- The window clause follows from certificate data (ASSUMED as hypotheses).
    Not yet accepted by Lean (proof text only). -/
theorem windowClause_of_evidence {C : Catalogue n m s} (S : RootEvidence C a b)
    (out : Exterior C a b) (ha : 0 < a) (hb : b ≤ 1) : WindowClause n a b := by
  ext e
  constructor
  · rintro ⟨he, h1, hm⟩
    exact (exact_window S out he h1).mp ((dimMinimum_iff _ he).mp hm)
  · intro h
    have he : 0 < e := lt_of_lt_of_le ha h.1
    have h1 : e ≤ 1 := le_trans h.2 hb
    exact ⟨he, h1, (dimMinimum_iff _ he).mpr ((exact_window S out he h1).mpr h)⟩

/-- Not yet accepted by Lean (proof text only). -/
theorem window7_clause {C7 : Catalogue 7 m s} (S : RootEvidence C7 left7 right7)
    (out : Exterior C7 left7 right7) : WindowClause 7 left7 right7 :=
  windowClause_of_evidence S out endpoints7.1.2.1 endpoints7.2.2.2.le

/-- Not yet accepted by Lean (proof text only). -/
theorem window8_clause {C8 : Catalogue 8 m s} (S : RootEvidence C8 left8 right8)
    (out : Exterior C8 left8 right8) : WindowClause 8 left8 right8 :=
  windowClause_of_evidence S out endpoints8.1.2.1 endpoints8.2.2.2.le

/-! ## Correspondence with the paper theorem

    Status words: PROVED = proof text is present in this file; it has NOT been
    accepted by Lean with Mathlib in this release (see README.md); STATED = a
    `Prop` is defined, no proof; ASSUMED = proof text present, but only under
    the certificate hypotheses `Catalogue`, `RootEvidence`, `Exterior`
    (likewise not yet accepted by Lean with Mathlib).

    | Paper clause                                   | Lean name                          | Status   |
    |------------------------------------------------|------------------------------------|----------|
    | strict partial orders on n points, any dim.    | `OrderOn n`                        | def      |
    | directed order isomorphism                     | `Iso`                              | def      |
    | ordinal sum of antichains `(a_1,...,a_s)`      | `ordinalSum`, `layerIndex`         | def      |
    | `T_n = (⌊n/2⌋, ⌈n/2⌉)`                         | `balanced n`; `balanced7_layers`,  | def;     |
    |                                                | `balanced8_layers`                 | PROVED   |
    | `I_k(P)`                                       | `histogram`, `openCount`           | def      |
    | `f_k`, polynomial incl. `e = 1`                | `weight` (natural-subtraction      | def      |
    |                                                | exponents; dropped terms have      |          |
    |                                                | zero coefficient)                  |          |
    | `B_e(P) = n - 2e Σ I_k f_k`                    | `action`                           | def      |
    | `A_e = 4e B_e`                                 | `dimAction`; same minimizers:      | def;     |
    |                                                | `dimMinimum_iff`                   | PROVED   |
    | `D_P`, `B_e(P) - B_e(T_n) = 2e D_P`            | `gap`, `action_sub`, `compare_gap`,| PROVED   |
    |                                                | `tied_gap`                         |          |
    | reduction to rows / zero rows                  | `min_of_rows`, `row_nonneg`,       | PROVED   |
    |                                                | `row_zero`, `exact_window`,        |          |
    |                                                | `tie_types`, `minimum_types`       |          |
    | `L_7, U_7` roots of `g`, `h` in isolators      | `left7`, `right7`, `endpoints7`    | PROVED   |
    | `L_8, U_8` roots of `h` in isolators           | `left8`, `right8`, `endpoints8`    | PROVED   |
    | window `= [L_n, U_n]` (with `Minimum`)         | `window7`, `window8`               | ASSUMED  |
    | window `= [L_n, U_n]` (with `A_e`, as a set)   | `window7_clause`, `window8_clause` | ASSUMED  |
    | window clause, unconditional                   | `WindowClause`, in `L1_seven`,     | STATED   |
    |                                                | `L1_eight`                         |          |
    | minimizers at `L_n`, interior, `U_n`, `e = 1`  | `TypesClause`, `IsLayeredType`     | STATED   |
    | minimum `4e(n - 2e M_n)` on the window         | `ValueClause` (first conjunct)     | STATED   |
    | `min A_1 = -100` (n=7), `-136` (n=8)           | `ValueClause` (2nd, 3rd conjuncts) | STATED   |
    | whole theorem                                  | `L1_seven`, `L1_eight`, `L1`       | STATED   |

    Not claimed here: the minimizers on the open exterior `(0, L_n)` and
    `(U_n, 1)`. The certificate (`Catalogue`, `RootEvidence`, `Exterior`)
    is not contained in this file; `L1` is not proved. `histogram` indexes
    `k` over `Fin n`; the entry `k = n - 1` is always zero, so this matches
    the paper's range `0 ≤ k ≤ n - 2`. -/

namespace Attack

-- One bottom / two tops, and its dual.
abbrev fork := layers 3 1
abbrev cofork := layers 3 2

theorem same_vector : histogram fork = histogram cofork := by
  funext k
  fin_cases k <;> decide

theorem distinct_types : ¬ Iso fork cofork := by
  rintro ⟨f, hf⟩
  have h₁ := (hf 0 1).mp (by decide)
  have h₂ := (hf 0 2).mp (by decide)
  change (f 0).val < 2 ∧ 2 ≤ (f 1).val at h₁
  change (f 0).val < 2 ∧ 2 ≤ (f 2).val at h₂
  have hb₁ := (f 1).isLt
  have hb₂ := (f 2).isLt
  have hc : f 1 = f 2 := Fin.ext (by omega)
  exact (by decide : (1 : Fin 3) ≠ 2) (f.injective hc)

theorem missed_type (e : ℝ) :
    ¬ (∀ P : OrderOn 3, Tied P e → Iso fork P) := by
  intro onlyFork
  apply distinct_types
  apply onlyFork cofork
  change action cofork e = action fork e
  unfold action
  rw [same_vector]

end Attack

#print axioms histogram_iso
#print axioms action_sub
#print axioms compare_gap
#print axioms tied_gap
#print axioms min_of_rows
#print axioms row_nonneg
#print axioms row_zero
#print axioms exact_window
#print axioms tie_types
#print axioms minimum_types
#print axioms endpoints7
#print axioms window7
#print axioms endpoints8
#print axioms window8
#print axioms dimMinimum_iff
#print axioms balanced7_layers
#print axioms balanced8_layers
#print axioms windowClause_of_evidence
#print axioms window7_clause
#print axioms window8_clause
#print axioms Attack.same_vector
#print axioms Attack.distinct_types
#print axioms Attack.missed_type

end BilayerWindow
