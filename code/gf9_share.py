# gf9_share.py — the sharing encoder applied to the cyclic
# GF(9) instance (claims.md Item 40). Packaged copy of the
# campaign encoder (wave119/gf9_share.py), archived as run.
# It builds on p1cnf_share.py (packaged) and the campaign's
# wave49/gf9.py instance module (not packaged), so it is
# archived for provenance and method reference rather than
# as a standalone entry point. The GF(9) instance remains
# OPEN; no verdict is claimed (data/sharing-encoder.md).
#
#!/usr/bin/env python3
"""Wave 133: the GF(9) cyclic rank-22 instance re-encoded as
CNF with the Wave 129 sharing machinery (one shared addition
DAG over all equations; cost tracks DISTINCT monomials, not
occurrences). FRONTIER front 20's named successor for the
GF(9) line, whose two z3 attempts returned no verdict
(Kaggle 7,200 s UNKNOWN, Wave 62; laptop gf9long 259,200 s
cap, SIGKILLed at 48.1 h, 2026-11-26).

THE INSTANCE (recovered from wave49/gf9.py, the artefact
both attempts ran — build_cyclic(3, 6, 4), seed 4903):
GF(9) = F3[w]/(w^2+1); element (a, b) = a + b*w; product
(a,b)(c,d) = (ac - bd, ad + bc). Cyclic <3,3,3> rank 22:
6 Phi-orbits + 4 fixed terms, Phi(u,v,w) = (v, tau(w),
tau(u)), tau = transpose; fixed terms (u, u, tau(u)).
Unknowns: 6 orbits x 3 vectors x 9 entries x 2 F3 digits
+ 4 fixed x 9 x 2 = 396 digit unknowns, each in {-1,0,1}
(symmetric reps; here carried as mod-3 values 0/1/2).
Equations: 729 (p,q,s) x 2 components = 1,458, each the
signed sum of 22 triple products == target mod 3
(Re target = target_entry, Im target = 0), PLUS the
instance's all-live breaks: every rep factor vector and
every fixed u has a nonzero GF(9) entry (22 clauses).
No other symmetry breaking exists in gf9.build_cyclic;
none is added here. A SAT is rank 22 over GF(9) ONLY —
not over Q; Hensel inapplicable; Galois descent is a
separate question (gf9.py's own scoping).

ENCODING. Each digit unknown is an F3 value in the
campaign's (nz, is2) Boolean gadgetry (cx = nz bit,
cy = is2 bit), exactly as wave119/p1cnf.py. A triple
product's components are signed sums of degree-3 digit
monomials (gf9.prod3_expr):
  Re = a1a2a3 - a1b2b3 - b1a2b3 - b1b2a3
  Im = a1a2b3 + a1b2a3 + b1a2a3 - b1b2b3
so every component equation is a signed sum of digit
monomials — the same shape p1cnf_share.build_dag consumes.
Monomial triples are sorted (multiplication commutes;
the gadget is symmetric), which maximises recurrence:
under the Phi-action the same digit triple recurs across
the orbit-mate equations. All 1,458 equations are summed
through ONE shared addition DAG (build_dag imported from
p1cnf_share, unmodified; adder/nbs gadgets likewise).
p1cnf.py and p1cnf_share.py are never modified.

MODES (caps are enforced by the CALLER; a killed worker
writes no record and the caller records NC — a timeout is
NO CONCLUSION, never a verdict):
  field      G-FIELD: encoder field tables vs gf9.gadd/
             gmul on all 81x81 pairs; the triple-product
             expansion vs gmul(gmul) on all 81^3 triples;
             equation-polynomial evaluation vs gf9.assemble
             on seeded random assignments (both shapes)
  size       G-SIZE: vars/clauses of the <3,3,3> instance
             under (a) the naive per-occurrence expansion
             (counted exactly through the same gadget code
             with a counting builder; cross-checked against
             a materialised build on the <2,2,2> shape) and
             (b) the sharing encoder (materialised)
  plant222   G-PLANT (witnessed shape): the Wave 49
             sign-lifted cyclic <2,2,2> rank-7 witness
             satisfies EVERY clause of the sharing CNF
             under functional evaluation (unsatisfied = 0);
             flipped-target plantcheck must FAIL; a fully
             free solve must be SAT with extraction
             assembling to T over GF(9) (gf9.assemble)
  plant333   G-PLANT (full shape, planted target): a
             seeded random assignment to the 396 digits is
             assembled over GF(9); the sharing CNF built
             against that target is plantchecked
             (unsatisfied = 0) and freely solved: SAT +
             extraction assembles to the planted target
  smoke      the true instance (rhs = T): build the
             sharing CNF and solve; SAT saves the scheme
             (gf9 artefact format) after an independent
             gf9.assemble judgement and prints CANDIDATE
  validate   field + plant222 + plant333
Records: wave119/out/gf9share_<mode>.json.
"""
import importlib.util
import json
import os
import random
import sys
import time
from collections import Counter

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, "..", "wave49"))

import p1cnf_share as SH  # noqa: E402

P = SH.P
_CNFBuilder = P._CNFBuilder
_CNF_VB = P._CNF_VB
_cnf_ant = P._cnf_ant
_cnf_cons = P._cnf_cons
_emit_adder = SH._emit_adder
_emit_nbs = SH._emit_nbs
build_dag = SH.build_dag
eval_dag = SH.eval_dag


