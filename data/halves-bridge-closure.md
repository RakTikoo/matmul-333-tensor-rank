# The denominator hunt: the halves bridge is closed (claims.md Item 36)

The instance. The same 22-term wrong=1 seed as Item 35
(Laderman's scheme with term 2 dropped; wrong only at
(8,8,8)). The seed has exactly 22 columns and no zero term
(checked), so a solution of the instance would be a
rank-22 decomposition over ℚ. The instance frees the four
terms {2, 3, 4, 9} and lets their entries range over
{0, ±1, ±1/2} — halves allowed. The covering-parity split
gives 213 cases.

Why this instance matters. Over F2 the rank of ⟨3,3,3⟩ is
now known to be exactly 23 (see "What this is not" in the
README), so any rank-22 scheme over ℚ must use genuine
denominators — and a valuation argument sharpens this:
some term must have negative total 2-adic valuation, i.e.
denominators divisible by 2 are unavoidable. The halves
are the first rung of that denominator ladder: this
instance asks whether halves suffice at this seed and
free set.

The verdict. 213/213 cases decided UNSAT, 0 SAT:

| route | cases | record |
|---|---|---|
| SMT sessions (integer encoding) | 57 UNSAT | session artefacts |
| CNF sample (evenly spaced picks) | 6 UNSAT | gate log, all PASS |
| CNF session (the 150 remaining) | 150 UNSAT | artefact-written verdict lines, 0 SAT / 0 NC / 0 ERROR |

The CNF route is the Item 35 architecture adapted to the
halves (277,969 variables / 950,469 clauses); its gates —
a known-UNSAT case reproduced, and a planted control
returning SAT and verifying exactly at rank 23 — passed
before the main queue, in local validation and again
in-session.

Scope. This seed, this free set {2, 3, 4, 9}, coefficients
in {0, ±1, ±1/2}, over ℚ. Within this campaign this is the
first fully decided exclusion over ℚ whose coefficient set
is not restricted to integers. Thirds and deeper
denominators at this seed, and halves at other free sets
or seeds, remain open.
