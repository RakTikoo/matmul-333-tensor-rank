# p1cnf_share.py — the sharing encoder (claims.md Item 40).
# Packaged copy of the campaign encoder (wave119/p1cnf_share.py),
# archived as run. It builds on the campaign's p1cnf.py and
# singer.py modules, which are not packaged, so it is archived
# for provenance and method reference rather than as a
# standalone entry point. Used for the P1 tail decision
# (data/p1-family-closure.md) and the proof-mining replica
# (data/proof-mining-p53.md).
#
#!/usr/bin/env python3
"""Wave 129: the REPRESENT-revival encoder — CNF+SB with
shared partial sums (adder network) over the DIFFERENCE
(nilpotent-adapted) presentation of the P1 system.

WHY. The P1 tail (partitions 53/54/55 over F3) resisted
every variation of the standard machinery (Waves 120-128).
REPRESENT (wave119/REPRESENT.md) banked an equivalent
presentation of the tail with 54% fewer DISTINCT
monomials (difference bases: p53 1,494 -> 684) that the
standard CNF builder cannot price: it charges ~19 clauses
per distinct monomial AND ~18 clauses per monomial
OCCURRENCE (an independent adder chain per equation), and
difference bases raise occurrences 1,782 -> 3,852, so the
naive difference CNF GROWS to 10,778 vars / 82,396
clauses. REPRESENT's named revival condition: an encoder
whose cost tracks distinct monomials — one that shares
partial sums across equations.

THIS ENCODER. Same partition semantics, same pivot
equations, same SB1/SB2 predicates, same (nz, is2) value
encoding and the same adder/product gadgets as
wave119/p1cnf.py's build_cnf (gadget code replicated
verbatim below, marked as such) — with two changes:

  1. The box bases are the REPRESENT difference bases
     (patched into this module's PRIVATE copy of p1cnf;
     the file p1cnf.py is never touched, and its machinery
     — build_eqs, plant_data, _cnf_normal_form,
     terms_of_params, _judge_terms — is reused as-is, so
     equivalence rides on REPRESENT's triple validation:
     identical fixed loci / row spaces, byte-exact
     transport, cnf_plant_check under the new bases).

  2. The 81 pivot equations are summed through ONE shared
     addition DAG instead of 81 private chains. Items are
     signed monomials (+m via (px, py), -m via (px, nbs)
     — negation is free in this encoding). A greedy
     multi-level common-subexpression extraction
     repeatedly replaces the most frequent signed PAIR of
     items (canonicalised up to a global sign flip, which
     is free via the node's nbs bit) by a shared node =
     one F3 adder gadget (+ its nbs bit) whose value every
     containing equation then reuses. An extraction used
     in k equations replaces k adders by 1. Measured on
     p53 (share_measure.py): pair frequencies are
     orbit-structured (freqs 2, 3, 6, 9 dominate), greedy
     extraction takes adders 3,771 -> 873 via 630 nodes,
     and the emitted CNF is 5,612 vars / 32,752 clauses —
     vs 9,878 / 60,526 standard and 10,778 / 82,396
     difference-naive. In the standard bases the same
     simulation finds almost nothing to share (pair
     frequencies ~1; projected 56,746 clauses), which is
     why the difference presentation is the input.

EXACTNESS. Every shared identity holds over F3 by
construction: a node IS the sum of its two children in
the (nz, is2) encoding, enforced by the same 18-clause
adder gadget the standard builder uses; signs are the
encoding's own negation. Semantic validation is layered
(dagcheck: DAG evaluation == polynomial evaluation on
200 seeded random assignments, per partition; plantcheck:
the normal-form plant satisfies EVERY clause under
functional evaluation of all auxiliaries — the
solver-independent gate, mirroring cnf_plant_check).

SOLVE MODES mirror wave119/solve_one.py (records in
wave119/out/share_<mode>_<part>[_<idx>].json; caps are
enforced by the CALLER killing the process — a killed
worker writes nothing and the caller records NC; a
timeout is NO CONCLUSION, never a verdict):
  size <part>          build only; print vars/clauses/stats
  dagcheck <part>      DAG-vs-polynomial evaluation check
  plantcheck <part>    functional plant gate (no solver)
  plant <part>         planted instance, FULLY free solve
                       (plantB pattern): SAT requires the
                       witness to assemble to the planted
                       target under _judge_terms; UNSAT is
                       an ENCODINGBUG-class failure
  main <part>          main instance (rhs = T): SAT +
                       assembly MATCH saves the scheme in
                       checkp format (candidate protocol)
  cube <part> <idx>    main instance + cube units; the
                       split set is derived from THIS
                       (difference) system by the same
                       deterministic rule as
                       wave119/cubes.py split_unknowns
                       (5 highest-incidence non-slot-
                       leading unknowns; base-3 cube
                       enumeration, LSD = first unknown)
"""
import heapq
import importlib.util
import json
import os
import random
import sys
import time
from collections import Counter

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, "..", "wave65"))