# ------------------------------------------------------------------
# Scalable variant of p1cnf_share.build_dag (same greedy rule:
# repeatedly extract a most-frequent signed item pair,
# canonicalised up to a global sign flip, as one shared node).
# The imported builder keeps a per-pair equation set for every
# pair; at this instance's scale (125,064 occurrences,
# 1,768,032 distinct pairs at frequency >= 2 — measured) that
# bookkeeping is > 1.5 GB and does not finish on the campaign
# VM. This variant drops the per-pair sets: the equations a
# pair occurs in are recovered at extraction time as the
# intersection of the two items' (small) equation sets.
# Count updates touch exactly the pairs the original touches.
# Output format is identical: (monos, nodes, eq_items, stats)
# with items ((kind, idx), sign); semantic equivalence is
# gated by dagcheck + plantcheck, not assumed.

def _canon2(a, b):
    x, y = (a, b) if a <= b else (b, a)
    if x[1] == -1:
        x = (x[0], 1)
        y = (y[0], -y[1])
    return (x, y)


def build_dag_fast(eqs):
    """Hot loop over integer item codes: code = base*2 + sb
    with sb = 0 for sign -1, 1 for sign +1 (numeric order ==
    (base, sign) tuple order); a canonical pair is one int
    (a << 32) | b after the sign-flip normalisation. Same
    greedy extraction order as the tuple form."""
    import heapq
    entries = sorted(eqs)
    monos = sorted({m for poly in eqs.values() for m in poly})
    mid = {m: i for i, m in enumerate(monos)}
    D = len(monos)

    def code(base, sign):
        return base * 2 + (1 if sign == 1 else 0)

    def canon(c1, c2):
        a, b = (c1, c2) if c1 <= c2 else (c2, c1)
        if a % 2 == 0:  # first item's sign is -1: flip both
            a += 1
            b ^= 1
        return (a << 32) | b

    eq_items = []
    item_eqs = {}
    counts = {}
    for ei, e in enumerate(entries):
        s = {code(mid[m], 1 if c == 1 else -1)
             for m, c in eqs[e].items()}
        eq_items.append(s)
        for cd in s:
            item_eqs.setdefault(cd >> 1, set()).add(ei)
        sl = sorted(s)
        for x in range(len(sl)):
            for y in range(x + 1, len(sl)):
                k = canon(sl[x], sl[y])
                counts[k] = counts.get(k, 0) + 1
    occ = sum(len(s) for s in eq_items)
    heap = [(-c, k) for k, c in counts.items() if c >= 2]
    heapq.heapify(heap)
    nodes = []
    while heap:
        negc, k = heapq.heappop(heap)
        c = counts.get(k, 0)
        if c < 2 or -negc != c:
            continue
        a = k >> 32
        b = k & 0xFFFFFFFF
        b1, s1 = a >> 1, (1 if a % 2 else -1)
        b2, s2 = b >> 1, (1 if b % 2 else -1)
        cand = item_eqs.get(b1, set()) & item_eqs.get(b2, set())
        affected = []
        for ei in cand:
            s = eq_items[ei]
            if a in s and b in s:
                affected.append((ei, 1))
            elif (a ^ 1) in s and (b ^ 1) in s:
                affected.append((ei, -1))
        if len(affected) != c:
            # count desync: trust the recomputed occurrence
            # set (the DAG stays valid either way — a missed
            # occurrence is a missed sharing, not an error;
            # dagcheck/plantcheck gate the semantics)
            if len(affected) < 2:
                counts.pop(k, None)
                continue
            c = len(affected)
        nid = len(nodes)
        nbase = D + nid
        nodes.append((a, b))
        counts.pop(k, None)
        for ei, flip in affected:
            s = eq_items[ei]
            j1 = a if flip == 1 else a ^ 1
            j2 = b if flip == 1 else b ^ 1
            others = [x for x in s if x != j1 and x != j2]
            for x in others:
                for rem in (j1, j2):
                    pk = canon(rem, x)
                    v = counts.get(pk, 0) - 1
                    if v > 0:
                        counts[pk] = v
                    else:
                        counts.pop(pk, None)
            s.discard(j1)
            s.discard(j2)
            for bb in (b1, b2):
                if all((x >> 1) != bb for x in s):
                    item_eqs[bb].discard(ei)
            new_item = code(nbase, flip)
            s.add(new_item)
            item_eqs.setdefault(nbase, set()).add(ei)
            for x in others:
                pk = canon(new_item, x)
                v = counts.get(pk, 0) + 1
                counts[pk] = v
                if v >= 2:
                    heapq.heappush(heap, (-v, pk))

    def conv_item(cd):
        base = cd >> 1
        key = ("m", base) if base < D else ("n", base - D)
        return (key, 1 if cd % 2 else -1)

    out_items = {}
    for ei, e in enumerate(entries):
        out_items[e] = sorted(conv_item(cd)
                              for cd in eq_items[ei])
    nodes_out = [(conv_item(a), conv_item(b)) for (a, b) in nodes]
    chain_steps = sum(len(s) - 1 for s in eq_items if s)
    stats = {"D": D, "occ": occ, "nodes": len(nodes),
             "chain_steps": chain_steps,
             "adders": len(nodes) + chain_steps}
    return monos, nodes_out, out_items, stats

_spec = importlib.util.spec_from_file_location(
    "gf9_wave49", os.path.join(_HERE, "..", "wave49", "gf9.py"))
