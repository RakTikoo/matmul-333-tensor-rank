# The sharing encoder: one addition DAG for all equations (claims.md Item 40)

The method. Equivariant decomposition systems present
hundreds of equations over a shared monomial set. A
per-occurrence encoder pays for every occurrence of
every partial sum. This encoder instead sums *all*
equations through one shared addition DAG: greedy
multi-level common-subexpression extraction over signed
monomials (negation is free in the encoding; pairs are
canonicalised up to a global sign), each extracted pair
becoming one shared adder node reused by every equation
that contains it. The encoding's cost then tracks the
number of *distinct* monomials and shared pairs, not
occurrences. Same pivot equations, same symmetry-breaking
and value gadgets as the campaign's standard encoder —
only the summation structure changes.

Why it pays here. In the P1 difference presentation
(Item 39), pair frequencies are orbit-structured:
14,094 pairs occur exactly 3 times and 2,079 exactly 9
times (the C3×C3 orbit sizes). On partition 53, greedy
extraction collapses 3,771 chain adders to 873 via 630
shared nodes.

Sizes (emitted CNFs).

| partition | standard encoder | difference-naive | sharing encoder |
|---|---|---|---|
| p53 | 9,878 vars / 60,526 cl | 10,778 / 82,396 | **5,612 / 32,752** |
| p54 | 9,935 / 61,018 | 10,997 / 84,805 | **5,642 / 33,325** |
| p55 | 9,935 / 61,018 | 10,997 / 84,805 | **5,642 / 33,325** |
| p32 | — | — | 4,244 / 23,789 |
| p3 | — | — | 4,544 / 26,256 |

Validation (all PASS, on partitions {0, 3, 32, 53}).

- Equivalence: DAG evaluation ≡ direct polynomial
  evaluation at all 81 pivots, 200 seeded assignments
  per partition.
- Plant check: the normal-form plant satisfies every
  clause under solver-independent functional evaluation
  (0 unsatisfied).
- Planted solves: fully-free planted instances return
  SAT, and the extracted witnesses assemble independently
  to the planted target (MATCH), 0.7–7.6 s.
- Decide controls: partitions of known verdict are
  re-decided in agreement — p32 UNSAT in 1.9 s (standard
  encoder: 115.9 s) and p3 UNSAT in 2.8 s (standard:
  490 s).

Second application: the cyclic GF(9) instance. The same
construction encodes the campaign's GF(9) cyclic
rank-22 instance (GF(9) = F3[ω]/(ω² + 1); 6 Φ-orbits +
4 fixed terms; 396 digit unknowns in {−1, 0, 1}; 1,458
component equations). Its monomial structure is again
orbit-shaped: 39,048 distinct monomials, 125,064
occurrences (multiplicity 3.20); pair frequencies
1,747,872 at exactly 3, 20,160 at 6, 108 at 1; extraction
yields 38,664 shared nodes. Emitted CNF: **273,084
variables / 1,596,826 clauses**, against 748,260 /
4,604,458 for the naive per-occurrence expansion
(2.74× / 2.88× smaller). Gates: the encoder's field
tables agree with the instance's own arithmetic on all
81 × 81 pairs and all 531,441 triple products;
substitution agrees with the independent assembler on
19,032/19,032 component values; the planted-control
package passes on the strongest controls this instance
admits (it has no known rank-22 plant of its own shape:
the ⟨2,2,2⟩ witnessed shape passes the full package, and
the ⟨3,3,3⟩ planted check satisfies all 1,596,826
clauses).

Status of the GF(9) instance: OPEN. A planted free solve
and a true-instance smoke run both returned no
conclusion at 600 s — recorded as solver-strength data,
not as evidence about the instance. A fleet attack on
the instance (monolithic, then 243 cubes) is in flight
at the time of this release; no verdict is claimed here.

Source: `code/p1cnf_share.py` and `code/gf9_share.py`
(archived as run; see the Verify section of the README).
We describe the encoder as a method we built and
validated; we claim no priority for it.