_spec = importlib.util.spec_from_file_location(
    "p1cnf_share_core", os.path.join(_HERE, "p1cnf.py"))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)
S = P.S
I9 = np.eye(9, dtype=int)

# Gadget helpers replicated from p1cnf.py's CNF section
# (identical semantics; the originals are module-private
# there and this module keeps its own copies so the
# validated file stays untouched).
_CNF_VB = P._CNF_VB
_cnf_ant = P._cnf_ant
_cnf_cons = P._cnf_cons
_CNFBuilder = P._CNFBuilder
_cnf_lt_lit = P._cnf_lt_lit


# ------------------------------------------------------------------
# Difference bases (REPRESENT step 2, verbatim logic): re-express
# every species box in difference coordinates; row spaces asserted
# identical, so the representative ranges over the identical set
# of rank-1 tensors and the rank-22 question is unchanged.

def _rref_basis(A):
    A = (np.array(A) % 3).astype(int).copy()
    nr, nc = A.shape
    rows = []
    r = 0
    for c in range(nc):
        piv = None
        for i in range(r, nr):
            if A[i, c] % 3:
                piv = i
                break
        if piv is None:
            continue
        A[[r, piv]] = A[[piv, r]]
        inv = pow(int(A[r, c]) % 3, -1, 3)
        A[r] = (A[r] * inv) % 3
        for i in range(nr):
            if i != r and A[i, c] % 3:
                A[i] = (A[i] - A[i, c] * A[r]) % 3
        rows.append(A[r].copy())
        r += 1
        if r == nr:
            break
    return rows


def _rank3(A):
    A = (np.array(A) % 3).astype(int).copy()
    nr, nc = A.shape
    r = 0
    for c in range(nc):
        piv = None
        for i in range(r, nr):
            if A[i, c] % 3:
                piv = i
                break
        if piv is None:
            continue
        A[[r, piv]] = A[[piv, r]]
        inv = pow(int(A[r, c]) % 3, -1, 3)
        A[r] = (A[r] * inv) % 3
        for i in range(nr):
            if i != r and A[i, c] % 3:
                A[i] = (A[i] - A[i, c] * A[r]) % 3
        r += 1
        if r == nr:
            break
    return r


def _mpow(A, n):
    R = I9.copy()
    for _ in range(n):
        R = (R @ A) % 3
    return R


def apply_difference_bases():
    e_ = lambda idx: np.eye(9, dtype=int)[idx]
    Si1, Sj1 = P.ELEMS[1][0] % 3, P.ELEMS[2][0] % 3
    Sj2, Si3 = P.ELEMS[2][1] % 3, P.ELEMS[1][2] % 3
    D1 = np.array([(_mpow((Si1 - I9) % 3, a)
                    @ _mpow((Sj1 - I9) % 3, b) @ e_(0)) % 3
                   for a in range(3) for b in range(3)]) % 3
    D2 = np.array([(_mpow((Sj2 - I9) % 3, a) @ e_(k)) % 3
                   for a in range(3) for k in range(3)]) % 3
    D3 = np.array([(_mpow((Si3 - I9) % 3, a) @ e_(k)) % 3
                   for a in range(3) for k in range(3)]) % 3
    Ds = [D1, D2, D3]
    Dinv = [np.array(S.minv(D % 3, 3), dtype=int) % 3
            for D in Ds]
    for si, sp in enumerate(P.SPECIES):
        for leg in range(3):
            Bold = sp["bases"][leg] % 3
            d = Bold.shape[0]
            Y = np.array(_rref_basis((Bold @ Dinv[leg]) % 3),
                         dtype=int) % 3
            assert Y.shape[0] == d, \
                f"species {si} leg {leg}: dim changed"
            Bnew = (Y @ Ds[leg]) % 3
            both = np.vstack([Bold, Bnew])
            assert _rank3(both) == d and _rank3(Bnew) == d, \
                f"species {si} leg {leg}: row space changed!"
            sp["bases"][leg] = Bnew
    P._FORMS.clear()


