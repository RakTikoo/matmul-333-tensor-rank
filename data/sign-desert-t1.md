# The T1 sign-desert test, complete at Laderman scope (claims.md Item 37)

The question. Item 24's census found that every unit term
in the banked schemes and in the complete
Heule–Kauers–Seidl population is positive, with exactly
one exception — and that every on-support unit-residual
near-miss state has residual +E_e. Is that one-signedness
a property of the schemes, or an artefact of how the
states were found? T1 tests it directly: take Laderman's
rank-23 scheme over ℚ, force one of its five positive
unit terms to be negative, and ask whether re-choosing a
freed set of terms can repair the scheme — a success
would be a rank-23 scheme over ℚ containing a negative
unit term.

The rounds, all UNSAT.

| round | coefficients | scope | verdict |
|---|---|---|---|
| 1 | {0, ±1} | 15 instances | 15/15 UNSAT |
| 2 | {0, ±1, ±2} | 7 instances | 7/7 UNSAT |
| 3 (instance i3) | {−3, …, 3} | free set {3, 4, 5, 6, 7}, 64,045 cases | 64,045/64,045 UNSAT, 0 SAT |

Round 3's verdicts are artefact-recorded (two sessions:
34,100 cases, then the remaining 29,945, case numbers
unique and covering the full range). Rounds 1–2 are
recorded per instance in the campaign's outcomes files,
with a recovery batch re-running exactly the three
instances an interruption had cut — every verdict from a
complete instance line.

Conclusion, at its scope. No rank-23 scheme over ℚ in
any of these instances contains a negative unit term. At
Laderman scope the sign desert is structural for these
repair shapes, not finder bias.

Not covered. The same forced-negative test in the
atypical region — states reached by descent from
zero-unit-term parents, where the campaign's annealing
floor is known to differ (wrong = 3 rather than 5) — has
not been run. It is a separate front, and nothing here
bears on it.
