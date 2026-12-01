# The sharing idea meets the Brent presentation: a structural limit, and the F5 encoder it produced (claims.md Item 43)

The limit (structural, measured). Item 40's encoder
feeds on repeated signed pairs of monomials. In the
entry presentation of a Brent system there are none:
a monomial (t, p, q, s) — term t, factor entries p, q,
s — occurs in exactly one equation (the (p, q, s)
output entry's equation is the only one containing it),
and two monomials co-occur in at most one equation. So
no signed pair can ever repeat, for any rank, any
field, any repair shape. Measured on the mod-5 repair
instance C1 (below): distinct monomials D = occurrences
= 2,916 (multiplicity exactly 1.0); all 4,374 signed
pairs at frequency 1; the greedy DAG extraction of
Item 40 finds **0 nodes** (adders 2,187 → 2,187). The
full 22-term system is identical in kind (16,038 =
16,038; 168,399 pairs, all frequency 1). The repetition
in a Brent system lives one level down: the entry-pair
products UV / UW / VW recur at frequency exactly 9
(C1: 324 distinct / 2,916 occurrences).

The encoder (repair-sharing, over F5). Built at that
level, reusing the original F5 encoder's own gadgets:

- *Folding*: monomials of frozen terms are folded into
  the equation's right-hand-side residue (exact integer
  fold), so a repair instance pays only for its free
  terms.
- *Sized pin*: the mod-5 summation pin's slack and width
  are computed from the free-term count F instead of the
  full system's worst case (at F = 22 the constants
  reproduce the original encoder's exactly: slack 36,
  width 10).
- *Entry-pair sharing*: each (U·V) magnitude product and
  sign XOR is built once per (t, p, q) and shared over
  the 9 values of s.
- The Item 40 addition DAG is imported unchanged — and
  extracts nothing here, per the limit above.

Sizes (emitted CNFs, measured).

| instance | encoder | vars | clauses |
|---|---|---|---|
| full-22 (target T) | naive | 1,955,503 | 6,672,268 |
| full-22 | repair-sharing (pair sharing only) | 1,670,383 | 5,717,116 |
| C1 | naive (= full system + assumptions) | 1,955,503 | 6,672,268 |
| C1 | folded + sized pin, no pair sharing (ablation) | 403,462 | 1,378,027 |
| C1 | **repair-sharing (all three)** | **351,622** | **1,204,363** |

Attribution for C1 (clauses): folding + pin sizing
6,672,268 → 1,378,027 (−79%); pair sharing a further
−12.6% (−173,664 clauses); the addition DAG 0%
everywhere in this family. On the full-22 system, where
folding does not apply, pair sharing alone gives
−14.3% clauses.

The instance C1. A planted calibration instance of
repair shape: terms 0..17 of a planted rank-22 scheme
over F5 (built against its own target tensor) forced,
terms 18..21 free (108 entries). A solution exists by
construction; its role is calibration and measurement,
not a statement about ⟨3,3,3⟩.

Validation (all PASS).

- Field: the entry gadget is bijective onto {−2, …, 2}
  with exactly the right excluded combinations; both
  monomial paths agree on all 125 value triples; the
  generalised pin agrees with the mod-5 rule and with
  the original encoder's pin on all 1,765 test cases,
  plus rule-agreement at F ∈ {1, 2, 4, 5}.
- Plant: the forced plant satisfies the C1 CNF with
  0 unsatisfied clauses, extraction identical to the
  plant, assembly exact (0/729); a flipped target makes
  the forced plant UNSAT with assembly wrong = 1.
- Equivalence: DAG evaluation ≡ direct integer
  evaluation on 250 seeded assignments × all 729
  equations (0 mismatches); a synthetic repeated-pair
  system exercised 51 real DAG nodes, 200/200.
- Decide: both toy-stage verdicts reproduced (UNSAT
  agreeing with the flattening decider; SAT with exact
  assembly). Bonus: a two-free-term planted variant
  (C1-2free) was decided by free search — SAT in
  145.7 s, the completion found differing from the
  plant's own terms. C1's own free search returned no
  conclusion (recorded as such) — now on a 5.5× smaller
  CNF than the earlier attempt.

Status of the real targets. The encoder's attack queue
— calibration first, then the frozen-Laderman instances
LAD-18/4 (Laderman terms 0..17 reduced mod 5 frozen;
asks whether the residual of terms 18..22 has rank ≤ 4
over F5) and LAD-17/5 (terms 0..16 frozen; rank ≤ 5) —
is in flight at the time of this release. **No verdict
on any ⟨3,3,3⟩ instance over F5 is claimed in this
release.** A future UNSAT on a LAD instance would scope
to its frozen subset only; it would not by itself
decide rank over F5.

Source: `code/f5_share.py` (archived as run; see the
Verify section of the README).