apply_difference_bases()


# ------------------------------------------------------------------
# The shared addition DAG: greedy multi-level CSE over signed
# items. An item is ((kind, idx), sign), kind "m" (monomial,
# idx into the sorted distinct-monomial list) or "n" (shared
# node). A node's value is sa*val(ka) + sb*val(kb) over F3;
# canonical pairs have sa = +1 (global sign flips are free).

def _canon_pair(i1, i2):
    a, b = i1, i2
    if b < a:
        a, b = b, a
    if a[1] == -1:
        a = (a[0], 1)
        b = (b[0], -b[1])
    return (a, b)


def build_dag(eqs):
    """eqs: {entry: {monomial: coeff}}. Returns (monos,
    nodes, eq_items, stats): nodes[nid] = (itemA, itemB)
    (children are monomials or earlier nodes — topological
    by construction); eq_items[entry] = sorted item list
    whose signed sum is the entry polynomial's value."""
    monos = sorted({m for poly in eqs.values() for m in poly})
    mid = {m: i for i, m in enumerate(monos)}
    items = {}
    for e, poly in eqs.items():
        items[e] = {(("m", mid[m]), 1 if c == 1 else -1)
                    for m, c in poly.items()}
    occ = sum(len(s) for s in items.values())
    counts = Counter()
    pair_eqs = {}
    for e, s in items.items():
        sl = sorted(s)
        for x in range(len(sl)):
            for y in range(x + 1, len(sl)):
                k = _canon_pair(sl[x], sl[y])
                counts[k] += 1
                pair_eqs.setdefault(k, set()).add(e)
    heap = [(-c, k) for k, c in counts.items() if c >= 2]
    heapq.heapify(heap)
    nodes = []
    while heap:
        negc, k = heapq.heappop(heap)
        c = counts.get(k, 0)
        if c < 2 or -negc != c:
            continue
        (ka, sa), (kb, sb) = k
        nid = len(nodes)
        nodes.append(((ka, sa), (kb, sb)))
        nodekey = ("n", nid)
        for e in list(pair_eqs.get(k, ())):
            s = items[e]
            if (ka, sa) in s:
                i1, i2, sgn = (ka, sa), (kb, sb), 1
            else:
                i1, i2, sgn = (ka, -sa), (kb, -sb), -1
            assert i2 in s, "pair bookkeeping desync"
            others = [x for x in s if x != i1 and x != i2]
            for x in others:
                for rem in (i1, i2):
                    pk = _canon_pair(rem, x)
                    counts[pk] -= 1
                    pair_eqs[pk].discard(e)
            counts[k] -= 1
            pair_eqs[k].discard(e)
            s.discard(i1)
            s.discard(i2)
            new_item = (nodekey, sgn)
            s.add(new_item)
            for x in others:
                pk = _canon_pair(new_item, x)
                counts[pk] += 1
                pair_eqs.setdefault(pk, set()).add(e)
                if counts[pk] >= 2:
                    heapq.heappush(heap, (-counts[pk], pk))
    eq_items = {e: sorted(s) for e, s in items.items()}
    chain_steps = sum(len(s) - 1 for s in items.values() if s)
    stats = {"D": len(monos), "occ": occ, "nodes": len(nodes),
             "chain_steps": chain_steps,
             "adders": len(nodes) + chain_steps}
    return monos, nodes, eq_items, stats


def eval_dag(monos, nodes, eq_items, params):
    """Evaluate every equation's value from concrete params
    through the DAG (exact F3). Returns {entry: value}."""
    mval = {}
    for i, m in enumerate(monos):
        a, b, c = m
        mval[i] = (params[a] * params[b] * params[c]) % 3
    nval = [0] * len(nodes)

    def ival(item):
        (kind, idx), sgn = item
        v = mval[idx] if kind == "m" else nval[idx]
        return v if sgn == 1 else (-v) % 3

    for nid, (ia, ib) in enumerate(nodes):
        nval[nid] = (ival(ia) + ival(ib)) % 3
    return {e: sum(ival(it) for it in its) % 3
            for e, its in eq_items.items()}


