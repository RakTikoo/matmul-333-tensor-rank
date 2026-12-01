# The S3 free-5 instance: decided (claims.md Item 35)

The instance. Seed: Laderman's rank-23 scheme with term 2
dropped — a 22-term state over ℚ, wrong at exactly one entry,
(8,8,8) (campaign seed file `laderman_r22_wrong1.json`). The
instance frees the five terms {2, 3, 4, 8, 9}, freezes the
rest, and lets the freed terms' entries range over
{−3, …, 3}. A solution would be a rank-22 scheme over ℚ
agreeing with the seed outside the freed terms.

The split. The instance's symmetry (the S3 action on the
instance) partitions the search into 780 orbit
representatives covering 63,915 exact cases; deciding a
representative decides its whole orbit.

The encoder. Bit-blasted bounded-integer CNF
(sign-magnitude entries, gate-level schoolbook multipliers,
two's-complement adder trees; every gate output fully
defined by its inputs). Soundness direction: every integer
solution induces a CNF model, so CNF UNSAT implies system
UNSAT; every SAT would be extracted, exactly self-checked,
and re-judged by the exact rational verifier. The free-5
systems measure 393,886 variables / 1,348,894 clauses. This
instance had previously defeated the SMT (integer)
encoding outright: 0 of 780 representatives decided in an
8-hour session.

The verdict. 780/780 orbit representatives UNSAT —
63,915/63,915 exact cases UNSAT, 0 SAT, 0 UNKNOWN,
0 ABORTED. Session wall 2,890.4 s; total solver time
1,187.6 s; slowest representative 3.0 s. The encoder's
planted controls (gates B/C) returned SAT in the same run,
and gate A was reproduced.

Provenance, stated plainly. This session wrote no
cumulative outcomes artefact. The tally is the kernel's
printed summary together with its complete per-orbit batch
enumeration — 39 batches covering queue positions 0–779,
every per-orbit line UNSAT — corroborated by the harvested
bundle's final-batch artefacts. We record the provenance
because it is weaker than the artefact-written standard
the rest of this release's fleet verdicts meet; the
enumeration itself is complete and line-by-line.

Scope. This seed, this free set {2, 3, 4, 8, 9}, this
coefficient set {−3, …, 3}, over ℚ. The same seed at other
free sets (Item 36 frees four terms over the halves), and
other seeds, are separate fronts.