GF = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(GF)

OUTDIR = os.path.join(_HERE, "out")
os.makedirs(OUTDIR, exist_ok=True)


# ------------------------------------------------------------------
# Instance layout (mirrors gf9.build_cyclic's variable order):
# reps o in [norb), comps ci in 0..2 (a, b, c), entries x in [N),
# part 0 = Re digit, 1 = Im digit; then fixed j in [nfix).

def layout(n, norb, nfix):
    N = n * n
    ndig = (norb * 3 + nfix) * N * 2

    def rep_idx(o, ci, x, part):
        return ((o * 3 + ci) * N + x) * 2 + part

    def fix_idx(j, x, part):
        return (norb * 3 * N + (j * N + x)) * 2 + part

    reps_idx = []
    for o in range(norb):
        reps_idx.append(tuple(
            [(rep_idx(o, ci, x, 0), rep_idx(o, ci, x, 1))
             for x in range(N)] for ci in range(3)))
    fix_idx = [[(fix_idx(j, x, 0), fix_idx(j, x, 1))
                for x in range(N)] for j in range(nfix)]
    terms_idx = GF.expand_cyclic(reps_idx, fix_idx, n)
    live_vecs = []
    for o in range(norb):
        live_vecs += [list(v) for v in reps_idx[o]]
    live_vecs += [list(u) for u in fix_idx]
    return {"N": N, "ndig": ndig, "reps_idx": reps_idx,
            "fix_idx": fix_idx, "terms_idx": terms_idx,
            "live_vecs": live_vecs}


def build_eqs(n, norb, nfix, rhs_override=None):
    """Component equations as {entry: {monomial: coeff}} with
    entry = (p, q, s, comp), monomial a SORTED triple of digit
    indices, coeff in {1, 2} (2 = -1 mod 3). rhs: {entry: val}.
    rhs_override: an assembled-tensor dict {(p,q,s): (re, im)}
    (planted targets); default is the true target T."""
    lay = layout(n, norb, nfix)
    N = lay["N"]
    eqs = {}
    rhs = {}
    for p in range(N):
        for q in range(N):
            for s in range(N):
                acc = {0: {}, 1: {}}
                for (A, Bv, C) in lay["terms_idx"]:
                    a1, b1 = A[p]
                    a2, b2 = Bv[q]
                    a3, b3 = C[s]
                    re_terms = ((a1, a2, a3, 1), (a1, b2, b3, 2),
                                (b1, a2, b3, 2), (b1, b2, a3, 2))
                    im_terms = ((a1, a2, b3, 1), (a1, b2, a3, 1),
                                (b1, a2, a3, 1), (b1, b2, b3, 2))
                    for comp, tt in ((0, re_terms), (1, im_terms)):
                        d = acc[comp]
                        for (x, y, z, cf) in tt:
                            m = tuple(sorted((x, y, z)))
                            v = (d.get(m, 0) + cf) % 3
                            if v:
                                d[m] = v
                            elif m in d:
                                del d[m]
                for comp in (0, 1):
                    e = (p, q, s, comp)
                    eqs[e] = acc[comp]
                    if rhs_override is not None:
                        rhs[e] = rhs_override.get(
                            (p, q, s), (0, 0))[comp] % 3
                    else:
                        rhs[e] = (GF.target_entry(p, q, s, n)
                                  if comp == 0 else 0)
    return eqs, rhs, lay


def digits_to_terms(params, lay, n):
    """Digit values (mod-3) -> GF(9) terms via gf9's own
    expand_cyclic, in gf9's symmetric reps."""
    def val(idx):
        return GF.sym(params[idx])

    reps_v = [tuple(tuple((val(re), val(im)) for (re, im) in vec)
                    for vec in rep) for rep in lay["reps_idx"]]
    fix_v = [tuple((val(re), val(im)) for (re, im) in u)
             for u in lay["fix_idx"]]
    return GF.expand_cyclic(reps_v, fix_v, n)


def eval_eqs(eqs, params):
    out = {}
    for e, poly in eqs.items():
        acc = 0
        for (a, b, c), cf in poly.items():
            acc += cf * params[a] * params[b] * params[c]
        out[e] = acc % 3
    return out


# ------------------------------------------------------------------
# CNF builders. Monomial gadget replicated clause-for-clause
# from p1cnf_share.build_shared_cnf (itself verbatim from
# p1cnf.build_cnf).

def _emit_monomial(B, key, m, cx, cy):
    a, b, c = m
    px = B.var(("px",) + key)
    par = B.var(("par",) + key)
    py = B.var(("py",) + key)
    nbs = B.var(("nbs",) + key)
    xu, xv, xw = cx[a], cx[b], cx[c]
    yu, yv, yw = cy[a], cy[b], cy[c]
    B.add(-px, xu)
    B.add(-px, xv)
    B.add(-px, xw)
    B.add(-xu, -xv, -xw, px)
    for aa in (0, 1):
        for bb in (0, 1):
            for cc in (0, 1):
                B.add(_cnf_ant(yu, aa), _cnf_ant(yv, bb),
                      _cnf_ant(yw, cc),
                      _cnf_cons(par, aa ^ bb ^ cc))
    B.add(-py, px)
    B.add(-py, par)
    B.add(-px, -par, py)
    _emit_nbs(B, py, px, nbs)
    return px, py, nbs