# ------------------------------------------------------------------
# Gadgets (replicated from p1cnf.py build_cnf; identical
# clause-for-clause semantics).

def _emit_adder(B, an, as_, bn, bs, on, os_):
    """(on, os_) <-> (an, as_) + (bn, bs_) over F3 in the
    (nz, is2) encoding: 18 clauses. Verbatim from
    build_cnf's per-equation chain step."""
    for av, ab in enumerate(_CNF_VB):
        for bv, bb in enumerate(_CNF_VB):
            cv = (av + bv) % 3
            cb = _CNF_VB[cv]
            ants = [_cnf_ant(an, ab[0]), _cnf_ant(as_, ab[1]),
                    _cnf_ant(bn, bb[0]), _cnf_ant(bs, bb[1])]
            B.add(*(ants + [_cnf_cons(on, cb[0])]))
            B.add(*(ants + [_cnf_cons(os_, cb[1])]))


def _emit_nbs(B, pn, ps, nnbs):
    """nnbs <-> negated is2 bit of the (pn, ps) value:
    -(nz, is2) = (nz, is2 ^ nz). 4 clauses, verbatim from
    build_cnf's monomial nbs block."""
    for pv in (0, 1):
        for xv_ in (0, 1):
            B.add(_cnf_ant(ps, pv), _cnf_ant(pn, xv_),
                  _cnf_cons(nnbs, pv ^ xv_))


def build_shared_cnf(part_idx, rhs):
    """CNF+SB+SHARE for one partition in the difference
    presentation. rhs: {pivot entry: value}. Returns
    (builder, info, dag) with dag = (monos, nodes,
    eq_items, stats)."""
    eqs = P.build_eqs(part_idx, P.PIVOTS)
    monos, nodes, eq_items, stats = build_dag(eqs)
    slots, slot_vars = P._slot_var_lists(part_idx)
    _s, _o, nvar = P.layout(part_idx)
    B = _CNFBuilder()
    cx = {j: B.var(("cx", j)) for j in range(nvar)}
    cy = {j: B.var(("cy", j)) for j in range(nvar)}
    for j in range(nvar):
        B.add(-cy[j], cx[j])
    # monomial gadgets: verbatim from build_cnf
    pxv, pyv, nbsv = {}, {}, {}
    for i, m in enumerate(monos):
        a, b, c = m
        px = B.var(("px",) + m)
        par = B.var(("par",) + m)
        py = B.var(("py",) + m)
        nbs = B.var(("nbs",) + m)
        pxv[i], pyv[i], nbsv[i] = px, py, nbs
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
    # shared-node gadgets: one adder + one nbs per node,
    # in creation (topological) order
    nnv, nsv, nnbsv = {}, {}, {}

    def item_bits(item):
        (kind, idx), sgn = item
        if kind == "m":
            return (pxv[idx], pyv[idx] if sgn == 1
                    else nbsv[idx])
        return (nnv[idx], nsv[idx] if sgn == 1
                else nnbsv[idx])

    for nid, (ia, ib) in enumerate(nodes):
        nn = B.var(("nn", nid))
        ns = B.var(("ns", nid))
        nnb = B.var(("nnbs", nid))
        nnv[nid], nsv[nid], nnbsv[nid] = nn, ns, nnb
        an, as_ = item_bits(ia)
        bn, bs = item_bits(ib)
        _emit_adder(B, an, as_, bn, bs, nn, ns)
        _emit_nbs(B, nn, ns, nnb)
    # per-equation chains over the shared items
    for e in P.PIVOTS:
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
    # SB1 + SB2: verbatim from build_cnf
    for vs in slot_vars:
        prev_nz = []
        for j in vs:
            B.add(*(prev_nz + [-cy[j]]))
            prev_nz = prev_nz + [cx[j]]
    for i in range(len(slots) - 1):
        if slots[i] != slots[i + 1]:
            continue
        A, Bv = slot_vars[i], slot_vars[i + 1]
        E = None
        for k in range(len(A)):
            an, ai = cx[A[k]], cy[A[k]]
            bn, bi = cx[Bv[k]], cy[Bv[k]]
            lt_ab = _cnf_lt_lit(B, ("lt", i, k, "ab"),
                                an, ai, bn, bi)
            lt_ba = _cnf_lt_lit(B, ("lt", i, k, "ba"),
                                bn, bi, an, ai)
            if E is None:
                B.add(-lt_ba)
            else:
                B.add(-E, -lt_ba)
            En = B.var(("lexeq", i, k))
            if E is not None:
                B.add(-En, E)
            B.add(-En, -lt_ab)
            B.add(-En, -lt_ba)
            if E is None:
                B.add(lt_ab, lt_ba, En)
            else:
                B.add(-E, lt_ab, lt_ba, En)
            E = En
    info = {"cx": cx, "cy": cy, "n_vars": B.n_vars,
            "n_clauses": len(B.clauses),
            "n_monos": stats["D"], "nodes": stats["nodes"],
            "adders": stats["adders"], "occ": stats["occ"]}
    return B, info, (monos, nodes, eq_items, stats)


