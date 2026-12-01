# f5_share.py — the repair-sharing encoder over F5
# (claims.md Item 43). Packaged copy of the campaign encoder
# (wave119/f5_share.py), archived as run. It reuses the
# campaign's wave113/f5cnf.py gadgets and p1cnf_share.py's
# build_dag (packaged), so it is archived for provenance and
# method reference rather than as a standalone entry point.
# No F5 verdict on <3,3,3> is claimed (data/f5-repair-sharing.md).
#
#!/usr/bin/env python3
"""
f5_share.py — Wave 137: the sharing-encoder method (Waves
129/133) applied to the F5 repair-shaped instances of
Wave 113 (T2 denominator ladder, first rung).

Placement: wave119/, beside p1cnf_share.py and gf9_share.py
— every sharing encoder of the campaign lives here; the
Wave 113 sources stay in wave113/ as read-only inputs.

THE WAVE 113 INSTANCES (recovered from wave113/REPORT.md,
wave113/gates.py, wave113/GATES.log — stated exactly):
  * Encoder under test there: wave113/f5cnf.py, the FULL
    rank-R <3,3,3> Brent system over F5. Entries are signed
    representatives {-2,-1,0,1,2} (a bijection on F5
    classes, so the bound is not a restriction), sign-
    magnitude (sign var + 2 mag vars, mag=3 forbidden,
    canonical zero), monomials schoolbook magnitude
    products + XOR sign + sm_to_tc (MONO_WIDTH=5), each
    equation a two's-complement adder tree (sum_width=9
    at R=22) with the mod-5 condition carried by a bounded
    slack (S = target + 5k, |k| <= 36, pin width W=10).
    Full R=22 system: 1,955,503 vars / 6,672,268 clauses.
  * TOY stage (R=1): TOY1 random target (numpy
    default_rng(20261125), entries uniform in {-2..2}) —
    CNF UNSAT, in agreement with gates.rank1_decide (the
    exact flattening-rank decider). TOY2 rank-1 plant
    (gates.make_plant(R=1, seed=777)) — CNF SAT,
    extraction assembles 0/729 mod 5.
  * PLANT stage (R=22): plant = gates.make_plant(R=22),
    i.e. default_rng(20261125) entries uniform in
    {-2..2} over (3,22,9); the target is the plant's OWN
    assembled tensor (not <3,3,3>'s T). C0: all 22 terms
    forced by assumptions — SAT, extraction identical to
    the plant. C0b: one flipped forced entry — UNSAT.
  * C1 (the planted REPAIR): terms 0..17 forced (486
    entries), terms 18..21 free (108 entries), target the
    plant tensor — SAT by construction. Wave 113 ran it
    ~3,380 s on the VM without deciding (NO CONCLUSION):
    the encoder was validated, a single monolithic
    CryptoMinisat run did not scale to free search.
  * C2 (free R=22 solve on the true target): NOT
    ATTEMPTED in Wave 113.

THIS MODULE. A repair-shaped instance is (R, target T,
frozen terms with fixed values in {-2..2}, free terms).
Its polynomial system is, per pivot e=(p,q,s):
    sum_{t free} U_t[p] V_t[q] W_t[s]
        == T[e] - sum_{t frozen} U_t[p] V_t[q] W_t[s] (mod 5)
with the frozen contribution folded into the right-hand
residue (exact integer fold, residue via f5cnf.signed_rep
— the mod-5 condition is all the CNF ever imposes, so
folding is semantics-preserving, not an approximation).
The system is then encoded with:
  1. the campaign's greedy shared addition DAG —
     p1cnf_share.build_dag, imported verbatim (same
     rule: repeatedly extract a most-frequent signed
     item pair, canonicalised up to a global sign flip,
     as one shared node);
  2. f5cnf's OWN gadgets, reused by calling the
     unbound methods of an uninitialised F5System
     prototype (_entry, _monomial, _pin_mod5's
     construction, entry_literals, extract, check), so
     the digit/variable scheme is literally f5cnf's;
  3. the one repetition this family actually has at the
     product level: the magnitude/sign of the entry-pair
     product U_t[p]*V_t[q] is computed ONCE per (t,p,q)
     and shared by the 9 monomials over s (f5cnf's
     factorisation is (U*V)*W; the shared object is
     exactly its first mul_u / first sign XOR);
  4. a mod-5 pin whose slack bound and widths are sized
     from the FREE-term count F (f5cnf's construction
     with KMAX/W generalised: KMAX = ceil((8F+2)/5),
     W = bit_length(8F + 5*KMAX + 2) + 1; at F=22 these
     reproduce f5cnf's KMAX=36, W=10 exactly — gated
     below against f5cnf._pin_mod5 itself).
The addition DAG is applied honestly: the step-0
measurement (mode `measure`, F5_SHARE.md) shows what it
finds on these systems before any CNF is built.

All arithmetic is exact integer arithmetic; no floats
appear anywhere in the semantics path (floats occur
only as wall-clock timings in records).

CLI modes (each writes wave119/out/f5share_<mode>.json):
  measure  step-0 sharing measurement on C1 + full-22
  field    gate (a): gadget agreement with f5cnf
  equiv    gate (c): DAG evaluation vs direct evaluation
  toy      gate (d): TOY1/TOY2 re-decided
  plant    gate (b): C1 plantcheck + flipped target
  sizes    naive f5cnf vs sharing sizes (C1, full-22)
  decide   TOY decides + C1-2free free solve (decide gate)
  c1free   C1 free solve, caller-capped (bonus; NC is NC)
"""
import importlib.util
import json
import os
import sys
import time
from collections import Counter

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.normpath(os.path.join(_HERE, ".."))
for _p in (_HERE, os.path.join(_ROOT, "wave110"),
           os.path.join(_ROOT, "wave113")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p1cnf_share as SH  # noqa: E402  (campaign DAG rule)
import f5cnf as F5  # noqa: E402  (read-only Wave 113 source)
import gates as G113  # noqa: E402  (make_plant, rank1_decide)
from s3cnf import Builder, tc_bits  # noqa: E402

build_dag = SH.build_dag
signed_rep = F5.signed_rep
ALLOWED = F5.ALLOWED
MONO_WIDTH = F5.MONO_WIDTH  # 5

OUTDIR = os.path.join(_HERE, "out")
os.makedirs(OUTDIR, exist_ok=True)

# Uninitialised F5System prototype: lets us call f5cnf's own
# gadget/judge methods (which depend only on mag_bits,
# entries, R, target — set explicitly) without building
# the 6.7M-clause system.
_proto = object.__new__(F5.F5System)
_proto.mag_bits = 2


def _emit(rec, tag):
    rec["tag"] = tag
    path = os.path.join(OUTDIR, f"f5share_{tag}.json")
    with open(path, "w") as f:
        json.dump(rec, f, indent=1, default=str)
    print(json.dumps(rec, indent=1, default=str), flush=True)
    print(f"record: {path}", flush=True)


# ------------------------------------------------------------------
# Instances (definitions exactly as Wave 113's gates.py)
# ------------------------------------------------------------------
def toy1_instance():
    rng = np.random.default_rng(20261125)
    T = rng.integers(-2, 3, size=(9, 9, 9)).astype(np.int64)
    return {"R": 1, "target": T, "frozen": {}, "free_terms": [0]}


def toy2_instance():
    plant, T = G113.make_plant(R=1, seed=777)
    return {"R": 1, "target": T, "frozen": {},
            "free_terms": [0]}, plant


def plant22():
    """The Wave 113 PLANT stage plant + its own tensor."""
    return G113.make_plant(R=22)  # seed 20261125


def c1_instance(nfree=4):
    """C1: plant22 target, terms 0..(21-nfree) frozen at the
    plant's values, the last nfree terms free. nfree=4 is
    Wave 113's C1 exactly."""
    plant, T = plant22()
    free = list(range(22 - nfree, 22))
    frozen = {t: np.array(plant[:, t, :]) for t in range(22)
              if t not in free}
    return {"R": 22, "target": T, "frozen": frozen,
            "free_terms": free}, plant


def full22_instance():
    return {"R": 22, "target": F5.target333(), "frozen": {},
            "free_terms": list(range(22))}


def laderman_mod5():
    """Laderman's 23-term rank-23 scheme over the integers,
    reduced mod 5 into signed representatives — the seed
    of the real-target repair instances in the attack
    spec. (Only its first 22 terms can enter an R=22
    repair; the spec in F5_SHARE.md says exactly how.)"""
    lad = _load_laderman()
    red = np.vectorize(signed_rep)(lad).astype(np.int64)
    j = object.__new__(F5.F5System)
    j.target = np.vectorize(signed_rep)(
        F5.target333()).astype(np.int64)
    assert j.check(red) == 0, "Laderman mod-5 reduction fails"
    return red


def _load_laderman():
    """Laderman's rank-23 scheme over Q from the campaign's
    verified artefact results/wave4_333_r23_Q_laderman.json
    (result-JSON format: U/V/W are [p][t] matrices, 9x23).
    Returns a (3,23,9) integer array in (leg,t,p) layout.
    laderman_mod5() self-checks the reduction by exact
    mod-5 assembly against target333 before trusting it."""
    path = os.path.join(_ROOT, "results",
                        "wave4_333_r23_Q_laderman.json")
    with open(path) as f:
        d = json.load(f)
    arr = np.array([d["U"], d["V"], d["W"]], dtype=np.int64)
    assert arr.shape == (3, 9, 23), arr.shape
    return np.ascontiguousarray(arr.transpose(0, 2, 1))


# ------------------------------------------------------------------
# Polynomial system of a repair instance
# ------------------------------------------------------------------
def build_eqs(inst):
    """Returns (eqs, const, rhs): eqs[(p,q,s)] = {(t,p,q,s): 1}
    over the free terms; const[(p,q,s)] = exact integer sum of
    the frozen monomials; rhs[(p,q,s)] = signed_rep(T - const),
    the residue the free sum must hit mod 5."""
    R, T = inst["R"], inst["target"]
    frozen, free = inst["frozen"], inst["free_terms"]
    eqs, const, rhs = {}, {}, {}
    for p in range(9):
        for q in range(9):
            for s in range(9):
                c = 0
                for t, vals in frozen.items():
                    c += (int(vals[0, p]) * int(vals[1, q])
                          * int(vals[2, s]))
                const[(p, q, s)] = c
                eqs[(p, q, s)] = {(t, p, q, s): 1 for t in free}
                rhs[(p, q, s)] = signed_rep(
                    int(T[p, q, s]) - c)
    return eqs, const, rhs


def pair_stats(eqs):
    """Product-level repetition: entry-pair products inside
    monomials. A monomial (t,p,q,s) contains the pairs
    (U_t[p],V_t[q]), (U_t[p],W_t[s]), (V_t[q],W_t[s]).
    Returns per-orientation (distinct, occurrences, freq
    histogram)."""
    out = {}
    for name, keyf in (
            ("UV", lambda m: (m[0], m[1], m[2])),
            ("UW", lambda m: (m[0], m[1], m[3])),
            ("VW", lambda m: (m[0], m[2], m[3]))):
        cnt = Counter()
        for poly in eqs.values():
            for m in poly:
                cnt[keyf(m)] += 1
        out[name] = {
            "distinct": len(cnt),
            "occ": sum(cnt.values()),
            "freq_hist": dict(sorted(
                Counter(cnt.values()).items()))}
    return out


def pair_freq_hist(eqs):
    """Addition-level pair frequencies of the ORIGINAL
    system, exactly share_measure.simulate's histogram:
    canonical signed item pairs co-occurring in an
    equation's item set."""
    hist = Counter()
    for poly in eqs.values():
        items = {((("m", m)), 1) for m in poly}
        sl = sorted(items)
        for x in range(len(sl)):
            for y in range(x + 1, len(sl)):
                hist[SH._canon_pair(sl[x], sl[y])] += 1
    return dict(sorted(Counter(hist.values()).items()))


def eval_dag_f5(monos, nodes, eq_items, const, values):
    """Integer evaluation of the DAG. values: {(leg,t,p): int}
    (legs 0,1,2 = U,V,W). Returns {(p,q,s): int} — the full
    equation value including the folded frozen constant.
    Mirrors p1cnf_share.eval_dag's structure; the arithmetic
    is exact integer (F5's semantics live in the pin, the
    sums themselves are integer sums)."""
    mval = {}
    for i, (t, p, q, s) in enumerate(monos):
        mval[i] = (values[(0, t, p)] * values[(1, t, q)]
                   * values[(2, t, s)])
    nval = [0] * len(nodes)

    def ival(item):
        (kind, idx), sgn = item
        v = mval[idx] if kind == "m" else nval[idx]
        return v if sgn == 1 else -v

    for nid, (ia, ib) in enumerate(nodes):
        nval[nid] = ival(ia) + ival(ib)
    out = {}
    for e, items in eq_items.items():
        out[e] = const[e] + sum(ival(it) for it in items)
    return out


def eval_direct(eqs, const, values):
    out = {}
    for e, poly in eqs.items():
        tot = const[e]
        for (t, p, q, s) in poly:
            tot += (values[(0, t, p)] * values[(1, t, q)]
                    * values[(2, t, s)])
        out[e] = tot
    return out


# ------------------------------------------------------------------
# The generalised mod-5 pin (f5cnf._pin_mod5's construction,
# slack bound and widths sized from the free-term count F)
# ------------------------------------------------------------------
def pin_params(F):
    kmax = -(-(8 * F + 2) // 5)          # ceil((8F+2)/5)
    mag_bits = max(1, kmax.bit_length())
    W = (8 * F + 5 * kmax + 2).bit_length() + 1
    sum_width = max(2, (F * 8).bit_length() + 1)
    return {"kmax": kmax, "mag_bits": mag_bits, "W": W,
            "sum_width": sum_width}


def pin_mod5_gen(b, s_bits, target_val, F):
    """Identical construction to f5cnf.F5System._pin_mod5
    (slack sign-magnitude, forbidden magnitudes, canonical
    zero, sm_to_tc, 5k = k + (k<<2), pin S-(target+5k) = 0
    bitwise) with (KMAX, mag bits, W) from pin_params(F).
    At F=22 it reproduces f5cnf's constants exactly."""
    pp = pin_params(F)
    kmax, mag_bits, W = pp["kmax"], pp["mag_bits"], pp["W"]
    sign = b.new_var()
    mag = [b.new_var() for _ in range(mag_bits)]
    for v in range(1 << mag_bits):
        if v > kmax:
            b.add(*[(-mag[j] if (v >> j) & 1 else mag[j])
                    for j in range(mag_bits)])
    b.add(-sign, *mag)
    k_tc = b.sm_to_tc(mag, sign, W)
    k_sh = [-b.TRUE, -b.TRUE] + k_tc[: W - 2]
    fivek = b.add_tc(k_tc, k_sh, W)
    tgt = [b.TRUE if bit else -b.TRUE
           for bit in tc_bits(target_val, W)]
    rhs = b.add_tc(fivek, tgt, W)
    neg = _proto._neg_tc(b, rhs)
    diff = b.add_tc(b.extend_tc(s_bits, W), neg, W)
    for bit in diff:
        b.add(-bit)


# ------------------------------------------------------------------
# The sharing encoder for one repair instance
# ------------------------------------------------------------------
class F5ShareSystem:
    """CNF for one repair-shaped F5 Brent instance.

    share_pairs=True (default): the (U*V) magnitude product
    and sign XOR are built once per (t,p,q) and shared by
    the 9 monomials over s. share_pairs=False is the
    ablation: every monomial uses f5cnf._monomial verbatim
    (folding + sized pin only). dag_override is a test hook
    (synthetic systems for the gate suite)."""

    def __init__(self, inst, share_pairs=True, dag_override=None):
        self.inst = inst
        self.R = inst["R"]
        self.free_terms = list(inst["free_terms"])
        self.F = len(self.free_terms)
        self.share_pairs = share_pairs
        self.target = np.vectorize(signed_rep)(
            inst["target"]).astype(np.int64)
        self.eqs, self.const, self.rhs = build_eqs(inst)
        if dag_override is None:
            (self.monos, self.nodes,
             self.eq_items, self.dag_stats) = build_dag(self.eqs)
        else:
            (self.monos, self.nodes,
             self.eq_items, self.dag_stats) = dag_override
        # all item signs in this family are +1 (every monomial
        # coefficient is +1 and extraction preserves that);
        # the encoder asserts it rather than assuming silence.
        for (ia, ib) in self.nodes:
            assert ia[1] == 1 and ib[1] == 1, "negative DAG item"
        for items in self.eq_items.values():
            for it in items:
                assert it[1] == 1, "negative DAG item"
        self.pp = pin_params(self.F)
        self.sum_width = self.pp["sum_width"]
        self._build_cnf()
        # f5cnf's own solve-side code, bound to this system's
        # entries/target: entry_literals, extract, check are
        # literally wave113's.
        j = object.__new__(F5.F5System)
        j.mag_bits = 2
        j.R = self.R
        j.entries = self.entries
        j.target = self.target
        self._judge = j

    # -- CNF construction --
    def _build_cnf(self):
        b = Builder()
        self.b = b
        free = set(self.free_terms)
        self.entries = {}
        for leg in range(3):
            for t in self.free_terms:
                for p in range(9):
                    self.entries[(leg, t, p)] = _proto._entry(b)
        # shared entry-pair products (the (U*V) factor of
        # f5cnf._monomial's factorisation), once per (t,p,q)
        pair_mag, pair_sign = {}, {}
        if self.share_pairs:
            for t in self.free_terms:
                for p in range(9):
                    su, mu = self.entries[(0, t, p)]
                    for q in range(9):
                        sv, mv = self.entries[(1, t, q)]
                        pair_mag[(t, p, q)] = b.mul_u(mu, mv)
                        pair_sign[(t, p, q)] = b.xor_g(su, sv)
        # monomial gadgets, one per DISTINCT monomial
        mono_bits = {}
        for m in self.monos:
            t, p, q, s = m
            if self.share_pairs:
                sw, mw = self.entries[(2, t, s)]
                mag = b.mul_u(pair_mag[(t, p, q)], mw)
                mag = mag[: MONO_WIDTH - 1]
                sign = b.xor_g(pair_sign[(t, p, q)], sw)
                mono_bits[m] = b.sm_to_tc(mag, sign, MONO_WIDTH)
            else:
                mono_bits[m] = _proto._monomial(
                    b, self.entries[(0, t, p)],
                    self.entries[(1, t, q)],
                    self.entries[(2, t, s)])
        mid = {m: i for i, m in enumerate(self.monos)}

        def item_bits(item):
            (kind, idx), _sgn = item
            if kind == "m":
                return mono_bits[self.monos[idx]]
            return node_bits[idx]

        node_bits = []
        for (ia, ib) in self.nodes:
            node_bits.append(b.add_tc(item_bits(ia),
                                      item_bits(ib),
                                      self.sum_width))
        # equations: chain the DAG items, pin mod 5
        for e in sorted(self.eq_items):
            items = self.eq_items[e]
            acc = item_bits(items[0])
            for it in items[1:]:
                acc = b.add_tc(acc, item_bits(it),
                               self.sum_width)
            pin_mod5_gen(b, acc, self.rhs[e], self.F)
        self.nvars = b.nvars
        self.clauses = b.clauses

    # -- solving / extraction (f5cnf's code via the judge) --
    def new_solver(self):
        from pycryptosat import Solver
        s = Solver()
        for cl in self.clauses:
            s.add_clause(cl)
        return s

    def entry_literals(self, t, leg, p, value):
        return self._judge.entry_literals(t, leg, p, value)

    def free_entry_literals(self, scheme):
        """Assumption literals forcing every FREE entry to
        the values of `scheme` ((3,R,9) int array)."""
        lits = []
        for leg in range(3):
            for t in self.free_terms:
                for p in range(9):
                    lits += self.entry_literals(
                        t, leg, p, int(scheme[leg, t, p]))
        return lits

    def extract(self, model):
        """Full (3,R,9) scheme: free entries from the model
        (f5cnf.extract), frozen entries from the instance."""
        out = self._judge.extract(model)
        for t, vals in self.inst["frozen"].items():
            out[:, t, :] = vals
        return out

    def check(self, scheme):
        """f5cnf.check: wrong-entry count of 729, mod 5."""
        return self._judge.check(scheme)


def count_unsat(clauses, model):
    n = 0
    for cl in clauses:
        if not any(bool(model[abs(l)]) == (l > 0) for l in cl):
            n += 1
    return n


def _solve(clauses, assumptions=()):
    from pycryptosat import Solver
    s = Solver()
    for cl in clauses:
        s.add_clause(cl)
    return s.solve(assumptions=list(assumptions))


def _entry_lits_of(entry, value):
    sign, mag = entry
    lits = [sign if value < 0 else -sign]
    m = abs(value)
    for j in range(len(mag)):
        lits.append(mag[j] if (m >> j) & 1 else -mag[j])
    return lits


def _tc_value(model, bits):
    v = 0
    for j, var in enumerate(bits):
        if model[var]:
            v |= 1 << j
    if bits and model[bits[-1]]:
        v -= 1 << len(bits)
    return v


# ------------------------------------------------------------------
# Mode: measure (step 0 — before any CNF)
# ------------------------------------------------------------------
def do_measure():
    rec = {"what": "step-0 sharing measurement, Wave 129 rule "
                   "(share_measure.simulate / p1cnf_share.build_dag) "
                   "on the F5 polynomial systems"}
    for name, inst in (("c1", c1_instance()[0]),
                       ("full22", full22_instance())):
        eqs, const, rhs = build_eqs(inst)
        t0 = time.time()
        monos, nodes, eq_items, st = build_dag(eqs)
        rec[name] = {
            "n_free_terms": len(inst["free_terms"]),
            "D_distinct_monomials": st["D"],
            "occ_monomial_occurrences": st["occ"],
            "multiplicity": st["occ"] / st["D"],
            "pair_freq_hist_original": pair_freq_hist(eqs),
            "dag_nodes": st["nodes"],
            "adders_naive": st["occ"] - len(eqs),
            "adders_after_dag": st["adders"],
            "entry_pair_products": pair_stats(eqs),
            "sim_wall_s": round(time.time() - t0, 2)}
    _emit(rec, "measure")
    return 0


# ------------------------------------------------------------------
# Gate (a): field / arithmetic agreement with f5cnf
# ------------------------------------------------------------------
def do_field():
    checks = {}
    # signed_rep: imported from f5cnf (not reimplemented);
    # verify against an independent local reference.
    def ref(x):
        r = int(x) % 5
        return r if r <= 2 else r - 5
    checks["signed_rep_range_-500..500"] = all(
        signed_rep(x) == ref(x) for x in range(-500, 501))

    # entry gadget (f5cnf._entry itself): the 8 (sign, mag)
    # bit combos decode bijectively to {-2..2}; mag=3 and
    # (sign=1, mag=0) are excluded by the clauses.
    b = Builder()
    sign, mag = _proto._entry(b)
    seen = {}
    excluded = []
    for s in (0, 1):
        for m in range(4):
            lits = [sign if s else -sign,
                    mag[0] if m & 1 else -mag[0],
                    mag[1] if m & 2 else -mag[1]]
            sat, _model = _solve(b.clauses, lits)
            if sat:
                seen[(s, m)] = -m if s else m
            else:
                excluded.append((s, m))
    checks["entry_gadget"] = {
        "sat_combos": {str(k): v for k, v in seen.items()},
        "excluded_combos": excluded,
        "bijective_to_allowed": sorted(seen.values()) == ALLOWED
        and sorted(excluded) == [(0, 3), (1, 0), (1, 3)]}

    # monomial gadgets: f5cnf._monomial AND the shared-pair
    # path, all 125 entry-value triples, read off the model.
    b = Builder()
    eu = _proto._entry(b)
    ev = _proto._entry(b)
    ew = _proto._entry(b)
    mono_a = _proto._monomial(b, eu, ev, ew)
    pmag = b.mul_u(eu[1], ev[1])
    psign = b.xor_g(eu[0], ev[0])
    mag2 = b.mul_u(pmag, ew[1])[: MONO_WIDTH - 1]
    mono_b = b.sm_to_tc(mag2, b.xor_g(psign, ew[0]), MONO_WIDTH)
    ok_a = ok_b = 0
    for u in ALLOWED:
        for v in ALLOWED:
            for w in ALLOWED:
                lits = (_entry_lits_of(eu, u)
                        + _entry_lits_of(ev, v)
                        + _entry_lits_of(ew, w))
                sat, model = _solve(b.clauses, lits)
                assert sat
                if _tc_value(model, mono_a) == u * v * w:
                    ok_a += 1
                if _tc_value(model, mono_b) == u * v * w:
                    ok_b += 1
    checks["monomial_gadget_f5cnf"] = f"{ok_a}/125"
    checks["monomial_gadget_shared_pair"] = f"{ok_b}/125"

    # pin gadgets: satisfiability over the full achievable
    # sum range must be exactly S == target (mod 5).
    def pin_verdicts(pin_fn, width, s_range, targets):
        out = {}
        for S in s_range:
            for tgt in targets:
                bb = Builder()
                inp = [bb.new_var() for _ in range(width)]
                pin_fn(bb, inp, tgt)
                bits = tc_bits(S, width)
                lits = [var if bit else -var
                        for var, bit in zip(inp, bits)]
                sat, _ = _solve(bb.clauses, lits)
                out[(S, tgt)] = bool(sat)
        return out

    def agree(verdicts):
        return all(sat == ((S - t) % 5 == 0)
                   for (S, t), sat in verdicts.items())

    rng22 = range(-176, 177)
    v_f5 = pin_verdicts(
        lambda bb, bits, t: _proto._pin_mod5(bb, bits, t),
        F5.SUM_WIDTH, rng22, ALLOWED)
    pp22 = pin_params(22)
    v_gen22 = pin_verdicts(
        lambda bb, bits, t: pin_mod5_gen(bb, bits, t, 22),
        pp22["sum_width"], rng22, ALLOWED)
    checks["pin_f5cnf_R22"] = {
        "cases": len(v_f5), "agrees_mod5_rule": agree(v_f5),
        "params": {"KMAX": F5.KMAX, "W": F5.W}}
    checks["pin_gen_F22"] = {
        "cases": len(v_gen22), "agrees_mod5_rule": agree(v_gen22),
        "agrees_f5cnf_pin": v_gen22 == v_f5, "params": pp22}
    for F in (1, 2, 4, 5):
        pp = pin_params(F)
        vv = pin_verdicts(
            lambda bb, bits, t, F=F: pin_mod5_gen(bb, bits, t, F),
            pp["sum_width"], range(-8 * F, 8 * F + 1), ALLOWED)
        checks[f"pin_gen_F{F}"] = {
            "cases": len(vv), "agrees_mod5_rule": agree(vv),
            "params": pp}
    rec = {"gate": "FIELD", "checks": checks,
           "pass": bool(checks["signed_rep_range_-500..500"])
           and checks["entry_gadget"]["bijective_to_allowed"]
           and ok_a == 125 and ok_b == 125
           and checks["pin_f5cnf_R22"]["agrees_mod5_rule"]
           and checks["pin_gen_F22"]["agrees_mod5_rule"]
           and checks["pin_gen_F22"]["agrees_f5cnf_pin"]
           and all(checks[f"pin_gen_F{F}"]["agrees_mod5_rule"]
                   for F in (1, 2, 4, 5))}
    _emit(rec, "field")
    return 0 if rec["pass"] else 1


# ------------------------------------------------------------------
# Gate (c): DAG evaluation vs direct polynomial evaluation
# ------------------------------------------------------------------
def do_equiv():
    rng = np.random.default_rng(20261130)
    inst, _plant = c1_instance()
    eqs, const, rhs = build_eqs(inst)
    monos, nodes, eq_items, st = build_dag(eqs)
    trials = 250
    bad = 0
    for _ in range(trials):
        values = {}
        for leg in range(3):
            for t in inst["free_terms"]:
                for p in range(9):
                    values[(leg, t, p)] = int(
                        rng.integers(-2, 3))
        a = eval_dag_f5(monos, nodes, eq_items, const, values)
        d = eval_direct(eqs, const, values)
        if a != d:
            bad += 1
    # synthetic system with genuine pair repetition, to
    # exercise DAG nodes (Brent systems never produce any):
    pool = monos[:40]
    seqs, sconst = {}, {}
    for i in range(60):
        pick = rng.choice(len(pool), size=6, replace=False)
        seqs[i] = {pool[j]: 1 for j in pick}
        sconst[i] = 0
    smonos, snodes, sitems, sst = build_dag(seqs)
    sbad = 0
    for _ in range(200):
        values = {}
        for leg in range(3):
            for t in inst["free_terms"]:
                for p in range(9):
                    values[(leg, t, p)] = int(
                        rng.integers(-2, 3))
        a = eval_dag_f5(smonos, snodes, sitems, sconst, values)
        d = eval_direct(seqs, sconst, values)
        if a != d:
            sbad += 1
    rec = {"gate": "EQUIV",
           "c1": {"trials": trials, "mismatches": bad,
                  "dag_nodes": st["nodes"]},
           "synthetic": {"equations": 60, "pool": 40,
                         "dag_nodes": sst["nodes"],
                         "trials": 200, "mismatches": sbad},
           "pass": bad == 0 and sbad == 0 and sst["nodes"] > 0}
    _emit(rec, "equiv")
    return 0 if rec["pass"] else 1


# ------------------------------------------------------------------
# Gates (b) and (d): plant / decide
# ------------------------------------------------------------------
def do_toy():
    rec = {"gate": "DECIDE-toy"}
    inst1 = toy1_instance()
    sys1 = F5ShareSystem(inst1)
    t0 = time.time()
    sat, _ = sys1.new_solver().solve()
    w1 = time.time() - t0
    flat = G113.rank1_decide(inst1["target"])
    rec["toy1"] = {"cnf": "SAT" if sat else "UNSAT",
                   "flattening_decider_rank<=1": bool(flat),
                   "agree": bool(sat) == bool(flat),
                   "vars": sys1.nvars,
                   "clauses": len(sys1.clauses),
                   "wall_s": round(w1, 2)}
    inst2, plant = toy2_instance()
    sys2 = F5ShareSystem(inst2)
    t0 = time.time()
    sat, model = sys2.new_solver().solve()
    w2 = time.time() - t0
    wrong = None
    if sat:
        wrong = sys2.check(sys2.extract(model))
    rec["toy2"] = {"cnf": "SAT" if sat else "UNSAT",
                   "assembly_wrong_of_729": wrong,
                   "vars": sys2.nvars,
                   "clauses": len(sys2.clauses),
                   "wall_s": round(w2, 2)}
    rec["pass"] = (rec["toy1"]["agree"] and sat
                   and wrong == 0)
    _emit(rec, "toy")
    return 0 if rec["pass"] else 1


def do_plant():
    inst, plant = c1_instance()
    rec = {"gate": "PLANT-C1"}
    t0 = time.time()
    sysc = F5ShareSystem(inst)
    rec["build_s"] = round(time.time() - t0, 1)
    rec["vars"] = sysc.nvars
    rec["clauses"] = len(sysc.clauses)
    t0 = time.time()
    sat, model = sysc.new_solver().solve(
        assumptions=sysc.free_entry_literals(plant))
    rec["forced_plant"] = {
        "verdict": "SAT" if sat else "UNSAT",
        "wall_s": round(time.time() - t0, 2)}
    if sat:
        rec["forced_plant"]["unsatisfied_clauses"] = count_unsat(
            sysc.clauses, model)
        ext = sysc.extract(model)
        rec["forced_plant"]["extraction_identical_to_plant"] = bool(
            np.array_equal(ext, plant))
        rec["forced_plant"]["assembly_wrong_of_729"] = sysc.check(
            ext)
    # flipped target: one entry +1 (residue shifts by 1)
    Tf = np.array(inst["target"])
    Tf[0, 0, 0] += 1
    instf = {"R": 22, "target": Tf, "frozen": inst["frozen"],
             "free_terms": inst["free_terms"]}
    sysf = F5ShareSystem(instf)
    t0 = time.time()
    satf, _ = sysf.new_solver().solve(
        assumptions=sysf.free_entry_literals(plant))
    rec["flipped_target"] = {
        "forced_plant_verdict": "SAT" if satf else "UNSAT",
        "wall_s": round(time.time() - t0, 2),
        "plant_assembly_wrong_vs_flipped_target": sysf.check(
            plant)}
    rec["pass"] = bool(
        rec["forced_plant"]["verdict"] == "SAT"
        and rec["forced_plant"].get("unsatisfied_clauses") == 0
        and rec["forced_plant"].get(
            "extraction_identical_to_plant")
        and rec["forced_plant"].get(
            "assembly_wrong_of_729") == 0
        and not satf
        and rec["flipped_target"][
            "plant_assembly_wrong_vs_flipped_target"] >= 1)
    _emit(rec, "plant")
    return 0 if rec["pass"] else 1


def do_sizes():
    rec = {"what": "naive f5cnf vs f5_share sizes"}
    t0 = time.time()
    naive = F5.F5System(R=22, target=F5.target333())
    rec["naive_f5cnf_full22"] = {
        "vars": naive.nvars, "clauses": len(naive.clauses),
        "build_s": round(time.time() - t0, 1),
        "note": "this CNF *is* the naive C1 encoding too: "
                "Wave 113 freezes terms by assumptions on "
                "this same full system"}
    t0 = time.time()
    sh = F5ShareSystem(full22_instance())
    rec["share_full22"] = {
        "vars": sh.nvars, "clauses": len(sh.clauses),
        "build_s": round(time.time() - t0, 1),
        "dag": sh.dag_stats}
    inst, _ = c1_instance()
    t0 = time.time()
    sc = F5ShareSystem(inst, share_pairs=True)
    rec["share_c1"] = {
        "vars": sc.nvars, "clauses": len(sc.clauses),
        "build_s": round(time.time() - t0, 1), "dag": sc.dag_stats,
        "pin_params": sc.pp}
    t0 = time.time()
    sn = F5ShareSystem(inst, share_pairs=False)
    rec["folded_naive_c1_ablation"] = {
        "vars": sn.nvars, "clauses": len(sn.clauses),
        "build_s": round(time.time() - t0, 1),
        "note": "folding + sized pin + f5cnf._monomial "
                "verbatim, NO pair sharing — isolates the "
                "pair-sharing contribution"}
    _emit(rec, "sizes")
    return 0


def do_decide():
    rec = {"gate": "DECIDE"}
    inst2, _plant = c1_instance(nfree=2)
    sys2 = F5ShareSystem(inst2)
    t0 = time.time()
    sat, model = sys2.new_solver().solve()
    w = time.time() - t0
    entry = {"instance": "C1-2free (terms 0..19 frozen at the "
                         "plant, 20..21 free; planted, SAT by "
                         "construction)",
             "verdict": "SAT" if sat else "UNSAT",
             "wall_s": round(w, 2), "vars": sys2.nvars,
             "clauses": len(sys2.clauses)}
    if sat:
        ext = sys2.extract(model)
        entry["assembly_wrong_of_729"] = sys2.check(ext)
        entry["free_terms_recovered"] = bool(np.array_equal(
            ext[:, sys2.free_terms, :],
            _plant[:, sys2.free_terms, :]))
    rec["c1_2free"] = entry
    rec["pass"] = bool(sat and entry.get(
        "assembly_wrong_of_729") == 0)
    _emit(rec, "decide")
    return 0 if rec["pass"] else 1


def do_c1free():
    inst, plant = c1_instance()
    sysc = F5ShareSystem(inst)
    rec = {"gate": "C1-FREE-SOLVE (bonus; NC is recorded as NC)",
           "vars": sysc.nvars, "clauses": len(sysc.clauses)}
    t0 = time.time()
    sat, model = sysc.new_solver().solve()
    rec["wall_s"] = round(time.time() - t0, 1)
    rec["verdict"] = "SAT" if sat else "UNSAT"
    if sat:
        ext = sysc.extract(model)
        rec["assembly_wrong_of_729"] = sysc.check(ext)
        rec["matches_plant_free_terms"] = bool(np.array_equal(
            ext[:, sysc.free_terms, :],
            plant[:, sysc.free_terms, :]))
        np.save(os.path.join(OUTDIR, "f5share_c1_scheme.npy"),
                ext)
    _emit(rec, "c1free")
    return 0


def main(argv):
    mode = argv[1] if len(argv) > 1 else "all"
    if mode == "measure":
        return do_measure()
    if mode == "field":
        return do_field()
    if mode == "equiv":
        return do_equiv()
    if mode == "toy":
        return do_toy()
    if mode == "plant":
        return do_plant()
    if mode == "sizes":
        return do_sizes()
    if mode == "decide":
        return do_decide()
    if mode == "c1free":
        return do_c1free()
    if mode == "all":
        rc = 0
        for fn in (do_measure, do_field, do_equiv, do_toy,
                   do_plant, do_sizes, do_decide):
            rc |= fn()
        return rc
    print(f"unknown mode {mode}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