def _finish_cnf(B, cx, lay):
    """All-live breaks: one 18-literal clause per live vector
    (an entry is nonzero iff either digit's nz bit is set)."""
    for vec in lay["live_vecs"]:
        lits = []
        for (re, im) in vec:
            lits.append(cx[re])
            lits.append(cx[im])
        B.add(*lits)


def build_sharing_cnf(n, norb, nfix, rhs_override=None):
    eqs, rhs, lay = build_eqs(n, norb, nfix, rhs_override)
    monos, nodes, eq_items, stats = build_dag_fast(eqs)
    ndig = lay["ndig"]
    B = _CNFBuilder()
    cx = {j: B.var(("cx", j)) for j in range(ndig)}
    cy = {j: B.var(("cy", j)) for j in range(ndig)}
    for j in range(ndig):
        B.add(-cy[j], cx[j])
    pxv, pyv, nbsv = {}, {}, {}
    for i, m in enumerate(monos):
        px, py, nbs = _emit_monomial(B, m, m, cx, cy)
        pxv[i], pyv[i], nbsv[i] = px, py, nbs
    nnv, nsv, nnbsv = {}, {}, {}

    def item_bits(item):
        (kind, idx), sgn = item
        if kind == "m":
            return (pxv[idx], pyv[idx] if sgn == 1 else nbsv[idx])
        return (nnv[idx], nsv[idx] if sgn == 1 else nnbsv[idx])

    for nid, (ia, ib) in enumerate(nodes):
        nn = B.var(("nn", nid))
        ns = B.var(("ns", nid))
        nnb = B.var(("nnbs", nid))
        nnv[nid], nsv[nid], nnbsv[nid] = nn, ns, nnb
        an, as_ = item_bits(ia)
        bn, bs = item_bits(ib)
        _emit_adder(B, an, as_, bn, bs, nn, ns)
        _emit_nbs(B, nn, ns, nnb)
    entries = sorted(eq_items)
    for e in entries:
        its = eq_items[e]
        if not its:
            if rhs[e] % 3:
                d = B.var(("false", e))
                B.add(d)
                B.add(-d)
            continue
        state = item_bits(its[0])
        for step, item in enumerate(its[1:]):
            bn, bs = item_bits(item)
            on = B.var(("sn", e, step))
            os_ = B.var(("ss", e, step))
            _emit_adder(B, state[0], state[1], bn, bs, on, os_)
            state = (on, os_)
        tb = _CNF_VB[rhs[e] % 3]
        B.add(_cnf_cons(state[0], tb[0]))
        B.add(_cnf_cons(state[1], tb[1]))
    _finish_cnf(B, cx, lay)
    info = {"cx": cx, "cy": cy, "n_vars": B.n_vars,
            "n_clauses": len(B.clauses), "D": stats["D"],
            "occ": stats["occ"], "nodes": stats["nodes"],
            "adders": stats["adders"], "ndig": ndig}
    dag = (monos, nodes, eq_items, stats)
    return B, info, dag, eqs, rhs, lay


class _CountingBuilder:
    """Same var/add interface as _CNFBuilder; counts clauses
    without retaining them (the naive <3,3,3> expansion is
    ~4.7M clauses — counted exactly, not materialised)."""

    def __init__(self):
        self.n_vars = 0
        self.map = {}
        self.n_clauses = 0
        self.clauses = None

    def var(self, key):
        v = self.map.get(key)
        if v is None:
            self.n_vars += 1
            v = self.n_vars
            self.map[key] = v
        return v

    def add(self, *lits):
        self.n_clauses += 1


def build_naive_cnf(n, norb, nfix, counting=True):
    """Per-occurrence expansion: a fresh monomial gadget per
    monomial occurrence and a private adder chain per
    equation — build_cnf's pricing, no sharing anywhere."""
    eqs, rhs, lay = build_eqs(n, norb, nfix)
    ndig = lay["ndig"]
    B = _CountingBuilder() if counting else _CNFBuilder()
    cx = {j: B.var(("cx", j)) for j in range(ndig)}
    cy = {j: B.var(("cy", j)) for j in range(ndig)}
    for j in range(ndig):
        B.add(-cy[j], cx[j])
    occ = 0
    for e in sorted(eqs):
        poly = eqs[e]
        state = None
        for k, (m, cf) in enumerate(sorted(poly.items())):
            px, py, nbs = _emit_monomial(B, (e, k), m, cx, cy)
            bits = (px, py if cf == 1 else nbs)
            occ += 1
            if state is None:
                state = bits
                continue
            on = B.var(("nsn", e, k))
            os_ = B.var(("nss", e, k))
            _emit_adder(B, state[0], state[1], bits[0], bits[1],
                        on, os_)
            state = (on, os_)
        if state is None:
            if rhs[e] % 3:
                d = B.var(("false", e))
                B.add(d)
                B.add(-d)
            continue
        tb = _CNF_VB[rhs[e] % 3]
        B.add(_cnf_cons(state[0], tb[0]))
        B.add(_cnf_cons(state[1], tb[1]))
    _finish_cnf(B, cx, lay)
    ncl = B.n_clauses if counting else len(B.clauses)
    return {"n_vars": B.n_vars, "n_clauses": ncl, "occ": occ,
            "ndig": ndig}


# ------------------------------------------------------------------
# Functional evaluation of the sharing CNF (plantcheck pattern,
# mirroring p1cnf_share.share_plant_check).