# ------------------------------------------------------------------
# Gates: dagcheck (DAG == polynomials on random points) and
# plantcheck (functional evaluation of the whole CNF).

def dagcheck(part_idx, trials=200):
    eqs = P.build_eqs(part_idx, P.PIVOTS)
    monos, nodes, eq_items, stats = build_dag(eqs)
    _s, _o, nvar = P.layout(part_idx)
    rng = random.Random(69042)
    for t in range(trials):
        params = [rng.randrange(3) for _ in range(nvar)]
        got = eval_dag(monos, nodes, eq_items, params)
        want = P.eval_eqs(eqs, params)
        for e in P.PIVOTS:
            if got.get(e, 0) != want.get(e, 0):
                print(f"SHARE dagcheck partition {part_idx}: "
                      f"FAIL trial {t} entry {e}: DAG "
                      f"{got.get(e, 0)} != poly "
                      f"{want.get(e, 0)}", flush=True)
                print("verdict=FAIL", flush=True)
                return 1
    print(f"SHARE dagcheck partition {part_idx}: PASS "
          f"({trials} seeded assignments; D={stats['D']} "
          f"occ={stats['occ']} nodes={stats['nodes']} "
          f"adders={stats['adders']})", flush=True)
    print("verdict=PASS", flush=True)
    return 0


def share_plant_check(part_idx):
    """Solver-independent correctness control, mirroring
    p1cnf.cnf_plant_check: the seeded plant in normal form
    must satisfy EVERY clause of the shared CNF when all
    auxiliaries are evaluated functionally, and the normal
    form must assemble to the planted target exactly."""
    params0, target = P.plant_data(part_idx)
    params = P._cnf_normal_form(part_idx, params0)
    target2 = P.assemble_direct(part_idx, params)
    if not np.array_equal(np.array(target2) % 3,
                          np.array(target) % 3):
        print("sharecheckplant: normal form changed the "
              "assembly — NORMAL-FORM BUG", flush=True)
        print("verdict=FAIL", flush=True)
        return 1
    rhs = {e: int(target[e]) for e in P.PIVOTS}
    B, info, (monos, nodes, eq_items, _st) = \
        build_shared_cnf(part_idx, rhs)
    _s, _o, nvar = P.layout(part_idx)
    slots, slot_vars = P._slot_var_lists(part_idx)
    val = {}

    def setv(key, bit):
        val[B.map[key]] = bit

    def getv(key):
        return val[B.map[key]]

    for j in range(nvar):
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
    for e in P.PIVOTS:
        its = eq_items[e]
        if not its:
            continue
        cur = ival(its[0])
        for step, item in enumerate(its[1:]):
            cur = (cur + ival(item)) % 3
            bits = _CNF_VB[cur]
            setv(("sn", e, step), bits[0])
            setv(("ss", e, step), bits[1])
    for i in range(len(slots) - 1):
        if slots[i] != slots[i + 1]:
            continue
        A, Bv = slot_vars[i], slot_vars[i + 1]
        E = 1
        for k in range(len(A)):
            an = getv(("cx", A[k]))
            ai = getv(("cy", A[k]))
            bn = getv(("cx", Bv[k]))
            bi = getv(("cy", Bv[k]))
            res = {}
            for side, (xn, xi, yn, yi) in (
                    ("ab", (an, ai, bn, bi)),
                    ("ba", (bn, bi, an, ai))):
                pp = (1 - xn) & yn
                qq = xn & (1 - xi) & yi
                tag = ("lt", i, k, side)
                setv((tag, "p"), pp)
                setv((tag, "q"), qq)
                setv((tag,), pp | qq)
                res[side] = pp | qq
            En = E & (1 - res["ab"]) & (1 - res["ba"])
            setv(("lexeq", i, k), En)
            E = En
    missing = [v for v in range(1, B.n_vars + 1)
               if v not in val]
    if missing:
        print(f"sharecheckplant: {len(missing)} vars "
              "unevaluated", flush=True)
        print("verdict=FAIL", flush=True)
        return 1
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
    print(f"SHARE sharecheckplant partition {part_idx}: "
          f"vars={B.n_vars} clauses={len(B.clauses)}, "
          f"unsatisfied={bad}", flush=True)
    print(f"verdict={'PASS' if bad == 0 else 'FAIL'}",
          flush=True)
    return 0 if bad == 0 else 1


