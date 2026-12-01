# A capacity table over F3: points and lines, all bounds one-sided (claims.md Item 38)

The lemma. For a subspace S of the first-factor space
A = M3(F3) (dimension 9), let T_S be the quotient tensor
(π_S ⊗ 1 ⊗ 1)(T) and R(T_S) its rank over F3. In any
rank-r decomposition of T over F3, the terms whose first
factor lies outside S decompose T_S, so

    #{terms s : a_s ∈ S} ≤ r − R(T_S),   cap(S) := 22 − R(T_S) at r = 22.

(Duality R(T_S) = R(T restricted to the annihilator of S)
was derived and verified numerically, 8/8.) This is the
substitution method's capacity, in the form used by the
2026 F2 work; our contribution is the computed table.

The table. Every point and every line of A, grouped into
symmetry orbits (sandwich action plus transpose), each
class certified a single orbit by exact stabiliser
enumeration:

| spaces | count | orbits | certified bound | exact value |
|---|---|---|---|---|
| points | 9,841 | 3 (generator ranks 1, 2, 3) | cap ≤ 7 | OPEN in [0, 7] |
| lines | 8,069,620 | 14 | cap ≤ 7 | OPEN in [0, 7] |

No capacity is exact. The upper-bound route is vacuous
everywhere: projecting our banked rank-23 schemes (both
verified to assemble T exactly over F3) never puts two
first factors in any tested space — a global control
confirms no point contains ≥ 2 first factors of either
scheme — so the trivial upper bound is the best known,
and closing an entry would need an exact rank for the
quotient tensor (a rank-15 decomposition of T_S would
prove cap = 7).

What the bounds rest on. The certified direction uses an
explicit ⟨2,3,3⟩ subtensor inside each quotient (verified
by direct tensor comparison) together with
R_F3(⟨2,3,3⟩) = 15 — Wang (2026), a literature leaf,
labelled as such here and wherever the table is used.
In-house routes alone are weaker: our substitution
machine certifies R_F3(⟨2,3,3⟩) ≥ 10, giving point
capacities ≤ 10 and plane capacities ≤ 12 without the
literature leaf. All seven controls passed, including
exact reproduction of the earlier substitution
certificate (Item 32) and both schemes assembling T over
F3. One disclosure: a control for the sandwich action
initially failed because the *test* paired the transform
with the wrong partner actions; the instrument was
untouched, the corrected test passes.

The family tests. Forcing: in the P1 family (Item 41),
each species' first factors are confined to a named box —
the point span(J) or one of four planes D+, RC, CC, D− —
and each of those five spaces also has cap ≤ 7 by the
same route (a labelled extension of the table). A
partition whose species counts force more than 7 first
factors into any of the five is excluded at rank 22 over
F3: **43 of the 68 partitions** violate (violation counts
by space: CC 17, RC 17, D+ 15, D− 15, J 5; partitions can
violate several). All 43 lie inside the set the CNF
search had already decided — the table is an independent,
proof-level confirmation of those exclusions, not new
territory. 15 of the 43 survive on in-house bounds alone;
the rest use Wang's 15. Against the S4 family the test
excludes 0 of 76 — the consistency direction: no false
exclusion.

The blind spot, stated plainly. The three partitions
that were still open when the table was built (53, 54,
55) force at most 4 first factors into every tested
space. Point and line capacities are structurally blind
to them; they were decided by the sharing encoder
(Item 41), not by this table. Sharper routes are named
in our record (joint two-subspace capacities; exact
capacities for the larger line classes) and neither is
claimed here.

Raw data: `data/capacity_data.json` (the campaign's
capacity artefact, byte-for-byte).