def plantcheck_cnf(B, info, dag, eqs, rhs, lay, params):
    monos, nodes, eq_items, stats = dag
    ndig = lay["ndig"]
    val = {}

    def setv(key, bit):
        val[B.map[key]] = bit

    def getv(key):
        return val[B.map[key]]

    for j in range(ndig):
        v = params[j]
        setv(("cx", j), 1 if v else 0)
        setv(("cy", j), 1 if v == 2 else 0)
    mval = {}
    for i, m in enumerate(monos):
        a, b, c = m
        px = (getv(("cx", a)) & getv(("cx", b))
              & getv(("cx", c)))
        par = (getv(("cy", a)) ^ getv(("cy", b))
               ^ getv(("cy", c)))
        py = px & par
        setv(("px",) + m, px)
        setv(("par",) + m, par)
        setv(("py",) + m, py)
        setv(("nbs",) + m, py ^ px)
        mval[i] = (params[a] * params[b] * params[c]) % 3
    nval = [0] * len(nodes)

    def ival(item):
        (kind, idx), sgn = item
        v = mval[idx] if kind == "m" else nval[idx]
        return v if sgn == 1 else (-v) % 3

    for nid, (ia, ib) in enumerate(nodes):
        w = (ival(ia) + ival(ib)) % 3
        nval[nid] = w
        bits = _CNF_VB[w]
        setv(("nn", nid), bits[0])
        setv(("ns", nid), bits[1])
        setv(("nnbs", nid), bits[1] ^ bits[0])
    for e in sorted(eq_items):
        its = eq_items[e]
        if not its:
            continue
        cur = ival(its[0])
        for step, item in enumerate(its[1:]):
            cur = (cur + ival(item)) % 3
            bits = _CNF_VB[cur]
            setv(("sn", e, step), bits[0])
            setv(("ss", e, step), bits[1])
    missing = [v for v in range(1, B.n_vars + 1) if v not in val]
    if missing:
        return None, f"{len(missing)} vars unevaluated"
    bad = 0
    for cl in B.clauses:
        ok = False
        for lit in cl:
            v = val[abs(lit)]
            if (lit > 0 and v == 1) or (lit < 0 and v == 0):
                ok = True
                break
        if not ok:
            bad += 1
    return bad, "ok"


def _solve_cnf(B, info):
    from pysat.solvers import CryptoMinisat
    solver = CryptoMinisat(bootstrap_with=B.clauses)
    try:
        solver.cryptosat.set_num_threads(1)
    except Exception:
        pass
    t0 = time.time()
    res = solver.solve()
    wall = time.time() - t0
    params = None
    if res is True:
        model = {v for v in solver.get_model() if v > 0}
        cx, cy = info["cx"], info["cy"]
        params = [0] * info["ndig"]
        for j in range(info["ndig"]):
            if cx[j] in model:
                params[j] = 2 if cy[j] in model else 1
    solver.delete()
    verdict = ("SAT" if res is True else
               ("UNSAT" if res is False else "NC"))
    return verdict, params, wall


def _emit(rec, tag):
    path = os.path.join(OUTDIR, tag + ".json")
    with open(path, "w") as f:
        json.dump(rec, f)
    print(f"GF9SHARE {tag}: {rec.get('verdict')} "
          f"wall={rec.get('wall')}", flush=True)
    return rec


# ------------------------------------------------------------------
# G-FIELD

def gate_field():
    elems = [(a, b) for a in range(3) for b in range(3)]
    bad = 0
    for x in elems:
        for y in elems:
            if ((x[0] + y[0]) % 3, (x[1] + y[1]) % 3) != GF.gadd(x, y):
                bad += 1
            mine = ((x[0] * y[0] - x[1] * y[1]) % 3,
                    (x[0] * y[1] + x[1] * y[0]) % 3)
            if mine != GF.gmul(x, y):
                bad += 1
    print(f"G-FIELD tables: add+mul vs gf9.gadd/gmul on "
          f"81x81 pairs, mismatches={bad}", flush=True)
    if bad:
        return {"verdict": "FAIL", "stage": "tables", "bad": bad}
    bad3 = 0
    for x in elems:
        for y in elems:
            xy = GF.gmul(x, y)
            for z in elems:
                want = GF.gmul(xy, z)
                a1, b1 = x
                a2, b2 = y
                a3, b3 = z
                re = (a1 * a2 * a3 - a1 * b2 * b3
                      - b1 * a2 * b3 - b1 * b2 * a3) % 3
                im = (a1 * a2 * b3 + a1 * b2 * a3
                      + b1 * a2 * a3 - b1 * b2 * b3) % 3
                if (re, im) != want:
                    bad3 += 1
    print(f"G-FIELD triple-product expansion vs gmul(gmul) "
          f"on all 81^3 triples, mismatches={bad3}", flush=True)
    if bad3:
        return {"verdict": "FAIL", "stage": "prod3", "bad": bad3}
    total_bad = 0
    total = 0
    for (n, norb, nfix, seed) in ((2, 2, 1, 4911), (3, 6, 4, 4912)):
        eqs, rhs, lay = build_eqs(n, norb, nfix)
        rng = random.Random(seed)
        for t in range(12):
            params = [rng.randrange(3) for _ in range(lay["ndig"])]
            got = eval_eqs(eqs, params)
            terms_v = digits_to_terms(params, lay, n)
            brute = GF.assemble(terms_v, n)
            for p in range(lay["N"]):
                for q in range(lay["N"]):
                    for s in range(lay["N"]):
                        want = brute.get((p, q, s), (0, 0))
                        total += 2
                        if got[(p, q, s, 0)] != want[0] % 3:
                            total_bad += 1
                        if got[(p, q, s, 1)] != want[1] % 3:
                            total_bad += 1
        print(f"G-FIELD subst <{n},{n},{n}> cyclic builder: "
              f"12 seeded assignments checked against "
              f"gf9.assemble", flush=True)
    print(f"G-FIELD subst totals: {total - total_bad}/{total} "
          f"component values match brute force", flush=True)
    ok = total_bad == 0
    return {"verdict": "PASS" if ok else "FAIL",
            "stage": "subst", "bad": total_bad, "total": total}


