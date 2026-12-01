# Presentations of the P1 systems: what re-basing can and cannot buy (claims.md Item 39)

Setting. The P1 equivariant systems over F3 (Item 41)
reach the CNF builder as a set of pivot equations whose
cost drivers are the *distinct monomials* and their
*occurrences*. This item measures what changing the
presentation — the equation basis, the transversal, the
character boxes, the box bases — can do to those counts.
Presentation counts only; no satisfiability content.

What is fixed. The distinct-monomial set is determined
by the species multiset and the box bases alone:

- Transversal choice is irrelevant (confirmed
  computationally; fix-coordinate forms give identical
  counts).
- The monomial set is invariant over all equation bases:
  on partition 32, the pivot set, a reversed-order
  information set, and the full 729-equation system give
  the identical 846 distinct monomials.
- The standard presentation *saturates* the species
  bound Σ d1·d2·d3 on every partition measured:
  1,008 (p0) / 846 (p32) / 1,494 (p53) / 1,548 (p54) /
  1,548 (p55) distinct monomials. It is monomial-maximal.
- Character-box refinement is void in characteristic 3:
  a 3-group in characteristic 3 has only the trivial
  simple module, so boxes are forced to be full fixed
  loci. (Smaller boxes are a different ansatz family —
  the named residual — not an equivalent presentation.)
- Random GL box bases leave the distinct count unchanged
  (saturation is generic) and explode the CNF past
  1.1M clauses.

What a basis change inside the boxes buys. Difference
(nilpotent-adapted) bases cut the distinct count through
the characteristic-3 norm collapse:

| partition | standard distinct | difference distinct | change |
|---|---|---|---|
| p53 | 1,494 | 684 | −54.2% |
| p54 | 1,548 | 711 | −54.1% |
| p55 | 1,548 | 711 | −54.1% |
| controls (p0, p32) | 1,008 / 846 | — | −48% |

The per-slot counts match the hand-derived
coupling-matrix prediction exactly (generic slot 324,
size-3 slot 54, singleton 9). Equivalence of the two
presentations is validated three ways: identical fixed
loci (proof), the transport identity byte-exact on p32
and p53, and the plant check passing under the new
bases.

The catch. The standard CNF builder prices occurrences
as well as distinct monomials (≈ 19·distinct +
18·(occurrences − 81) clauses), and the difference bases
raise occurrences on p53 from 1,782 to 3,852 (2.16×).
Measured result: the difference presentation under the
standard builder is *larger* — 10,778 variables /
82,396 clauses against 9,878 / 60,526. Partial
adaptations are worse. The 54%-smaller presentation pays
only under an encoder whose cost tracks distinct
monomials. That encoder is Item 40.