# ------------------------------------------------------------------
# Solve modes (solve_one.py patterns; caller enforces caps).

def _solve_cnf(B, info, nvar):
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
        params = [0] * nvar
        for j in range(nvar):
            if cx[j] in model:
                params[j] = 2 if cy[j] in model else 1
    solver.delete()
    verdict = ("SAT" if res is True else
               ("UNSAT" if res is False else "NC"))
    return verdict, params, wall


def _emit(rec, tag):
    path = os.path.join(_HERE, "out", tag + ".json")
    with open(path, "w") as f:
        json.dump(rec, f)
    print(f"SHARE {tag}: {rec['verdict']} "
          f"wall={rec.get('wall')} vars={rec.get('vars')} "
          f"clauses={rec.get('clauses')}", flush=True)
    return 0


def _judge_and_save(rec, part_idx, params, target, tag):
    terms = P.terms_of_params(part_idx, params)
    ok = P._judge_terms(terms, target)
    rec["witness_match"] = bool(ok)
    if ok:
        path = os.path.join(_HERE, "out", tag + "_scheme.json")
        with open(path, "w") as f:
            json.dump(P._scheme_dict(terms), f)
        rec["scheme"] = path
    else:
        rec["verdict"] = "ENCODINGBUG"
    return rec


def do_size(part_idx):
    rhs = {e: int(P.T_VEC[e]) for e in P.PIVOTS}
    t0 = time.time()
    B, info, _dag = build_shared_cnf(part_idx, rhs)
    print(f"SHARE size partition {part_idx}: "
          f"vars={info['n_vars']} "
          f"clauses={info['n_clauses']} "
          f"monomials={info['n_monos']} occ={info['occ']} "
          f"nodes={info['nodes']} adders={info['adders']} "
          f"(build {time.time() - t0:.1f}s)", flush=True)
    print("verdict=PASS", flush=True)
    return 0


def do_plant(part_idx):
    params0, target = P.plant_data(part_idx)
    rhs = {e: int(target[e]) for e in P.PIVOTS}
    B, info, _dag = build_shared_cnf(part_idx, rhs)
    _s, _o, nvar = P.layout(part_idx)
    rec = {"mode": "share_plant", "partition": part_idx,
           "engine": "cnf+sb+share(diff)",
           "vars": B.n_vars, "clauses": len(B.clauses),
           "nodes": info["nodes"],
           "plant_sha": P.plant_sha(params0)}
    verdict, got, wall = _solve_cnf(B, info, nvar)
    rec["verdict"] = verdict
    rec["wall"] = round(wall, 1)
    if verdict == "SAT":
        rec = _judge_and_save(rec, part_idx, got, target,
                              f"share_plant_{part_idx}")
    elif verdict == "UNSAT":
        rec["verdict"] = "ENCODINGBUG"
        rec["note"] = "UNSAT on a planted (satisfiable) " \
                      "instance"
    return _emit(rec, f"share_plant_{part_idx}")