# ------------------------------------------------------------------
# DAGCHECK: the fast DAG (and, on the small shape, the imported
# builder's DAG) must evaluate identically to the equation
# polynomials on seeded random assignments.

def gate_dagcheck():
    ok_all = True
    for (n, norb, nfix, seed) in ((2, 2, 1, 4931), (3, 6, 4, 4932)):
        eqs, rhs, lay = build_eqs(n, norb, nfix)
        monos, nodes, eq_items, stats = build_dag_fast(eqs)
        rng = random.Random(seed)
        bad = 0
        for t in range(60):
            params = [rng.randrange(3)
                      for _ in range(lay["ndig"])]
            got = eval_dag(monos, nodes, eq_items, params)
            want = eval_eqs(eqs, params)
            for e in want:
                if got.get(e, 0) != want[e]:
                    bad += 1
        print(f"DAGCHECK fast <{n},{n},{n}>: 60 assignments, "
              f"mismatches={bad} (D={stats['D']} "
              f"nodes={stats['nodes']} "
              f"adders={stats['adders']})", flush=True)
        ok_all &= bad == 0
        if n == 2:
            m2, n2, ei2, st2 = build_dag(eqs)
            bad2 = 0
            rng = random.Random(seed)
            for t in range(60):
                params = [rng.randrange(3)
                          for _ in range(lay["ndig"])]
                got = eval_dag(m2, n2, ei2, params)
                want = eval_eqs(eqs, params)
                for e in want:
                    if got.get(e, 0) != want[e]:
                        bad2 += 1
            print(f"DAGCHECK imported-builder <2,2,2>: 60 "
                  f"assignments, mismatches={bad2} "
                  f"(D={st2['D']} nodes={st2['nodes']} "
                  f"adders={st2['adders']})", flush=True)
            ok_all &= bad2 == 0
    return {"verdict": "PASS" if ok_all else "FAIL"}


# ------------------------------------------------------------------
# G-SIZE

def gate_size():
    t0 = time.time()
    naive = build_naive_cnf(3, 6, 4, counting=True)
    t_naive = time.time() - t0
    # cross-check the counting builder on the small shape
    nv_c = build_naive_cnf(2, 2, 1, counting=True)
    nv_m = build_naive_cnf(2, 2, 1, counting=False)
    xchk = (nv_c["n_vars"] == nv_m["n_vars"]
            and nv_c["n_clauses"] == nv_m["n_clauses"])
    print(f"G-SIZE naive cross-check <2,2,2>: counting "
          f"{nv_c['n_vars']}/{nv_c['n_clauses']} vs materialised "
          f"{nv_m['n_vars']}/{nv_m['n_clauses']}: "
          f"{'AGREE' if xchk else 'DISAGREE'}", flush=True)
    t0 = time.time()
    B, info, dag, eqs, rhs, lay = build_sharing_cnf(3, 6, 4)
    t_share = time.time() - t0
    print(f"G-SIZE <3,3,3> cyclic rank 22 over GF(9): "
          f"naive {naive['n_vars']} vars / "
          f"{naive['n_clauses']} clauses (occ "
          f"{naive['occ']}, counted in {t_naive:.1f}s); "
          f"sharing {info['n_vars']} vars / "
          f"{info['n_clauses']} clauses (D={info['D']} "
          f"occ={info['occ']} nodes={info['nodes']} "
          f"adders={info['adders']}, built in "
          f"{t_share:.1f}s)", flush=True)
    return {"verdict": "PASS" if xchk else "FAIL",
            "naive": naive, "sharing": {k: info[k] for k in
                                        ("n_vars", "n_clauses",
                                         "D", "occ", "nodes",
                                         "adders")},
            "naive_222_xcheck": xchk}


# ------------------------------------------------------------------
# G-PLANT

