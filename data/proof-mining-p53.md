# Proof-mining the p53 refutation: the obstruction is diffuse (claims.md Item 42)

The question. Item 41's tail fell in seconds under the
sharing encoder. A fast machine refutation invites the
next question: is there a small, human-readable reason
partition 53 is impossible — a subset of its 81 pivot
equations that is already contradictory?

Method. Deletion mining at equation granularity, over a
provenance-instrumented replica of the sharing encoder
verified clause-for-clause identical to the original for
p53 (5,612 variables / 32,752 clauses; clause provenance:
struct 82, symmetry-breaking 1,278, monomial gadgets
12,996 over 684 monomials, DAG-node gadgets 13,860 over
630 nodes, equation clauses 4,536). A subsystem keeps an
equation set's clauses plus every gadget used
transitively by it, so subsystem SAT ⟺ symmetry-breaking
∧ kept equations. Sanity gates: the full system re-solved
UNSAT fresh; three planted-right-hand-side subsystems
returned SAT; the certified essentials alone returned
SAT. Timeouts throughout were recorded as NO CONCLUSION,
never as minimality evidence. Sources (the encoder and
its base) untouched.

The deletion, in four phases.

| phase | instrument | outcome |
|---|---|---|
| 1 | clause-dropping from 81, cap 300 s | 13 removed {1–8, 11–15}; essentials {0, 9, 10} |
| 2 | solver assumption core over the remaining 68 | core of 61; 7 joint removals {17, 28, 31, 34, 55, 58, 61} |
| 3 | dropping over the 61, cap 600 s | removed {16, 22, 23}; essentials {18, 19, 20}; 9 tests no-conclusion |
| 4 | second solver (CaDiCaL), cap 1,500 s | equation 21 removed; block tests recorded |

Final accounting (all 81 equations; sums check).

- Removed, certified: **24** (17 individually, 7 jointly).
- In the core, certified essential (removal tested,
  returns SAT): **6** — {0, 9, 10, 18, 19, 20}.
- In the core, removal untested (every test timed out):
  **9** — {24, 25, 26, 27, 29, 30, 32, 33, 35}.
- In the core, never individually tested: **42**.

The core. **57 equations, 27,486 clauses (84% of the
full CNF)** — re-solved UNSAT standalone in a fresh
worker process, and independently UNSAT by the second
solver during phase 4. Minimality is certified only for
the 6 essentials; 57 is a deletion-path *upper bound* on
the true minimal core, not the minimum. The core file
ships as `data/core_p53.json` (per-equation status for
all 81).

Pattern analysis. The core shows no localisable
structure: the C3×C3 action on its pivots is free (the
core's pivots form an exact orbit transversal, so
orbit-closure says nothing); species profiles are
uniform across equations; all three monomial bands
(76/52/36) are represented; and there is **no resemblance
to the Item 38 capacity obstructions** — the refutation
does not localise to any subspace, species, or small
equation set.

One regularity was observed among the 30 individually
decided equations: writing a pivot as e = 9q + r
(q = B-entry index, r = C-entry index), status is
predicted 30/30 by the rule *r ≤ q ⟹ essential,
r > q ⟹ removable*; the certified essentials are exactly
the lower-triangular corner {(q, r) : q ≤ 2, r ≤ q}, and
all three right-hand-side-1 support pivots {0, 10, 20}
are essential. **This is recorded as a conjecture, not a
result**: rows q = 4, 5, 7, 8 are entirely untested (a
global rule would imply a 45-equation triangular core —
the named successor test), the three apparent r ≤ q
counterexamples are joint removals only, and the rule's
predicted essentials {27, 29, 30} timed out in tests
where every certified essential decided in seconds. It
appears in this data file only, labelled as here; it is
not among the claims of this release.

Not run. Partitions 54 and 55 were not mined (the p53
deletion did not complete quickly on the throttled
machine used; the drivers are partition-generic). No
DRAT proof was produced: the solver used exposes no
proof-logging interface, and no proof-size number is
claimed.