def do_main(part_idx):
    rhs = {e: int(P.T_VEC[e]) for e in P.PIVOTS}
    B, info, _dag = build_shared_cnf(part_idx, rhs)
    _s, _o, nvar = P.layout(part_idx)
    rec = {"mode": "share_main", "partition": part_idx,
           "engine": "cnf+sb+share(diff)",
           "vars": B.n_vars, "clauses": len(B.clauses),
           "n_monos": info["n_monos"], "nodes": info["nodes"],
           "adders": info["adders"], "unknowns": nvar}
    verdict, got, wall = _solve_cnf(B, info, nvar)
    rec["verdict"] = verdict
    rec["wall"] = round(wall, 1)
    if verdict == "SAT":
        rec = _judge_and_save(rec, part_idx, got, P.T_VEC,
                              f"share_main_{part_idx}")
        if rec.get("witness_match"):
            print("=" * 70, flush=True)
            print(f"*** SHARE CANDIDATE: partition "
                  f"{part_idx} SAT — rank 22 over F3 in "
                  f"the P1 (translation C3xC3) ansatz shape "
                  f"ONLY. Scheme: {rec['scheme']}. "
                  f"checkp.py judgement must follow. ***",
                  flush=True)
            print("=" * 70, flush=True)
    return _emit(rec, f"share_main_{part_idx}")


def split_unknowns(part_idx, k=5):
    """cubes.py's deterministic split rule applied to THIS
    (difference) system: the k non-slot-leading unknowns
    with the highest distinct-monomial incidence, ties by
    layout order."""
    eqs = P.build_eqs(part_idx, P.PIVOTS)
    monos = sorted({m for poly in eqs.values()
                    for m in poly})
    inc = Counter()
    for m in monos:
        for j in set(m):
            inc[j] += 1
    _slots, slot_vars = P._slot_var_lists(part_idx)
    _s, _o, nvar = P.layout(part_idx)
    leads = {vs[0] for vs in slot_vars}
    ranked = sorted(
        (j for j in range(nvar) if j not in leads),
        key=lambda j: (-inc[j], j))
    split = ranked[:k]
    info = {"n_monos": len(monos), "nvar": nvar,
            "incidence": {j: inc[j] for j in split},
            "slot_leaders_excluded": sorted(leads)}
    return split, info


def do_cube(part_idx, cube_index):
    split, sinfo = split_unknowns(part_idx)
    assignment = []
    x = cube_index
    for j in split:
        assignment.append((j, x % 3))
        x //= 3
    rhs = {e: int(P.T_VEC[e]) for e in P.PIVOTS}
    B, info, _dag = build_shared_cnf(part_idx, rhs)
    cx, cy = info["cx"], info["cy"]
    base_clauses = len(B.clauses)
    nlits = 0
    for j, v in assignment:
        if v == 0:
            B.add(-cx[j])
            B.add(-cy[j])
        elif v == 1:
            B.add(cx[j])
            B.add(-cy[j])
        else:
            B.add(cx[j])
            B.add(cy[j])
        nlits += 2
    _s, _o, nvar = P.layout(part_idx)
    rec = {"mode": "share_cube", "partition": part_idx,
           "engine": "cnf+sb+share(diff)",
           "cube_index": cube_index,
           "split_unknowns": split,
           "assignment": {str(j): v for j, v in assignment},
           "incidence": {str(j): sinfo["incidence"][j]
                         for j in split},
           "vars": B.n_vars, "clauses": len(B.clauses),
           "base_clauses": base_clauses, "cube_lits": nlits,
           "nodes": info["nodes"]}
    verdict, got, wall = _solve_cnf(B, info, nvar)
    rec["verdict"] = verdict
    rec["wall"] = round(wall, 1)
    if verdict == "SAT":
        rec = _judge_and_save(
            rec, part_idx, got, P.T_VEC,
            f"share_cube_{part_idx}_{cube_index}")
        if rec.get("witness_match"):
            print("=" * 70, flush=True)
            print(f"*** SHARE CUBE CANDIDATE: partition "
                  f"{part_idx} cube {cube_index} SAT — "
                  f"rank 22 over F3 in the P1 ansatz shape "
                  f"ONLY. Scheme: {rec['scheme']}. ***",
                  flush=True)
            print("=" * 70, flush=True)
    return _emit(rec, f"share_cube_{part_idx}_{cube_index}")


def main(argv):
    mode = argv[0]
    part_idx = int(argv[1])
    if mode == "size":
        return do_size(part_idx)
    if mode == "dagcheck":
        return dagcheck(part_idx)
    if mode == "plantcheck":
        return share_plant_check(part_idx)
    if mode == "plant":
        return do_plant(part_idx)
    if mode == "main":
        return do_main(part_idx)
    if mode == "cube":
        return do_cube(part_idx, int(argv[2]))
    print(f"unknown mode {mode}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