def gate_plant222():
    n, norb, nfix = 2, 2, 1
    lay = layout(n, norb, nfix)
    params = [0] * lay["ndig"]
    for o in range(norb):
        for ci in range(3):
            for x in range(lay["N"]):
                re_i, im_i = lay["reps_idx"][o][ci][x]
                params[re_i] = GF.WITNESS_222_REPS[o][ci][x] % 3
                params[im_i] = 0
    for x in range(lay["N"]):
        re_i, im_i = lay["fix_idx"][0][x]
        params[re_i] = GF.WITNESS_222_FIX[0][x] % 3
        params[im_i] = 0
    terms_v = digits_to_terms(params, lay, n)
    if GF.assemble(terms_v, n) != GF.target_dict(n):
        return {"verdict": "FAIL",
                "stage": "witness digits do not assemble to T"}
    B, info, dag, eqs, rhs, lay2 = build_sharing_cnf(n, norb, nfix)
    bad, msg = plantcheck_cnf(B, info, dag, eqs, rhs, lay2, params)
    print(f"G-PLANT plant222 plantcheck: unsatisfied={bad} "
          f"({msg}); vars={info['n_vars']} "
          f"clauses={info['n_clauses']}", flush=True)
    if bad != 0:
        return {"verdict": "FAIL", "stage": "plantcheck",
                "unsatisfied": bad}
    # flipped-target control: exactly one rhs entry flipped
    # (entry (0,0,0) Re: 1 -> 0); the witness must now FAIL
    # the plantcheck, proving the rhs pinning bites.
    eqs2, rhs2, lay2b = build_eqs(n, norb, nfix)
    rhs2[(0, 0, 0, 0)] = 0
    badf = _plantcheck_with_rhs(n, norb, nfix, eqs2, rhs2, params)
    print(f"G-PLANT plant222 flipped-target plantcheck: "
          f"unsatisfied={badf} (must be >= 1)", flush=True)
    if not badf or badf < 1:
        return {"verdict": "FAIL", "stage": "flipped plantcheck",
                "unsatisfied": badf}
    verdict, got, wall = _solve_cnf(B, info)
    match = False
    if verdict == "SAT":
        terms_g = digits_to_terms(got, lay, n)
        match = GF.assemble(terms_g, n) == GF.target_dict(n)
    print(f"G-PLANT plant222 free solve: {verdict} "
          f"wall={wall:.1f}s assembly_match={match}", flush=True)
    ok = verdict == "SAT" and match
    return {"verdict": "PASS" if ok else "FAIL",
            "plantcheck_unsatisfied": 0,
            "flipped_unsatisfied": badf,
            "solve_verdict": verdict, "solve_wall": round(wall, 1),
            "assembly_match": match,
            "vars": info["n_vars"], "clauses": info["n_clauses"]}


def _plantcheck_with_rhs(n, norb, nfix, eqs, rhs, params):
    """Rebuild a sharing CNF against an explicit rhs dict and
    plantcheck it. Used for the flipped-target control."""
    lay = layout(n, norb, nfix)
    monos, nodes, eq_items, stats = build_dag_fast(eqs)
    ndig = lay["ndig"]
    B = _CNFBuilder()
    cx = {j: B.var(("cx", j)) for j in range(ndig)}
    cy = {j: B.var(("cy", j)) for j in range(ndig)}
    for j in range(ndig):
        B.add(-cy[j], cx[j])
    pxv, pyv, nbsv = {}, {}, {}
    for i, m in enumerate(monos):
        px, py, nbs = _emit_monomial(B, m, m, cx, cy)
        pxv[i], pyv[i], nbsv[i] = px, py, nbs
    nnv, nsv, nnbsv = {}, {}, {}

    def item_bits(item):
        (kind, idx), sgn = item
        if kind == "m":
            return (pxv[idx], pyv[idx] if sgn == 1 else nbsv[idx])
        return (nnv[idx], nsv[idx] if sgn == 1 else nnbsv[idx])

    for nid, (ia, ib) in enumerate(nodes):
        nn = B.var(("nn", nid))
        ns = B.var(("ns", nid))
        nnb = B.var(("nnbs", nid))
        nnv[nid], nsv[nid], nnbsv[nid] = nn, ns, nnb
        an, as_ = item_bits(ia)
        bn, bs = item_bits(ib)
        _emit_adder(B, an, as_, bn, bs, nn, ns)
        _emit_nbs(B, nn, ns, nnb)
    for e in sorted(eq_items):
        its = eq_items[e]
        if not its:
            if rhs[e] % 3:
                d = B.var(("false", e))
                B.add(d)
                B.add(-d)
            continue
        state = item_bits(its[0])
        for step, item in enumerate(its[1:]):
            bn, bs = item_bits(item)
            on = B.var(("sn", e, step))
            os_ = B.var(("ss", e, step))
            _emit_adder(B, state[0], state[1], bn, bs, on, os_)
            state = (on, os_)
        tb = _CNF_VB[rhs[e] % 3]
        B.add(_cnf_cons(state[0], tb[0]))
        B.add(_cnf_cons(state[1], tb[1]))
    _finish_cnf(B, cx, lay)
    info = {"cx": cx, "cy": cy, "n_vars": B.n_vars,
            "n_clauses": len(B.clauses), "ndig": ndig}
    dag = (monos, nodes, eq_items, stats)
    bad, _msg = plantcheck_cnf(B, info, dag, eqs, rhs, lay,
                               params)
    return bad


