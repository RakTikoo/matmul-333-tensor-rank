# The translation-C3×C3 family over F3 is decided: 68/68 UNSAT (claims.md Item 41)

The ansatz. Item 31's census found exactly one
positive-margin symmetric instance: the translation
action of C3×C3 (type P1). In the Wave 84 parametrisation
used throughout, a rank-22 decomposition over F3
invariant under this action is specified by how its 22
terms distribute over the group's orbit species; the
possible distributions are the family's 68 *partitions*,
each an exact CNF system over F3 (81 pivot equations).
Deciding all 68 decides the ansatz.

The campaign against it.

| stage | encoder | result |
|---|---|---|
| first CNF runs | standard | 2/68 decided (p3, p32); heads no-conclusion at 1,800 s |
| fleet run | standard | 65/68 UNSAT; the counting-favoured heads fell (p0 1,300.5 s, p1 488.7 s, p2 534.5 s); tail p53/54/55 no-conclusion at 1,800 s |
| tail runs | standard, then multi-threaded | p53/54/55 no-conclusion at 9,000 s each, both configurations |
| cube campaign (session 1) | standard | 101 cubes of p53 attempted, 0 decided at 300 s caps |
| capacity test (Item 38) | — (proof-level) | 43/68 excluded by capacity violations, all inside the CNF-decided set |
| tail attack | **sharing (Item 40)** | **p53/54/55 DECIDED UNSAT — tally 68/68** |

The tail decision, twice over per partition. In the
attack session (verdicts artefact-written; gates:
plant checks on all three partitions, planted solve
SAT + MATCH, both decide controls reproduced, cube
smoke UNSAT — all PASS):

| partition | monolithic | cubes | local re-run (fresh process) |
|---|---|---|---|
| p53 | UNSAT, 4.7 s (5,612 vars / 32,752 cl) | 243/243 UNSAT (walls 0.2 / 1.1 / 5.3 s min/med/max) | UNSAT, 25.9 s |
| p54 | UNSAT, 4.7 s (5,642 / 33,325) | 243/243 UNSAT (0.2 / 1.1 / 5.8 s) | UNSAT, 25.6 s |
| p55 | UNSAT, 4.3 s (5,642 / 33,325) | 243/243 UNSAT (0.2 / 1.1 / 5.2 s) | UNSAT, 38.7 s |

Totals for the session: 729/729 cubes UNSAT, 0 SAT,
0 no-conclusion, 0 not-attempted, 0 emit errors. A
partition counts as decided only under the stated rule
(monolithic UNSAT, or all 243 cubes UNSAT); each tail
partition satisfies both. No target SAT occurred
anywhere, so there was no candidate scheme to re-judge.
Machine-readable tail records: `data/p1-tail-records.json`.

What made the tail fall. Not more compute — the same
partitions had absorbed 9,000 s caps without a verdict.
The presentation analysis (Item 39) showed the standard
encoder's cost driver was presentation, not content;
the sharing encoder (Item 40) prices distinct monomials,
and under it the tail's monolithic solves take seconds.

Scope. This closes the translation-C3×C3 equivariant
ansatz over F3 in the Wave 80/84 parametrisation
(largest-character-box representatives). The named
smaller-box residual is a different parametrisation and
stays open. Rank 22 over F3 in general — other ansätze,
and unstructured schemes — is untouched, as is rank 22
over ℚ.