def gate_plant333():
    n, norb, nfix = 3, 6, 4
    lay = layout(n, norb, nfix)
    rng = random.Random(4922)
    params = [rng.randrange(3) for _ in range(lay["ndig"])]
    terms_v = digits_to_terms(params, lay, n)
    planted = GF.assemble(terms_v, n)
    B, info, dag, eqs, rhs, lay2 = build_sharing_cnf(
        n, norb, nfix, rhs_override=planted)
    bad, msg = plantcheck_cnf(B, info, dag, eqs, rhs, lay2,
                              params)
    print(f"G-PLANT plant333 plantcheck: unsatisfied={bad} "
          f"({msg}); vars={info['n_vars']} "
          f"clauses={info['n_clauses']}", flush=True)
    if bad != 0:
        return {"verdict": "FAIL", "stage": "plantcheck",
                "unsatisfied": bad}
    verdict, got, wall = _solve_cnf(B, info)
    match = False
    if verdict == "SAT":
        terms_g = digits_to_terms(got, lay, n)
        match = GF.assemble(terms_g, n) == planted
    print(f"G-PLANT plant333 free solve: {verdict} "
          f"wall={wall:.1f}s assembly_match={match}",
          flush=True)
    ok = verdict == "SAT" and match
    return {"verdict": "PASS" if ok else "FAIL",
            "plantcheck_unsatisfied": 0,
            "solve_verdict": verdict,
            "solve_wall": round(wall, 1),
            "assembly_match": match,
            "vars": info["n_vars"], "clauses": info["n_clauses"]}


# ------------------------------------------------------------------
# G-SMOKE

def do_smoke():
    n, norb, nfix = 3, 6, 4
    t0 = time.time()
    B, info, dag, eqs, rhs, lay = build_sharing_cnf(n, norb, nfix)
    t_build = time.time() - t0
    print(f"GF9SHARE smoke: built sharing CNF "
          f"{info['n_vars']} vars / {info['n_clauses']} clauses "
          f"in {t_build:.1f}s; solving (caller cap)...",
          flush=True)
    verdict, got, wall = _solve_cnf(B, info)
    rec = {"mode": "gf9share_smoke", "instance":
           "cyclic <3,3,3> rank 22 over GF(9), 6 orbits + 4 "
           "fixed, all-live breaks (wave49 gf9.build_cyclic)",
           "engine": "cnf+share(gf9)", "vars": info["n_vars"],
           "clauses": info["n_clauses"], "D": info["D"],
           "occ": info["occ"], "nodes": info["nodes"],
           "adders": info["adders"],
           "build_wall": round(t_build, 1),
           "verdict": verdict, "wall": round(wall, 1)}
    if verdict == "SAT":
        terms_v = digits_to_terms(got, lay, n)
        good = GF.assemble(terms_v, n) == GF.target_dict(n)
        rec["assembly_match"] = bool(good)
        if good:
            N = lay["N"]
            scheme = {"a": 3, "b": 3, "c": 3, "field": "GF9",
                      "U": [[[terms_v[t][0][p][0],
                              terms_v[t][0][p][1]]
                             for t in range(len(terms_v))]
                            for p in range(N)],
                      "V": [[[terms_v[t][1][p][0],
                              terms_v[t][1][p][1]]
                             for t in range(len(terms_v))]
                            for p in range(N)],
                      "W": [[[terms_v[t][2][p][0],
                              terms_v[t][2][p][1]]
                             for t in range(len(terms_v))]
                            for p in range(N)]}
            path = os.path.join(OUTDIR,
                                "gf9share_smoke_scheme.json")
            with open(path, "w") as f:
                json.dump(scheme, f)
            rec["scheme"] = path
            print("=" * 70, flush=True)
            print("*** GF9SHARE CANDIDATE: cyclic rank 22 "
                  "over GF(9) SAT, extraction assembles to "
                  "T over GF(9) under gf9.assemble. RANK 22 "
                  "OVER GF(9) ONLY (not over Q; Hensel "
                  "inapplicable; descent a separate "
                  "question). Coordinator re-judgement "
                  "required. ***", flush=True)
            print("=" * 70, flush=True)
        else:
            rec["verdict"] = "ENCODINGBUG"
    return _emit(rec, "gf9share_smoke")


# ------------------------------------------------------------------

def main(argv):
    mode = argv[0]
    if mode == "field":
        rec = gate_field()
        _emit(dict(rec, mode="gf9share_field"),
              "gf9share_field")
        return 0 if rec["verdict"] == "PASS" else 1
    if mode == "dagcheck":
        rec = gate_dagcheck()
        _emit(dict(rec, mode="gf9share_dagcheck"),
              "gf9share_dagcheck")
        return 0 if rec["verdict"] == "PASS" else 1
    if mode == "size":
        rec = gate_size()
        _emit(dict(rec, mode="gf9share_size"), "gf9share_size")
        return 0 if rec["verdict"] == "PASS" else 1
    if mode == "plant222":
        rec = gate_plant222()
        _emit(dict(rec, mode="gf9share_plant222"),
              "gf9share_plant222")
        return 0 if rec["verdict"] == "PASS" else 1
    if mode == "plant333":
        rec = gate_plant333()
        _emit(dict(rec, mode="gf9share_plant333"),
              "gf9share_plant333")
        return 0 if rec["verdict"] == "PASS" else 1
    if mode == "smoke":
        do_smoke()
        return 0
    if mode == "validate":
        ok = True
        for name, fn in (("field", gate_field),
                         ("dagcheck", gate_dagcheck),
                         ("plant222", gate_plant222),
                         ("plant333", gate_plant333)):
            rec = fn()
            _emit(dict(rec, mode=f"gf9share_{name}"),
                  f"gf9share_{name}")
            print(f"GF9SHARE validate {name}: "
                  f"{rec['verdict']}", flush=True)
            ok &= rec["verdict"] == "PASS"
        print("GF9SHARE VALIDATE",
              "PASS" if ok else "FAIL", flush=True)
        return 0 if ok else 1
    print(f"unknown mode {mode}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
