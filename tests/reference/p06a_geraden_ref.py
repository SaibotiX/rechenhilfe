"""Independent reference implementation for package p06a (geraden).

Written from the textbook formulas for lines and vectors listed below, independently of
tests/vectors/p06a_geraden_expected.py.

Decisions (zero tests, parallelism, "liegt auf g") are made with exact rational arithmetic
(fractions.Fraction; a typed decimal such as 1.5 is taken at its exact decimal value), the
numbers are evaluated with mpmath at 40 digits and converted to float at the end.
Where possible a DIFFERENT formula than the obvious implementation is used, so that the two
implementations do not share a mistake:

  lines  parametric form         X = P + t*g                    (R^2 and R^3)
         explicit form           y = k*x + d,  k = tan(alpha)
         general form            a*x + b*y = c
         normal form             n*X = n*P,  n || (a, b) for (a, b) != (0, 0)
  vectors PQ = Q - P;  normal vector n = k*(-a2, a1);  cos(phi) = a*b / (|a|*|b|)

  reference formulas used here
    gerade2p / geradepr : k = Delta y / Delta x = g2/g1,  d = p2 - k*p1, alpha = atan(k) [deg],
                          vertical line (g1 = 0): alpha = 90 deg, no k, no d, x-intercept = p1;
                          n = (-g2, g1) (normal vector with k = 1), c = n*P (from n*X = n*P)
    geradepn            : k = -n1/n2, d = p2 - k*p1, direction (-n2, n1), c = n*P
    geradekd            : -k*x + y = d  ->  a = -k, b = 1, c = d, n = (-k, 1), g = (1, k), P = (0|d)
                          (the canonical textbook choices)
    geradeabc           : n = (a, b), g = (-b, a), P = (0 | c/b) resp. (c/a | 0) if b = 0
    schnittpunkt        : x from k1*x + d1 = k2*x + d2, y = k2*x + d2 (other line than the
                          implementation), angle = acute angle between the direction vectors
                          (1, k1), (1, k2) with the cosine formula
    schnittpar          : t*g1 - s*g2 = P2 - P1 solved with Cramer's rule on a 2x2 minor,
                          the remaining equation checked exactly (windschief), angle with arccos
    punktaufgerade      : t from one coordinate with g_i != 0, then all coordinates checked exactly
    abstandpunktg       : foot point F = P + t0*g, t0 = (Q-P)*g / g*g, distance |Q - F|
    steigungswinkel     : atan(k) in degrees;  steigung: tan(alpha deg), alpha = 90 + m*180 -> error

Running this file writes tests/vectors/p06a_geraden.verify.json (fixed random seed).
"""
import json
import os
import random
from fractions import Fraction as Fr

import mpmath as mp

mp.mp.dps = 40

ERR = "ERR"  # the function must answer with a "Fehler: ..." string

# labels of the result tables (interface of the Basic functions)
L_K = "Steigung k"
L_D = "Abschnitt d"
L_W = "Winkel α (°)"
L_RV = "Richtungsvektor"
L_NV = "Normalvektor"
L_A = "a (a·x+b·y=c)"
L_B = "b (a·x+b·y=c)"
L_C = "c (a·x+b·y=c)"
L_X0 = "Nullstelle"
L_PF = "Parameterform"
L_SP = "Schnittpunkt"
L_SX = "Schnittpunkt x"
L_SY = "Schnittpunkt y"
L_SW = "Schnittwinkel(°)"
L_T = "t (Gerade 1)"
L_S = "s (Gerade 2)"


# ----------------------------------------------------------------------------- input values
class Sym:
    """A symbolic exact input such as sqrt(3): calculator text + numeric value (no exact decisions)."""

    def __init__(self, text, value):
        self.text = text
        self.value = mp.mpf(value)


class Dec:
    """A decimal number typed by the user, e.g. Dec("1.5")."""

    def __init__(self, text):
        self.text = text
        self.frac = Fr(text)


def is_exact(v):
    if isinstance(v, (list, tuple)):
        return all(is_exact(z) for z in v)
    return isinstance(v, (int, Fr))


def has_sym(v):
    if isinstance(v, (list, tuple)):
        return any(has_sym(z) for z in v)
    return isinstance(v, Sym)


def fr(v):
    """exact rational value of an input number"""
    if isinstance(v, Dec):
        return v.frac
    if isinstance(v, Sym):
        raise TypeError("symbolic input has no rational value")
    return Fr(v)


def mpv(v):
    if isinstance(v, Sym):
        return v.value
    q = fr(v)
    return mp.mpf(q.numerator) / q.denominator


def deg(x):
    return x * 180 / mp.pi


# ----------------------------------------------------------------------------- calculator text
def calc_num(v):
    """number as the user types it (prefix minus allowed in calls)"""
    if isinstance(v, Sym):
        return v.text
    if isinstance(v, Dec):
        return v.text
    if isinstance(v, Fr):
        if v.denominator == 1:
            return str(v.numerator)
        return f"{v.numerator}/{v.denominator}"
    return str(v)


def calc_arg(v, form="list"):
    if isinstance(v, (list, tuple)):
        inner = [calc_num(z) for z in v]
        if form == "list":
            return "{" + ",".join(inner) + "}"
        if form == "row":
            return "[" + ",".join(inner) + "]"
        if form == "col":
            return "[" + ";".join(inner) + "]"
        raise ValueError(form)
    return calc_num(v)


def calc_str_list(vals):
    """string(list) of exact rationals as string() shows it: {3,-1/2}"""
    out = []
    for q in vals:
        q = Fr(q)
        out.append(str(q.numerator) if q.denominator == 1 else f"{q.numerator}/{q.denominator}")
    return "{" + ",".join(out) + "}"


def paramform(P, g):
    return "X = " + calc_str_list(P) + " + t·" + calc_str_list(g)


def eq_list(vals):
    """Calculator expression whose value is the expected string(list); evaluated by the calculator under
    the same document mode as the function (Approximate mode shows {3.,6.}, negatives use the
    device's minus sign), so the comparison is mode-independent."""
    return "string(" + calc_str_list(vals) + ")"


def eq_paramform(P, g):
    return '"X = "&' + eq_list(P) + '&" + t·"&' + eq_list(g)


# ----------------------------------------------------------------------------- helpers
def _is_vec(v, dims):
    return isinstance(v, (list, tuple)) and len(v) in dims


def _f(x):
    return float(x)


# ----------------------------------------------------------------------------- line forms in R^2
def _line_from_point_dir(P, g):
    """canonical table for the line X = P + t*g in R^2 (P, g exact or decimal inputs)."""
    p1, p2 = fr(P[0]), fr(P[1])
    g1, g2 = fr(g[0]), fr(g[1])
    if g1 == 0 and g2 == 0:
        return ERR
    res = {}
    n = (-g2, g1)                       # normal vector with k = 1
    c = n[0] * p1 + n[1] * p2           # from n*X = n*P
    if g1 == 0:                         # vertical line x = p1
        res[L_K] = ("startswith", "senkrecht")
        res[L_D] = ("startswith", "senkrecht")
        res[L_W] = mp.mpf(90)
        res[L_X0] = p1
    else:
        k = g2 / g1                     # Delta y / Delta x
        d = p2 - k * p1
        res[L_K] = k
        res[L_D] = d
        res[L_W] = deg(mp.atan(mp.mpf(k.numerator) / k.denominator))
        if k != 0:
            res[L_X0] = -d / k
        elif d == 0:
            res[L_X0] = ("startswith", "alle")
        else:
            res[L_X0] = ("startswith", "keine")
    res[L_A] = n[0]
    res[L_B] = n[1]
    res[L_C] = c
    res["_n"] = n
    res["_g"] = (g1, g2)
    res["_P"] = (p1, p2)
    return res


def gerade2p(P, Q):
    if not _is_vec(P, (2, 3)) or not _is_vec(Q, (2, 3)) or len(P) != len(Q):
        return ERR
    g = [fr(q) - fr(p) for p, q in zip(P, Q)]
    if all(z == 0 for z in g):
        return ERR
    if len(P) == 3:
        return {L_RV: ("vec", g), L_PF: ("pf", [fr(p) for p in P], g), "_3d": True}
    res = _line_from_point_dir(P, g)
    res[L_RV] = ("vec", g)
    res[L_NV] = ("vec", res["_n"])
    res[L_PF] = ("pf", res["_P"], g)
    return res


def geradepr(P, g):
    if not _is_vec(P, (2,)) or not _is_vec(g, (2,)):
        return ERR
    res = _line_from_point_dir(P, g)
    if res == ERR:
        return ERR
    gg = [fr(z) for z in g]
    res[L_RV] = ("vec", gg)
    res[L_NV] = ("vec", res["_n"])
    res[L_PF] = ("pf", res["_P"], gg)
    return res


def geradepn(P, n):
    if not _is_vec(P, (2,)) or not _is_vec(n, (2,)):
        return ERR
    p1, p2 = fr(P[0]), fr(P[1])
    n1, n2 = fr(n[0]), fr(n[1])
    if n1 == 0 and n2 == 0:
        return ERR
    c = n1 * p1 + n2 * p2               # n*X = n*P
    g = (-n2, n1)
    res = {L_A: n1, L_B: n2, L_C: c, L_RV: ("vec", g), L_NV: ("vec", (n1, n2)),
           L_PF: ("pf", (p1, p2), g)}
    if n2 == 0:                         # n1*x = c: vertical
        res[L_K] = ("startswith", "senkrecht")
        res[L_D] = ("startswith", "senkrecht")
        res[L_W] = mp.mpf(90)
        res[L_X0] = p1
    else:
        k = -n1 / n2
        d = p2 - k * p1
        res[L_K] = k
        res[L_D] = d
        res[L_W] = deg(mp.atan(mp.mpf(k.numerator) / k.denominator))
        if n1 != 0:
            res[L_X0] = c / n1
        elif c == 0:
            res[L_X0] = ("startswith", "alle")
        else:
            res[L_X0] = ("startswith", "keine")
    return res


def geradekd(k, d):
    res = {}
    if has_sym(k) or has_sym(d):
        km, dm = mpv(k), mpv(d)
        res[L_K] = km
        res[L_D] = dm
        res[L_W] = deg(mp.atan(km))
        res[L_A] = -km
        res[L_B] = 1
        res[L_C] = dm
        if km != 0:
            res[L_X0] = -dm / km
        return res
    kq, dq = fr(k), fr(d)
    res[L_K] = kq
    res[L_D] = dq
    res[L_W] = deg(mp.atan(mpv(k)))
    res[L_A] = -kq
    res[L_B] = 1
    res[L_C] = dq
    if kq != 0:
        res[L_X0] = -dq / kq
    elif dq == 0:
        res[L_X0] = ("startswith", "alle")
    else:
        res[L_X0] = ("startswith", "keine")
    res[L_RV] = ("vec", (1, kq))
    res[L_NV] = ("vec", (-kq, 1))
    res[L_PF] = ("pf", (0, dq), (1, kq))
    return res


def geradeabc(a, b, c):
    aq, bq, cq = fr(a), fr(b), fr(c)
    if aq == 0 and bq == 0:
        return ERR
    res = {L_A: aq, L_B: bq, L_C: cq, L_NV: ("vec", (aq, bq)), L_RV: ("vec", (-bq, aq))}
    if bq == 0:
        x0 = cq / aq
        res[L_K] = ("startswith", "senkrecht")
        res[L_D] = ("startswith", "senkrecht")
        res[L_W] = mp.mpf(90)
        res[L_X0] = x0
        res[L_PF] = ("pf", (x0, 0), (-bq, aq))
    else:
        k = -aq / bq
        d = cq / bq
        res[L_K] = k
        res[L_D] = d
        res[L_W] = deg(mp.atan(mp.mpf(k.numerator) / k.denominator))
        if aq != 0:
            res[L_X0] = cq / aq
        elif cq == 0:
            res[L_X0] = ("startswith", "alle")
        else:
            res[L_X0] = ("startswith", "keine")
        res[L_PF] = ("pf", (0, d), (-bq, aq))
    return res


# ----------------------------------------------------------------------------- intersections
def schnittpunkt(k1, d1, k2, d2):
    if any(has_sym(z) for z in (k1, d1, k2, d2)):
        K1, D1, K2, D2 = (mpv(z) for z in (k1, d1, k2, d2))
        x = (D2 - D1) / (K1 - K2)
        y = K2 * x + D2
        cosphi = abs(1 + K1 * K2) / mp.sqrt((1 + K1 ** 2) * (1 + K2 ** 2))
        return {L_SX: x, L_SY: y, L_SW: deg(mp.acos(min(cosphi, mp.mpf(1))))}
    K1, D1, K2, D2 = (fr(z) for z in (k1, d1, k2, d2))
    if K1 == K2:
        return ("startswith", "identisch") if D1 == D2 else ("startswith", "parallel")
    x = (D2 - D1) / (K1 - K2)
    y = K2 * x + D2
    num = abs(1 + K1 * K2)
    den2 = (1 + K1 ** 2) * (1 + K2 ** 2)
    if num == 0:
        ang = mp.mpf(90)
    else:
        ang = deg(mp.acos(mp.mpf(num.numerator) / num.denominator
                          / mp.sqrt(mp.mpf(den2.numerator) / den2.denominator)))
    return {L_SX: x, L_SY: y, L_SW: ang}


def _dot(u, v):
    return sum(a * b for a, b in zip(u, v))


def _mpq(q):
    return mp.mpf(q.numerator) / q.denominator


def schnittpar(P1, g1, P2, g2):
    vs = (P1, g1, P2, g2)
    if not all(_is_vec(v, (2, 3)) for v in vs) or len({len(v) for v in vs}) != 1:
        return ERR
    P1, g1, P2, g2 = ([fr(z) for z in v] for v in vs)
    if all(z == 0 for z in g1) or all(z == 0 for z in g2):
        return ERR
    dim = len(P1)
    r = [b - a for a, b in zip(P1, P2)]           # t*g1 - s*g2 = r
    # parallel <=> every 2x2 minor of (g1, g2) vanishes
    pairs = [(i, j) for i in range(dim) for j in range(i + 1, dim)]
    minors = [(i, j, g1[i] * g2[j] - g1[j] * g2[i]) for i, j in pairs]
    if all(m == 0 for _, _, m in minors):
        on = all(r[i] * g1[j] - r[j] * g1[i] == 0 for i, j in pairs)
        return ("startswith", "identisch") if on else ("startswith", "parallel")
    i, j, det = next(m for m in minors if m[2] != 0)
    # [g1_i  -g2_i] [t]   [r_i]
    # [g1_j  -g2_j] [s] = [r_j]
    D = g1[i] * (-g2[j]) - (-g2[i]) * g1[j]
    t = (r[i] * (-g2[j]) - (-g2[i]) * r[j]) / D
    s = (g1[i] * r[j] - r[i] * g1[j]) / D
    for m in range(dim):
        if t * g1[m] - s * g2[m] != r[m]:
            return ("startswith", "windschief")
    S = [p + t * q for p, q in zip(P1, g1)]
    S2 = [p + s * q for p, q in zip(P2, g2)]
    assert S == S2
    sk = abs(_dot(g1, g2))
    if sk == 0:
        ang = mp.mpf(90)
    else:
        cosphi = _mpq(sk) / mp.sqrt(_mpq(_dot(g1, g1)) * _mpq(_dot(g2, g2)))
        ang = deg(mp.acos(min(cosphi, mp.mpf(1))))
    return {L_SP: ("vec", S), L_T: t, L_S: s, L_SW: ang}


def punktaufgerade(X, P, g):
    vs = (X, P, g)
    if not all(_is_vec(v, (2, 3)) for v in vs) or len({len(v) for v in vs}) != 1:
        return ERR
    X, P, g = ([fr(z) for z in v] for v in vs)
    if all(z == 0 for z in g):
        return ERR
    i = next(m for m in range(len(g)) if g[m] != 0)
    t = (X[i] - P[i]) / g[i]
    return all(X[m] == P[m] + t * g[m] for m in range(len(g)))


def abstandpunktg(Q, P, g):
    vs = (Q, P, g)
    if not all(_is_vec(v, (2, 3)) for v in vs) or len({len(v) for v in vs}) != 1:
        return ERR
    Q, P, g = ([fr(z) for z in v] for v in vs)
    gg = _dot(g, g)
    if gg == 0:
        return ERR
    w = [q - p for q, p in zip(Q, P)]
    t0 = _dot(w, g) / gg
    F = [p + t0 * z for p, z in zip(P, g)]
    dist2 = sum((q - f) ** 2 for q, f in zip(Q, F))
    return mp.sqrt(_mpq(dist2))


def steigungswinkel(k):
    return deg(mp.atan(mpv(k)))


def steigung(al):
    if not has_sym(al):
        q = fr(al)
        if (q - 90) % 180 == 0:
            return ERR
    return mp.tan(mpv(al) * mp.pi / 180)


# ----------------------------------------------------------------------------- vectors
TOL = "rel 1e-9"
ATOL = "abs 1e-9"


def _num_check(label, val):
    v = _f(val)
    chk = {"value": v, "tol": ATOL if abs(v) < 1e-6 else TOL}
    if label is not None:
        chk = {"label": label, **chk}
    return chk


def table_checks(res, exact_strings):
    """checks for a result dict; vector/string rows only when the input was exact."""
    checks = []
    for lab, val in res.items():
        if lab.startswith("_"):
            continue
        if isinstance(val, tuple) and val and val[0] == "startswith":
            checks.append({"label": lab, "startswith": val[1]})
        elif isinstance(val, tuple) and val and val[0] == "vec":
            if exact_strings:
                checks.append({"label": lab, "equals": eq_list(val[1])})
        elif isinstance(val, tuple) and val and val[0] == "pf":
            if exact_strings:
                checks.append({"label": lab, "equals": eq_paramform(val[1], val[2])})
        else:
            checks.append(_num_check(lab, val if not isinstance(val, Fr) else _mpq(val)))
    return checks


def result_checks(res, exact_strings=True):
    if res == ERR:
        return [{"startswith": "Fehler"}]
    if isinstance(res, bool):
        return [{"bool": res}]
    if isinstance(res, tuple) and res[0] == "startswith":
        return [{"startswith": res[1]}]
    if isinstance(res, dict):
        return table_checks(res, exact_strings)
    return [_num_check(None, res)]


def vec(fn, args, source, forms=None, exact_strings=None, tol=None):
    forms = forms or ["list"] * len(args)
    call = f"{fn.__name__}(" + ",".join(calc_arg(a, f) for a, f in zip(args, forms)) + ")"
    res = fn(*args)
    if exact_strings is None:
        exact_strings = is_exact(list(args))   # string rows are compared only for exact input
    checks = result_checks(res, exact_strings)
    if tol is not None:                        # e.g. Approximate mode with large coordinates
        for c in checks:
            if "value" in c and c["value"] != 0:
                c["tol"] = tol
    return {"fn": fn.__name__, "call": call, "source": "verify: " + source, "checks": checks}


def _rand_pt(rng, dim, lo=-9, hi=9):
    return [rng.randint(lo, hi) for _ in range(dim)]


def _rand_nonzero_vec(rng, dim, lo=-6, hi=6):
    while True:
        v = _rand_pt(rng, dim, lo, hi)
        if any(v):
            return v


def build_vectors():
    rng = random.Random(20261202)
    V = []
    F = Fr

    # ------------------------------------------------------------------ gerade2p
    V.append(vec(gerade2p, ([1, 2], [4, 8]), "k=2, d=0, PQ=(3,6), n=(-6,3), c=0"))
    V.append(vec(gerade2p, ([-2, 5], [4, 2]), "k=-0.5, d=4, n=(3,6), c=24"))
    V.append(vec(gerade2p, ([1, 1, 0], [3, -1, 4]), "R^3: nur Richtungsvektor + Parameterform"))
    V.append(vec(gerade2p, ([2, 1], [2, 5]), "senkrechte Gerade x = 2 (k nicht definiert, alpha = 90)"))
    V.append(vec(gerade2p, ([-3, -1], [-3, 7]), "senkrechte Gerade x = -3"))
    V.append(vec(gerade2p, ([1, 3], [4, 3]), "waagrechte Gerade y = 3: keine Nullstelle"))
    V.append(vec(gerade2p, ([-5, 0], [7, 0]), "x-Achse y = 0: alle x sind Nullstellen"))
    V.append(vec(gerade2p, ([0, 0], [1, 1]), "Winkelhalbierende y = x: alpha = 45"))
    V.append(vec(gerade2p, ([F(1, 2), F(1, 3)], [F(5, 2), F(-2, 3)]), "Brueche (exakt): k = -1/2"))
    V.append(vec(gerade2p, ([Dec("1.5"), -2], [Dec("-0.5"), Dec("3.25")]), "Dezimalzahlen"))
    V.append(vec(gerade2p, ([Dec("0.1"), Dec("0.2")], [Dec("0.3"), Dec("0.7")]), "Dezimalzahlen: k = 2.5"))
    V.append(vec(gerade2p, ([1000000, -2000000], [3000000, 4000000]), "grosse Werte: k = 3"))
    V.append(vec(gerade2p, ([1, 2], [4, 8]), "Punkt P als Spaltenmatrix, Q als Zeilenmatrix", forms=["col", "row"]))
    V.append(vec(gerade2p, ([1, 2], [1, 2]), "Fehlerfall P = Q (R^2)"))
    V.append(vec(gerade2p, ([1, 2, 3], [1, 2, 3]), "Fehlerfall P = Q (R^3)"))
    V.append(vec(gerade2p, ([1, 2], [1, 2, 3]), "Fehlerfall verschiedene Dimensionen"))
    V.append(vec(gerade2p, ([1, 2, 3, 4], [0, 0, 0, 0]), "Fehlerfall R^4"))
    for _ in range(4):
        P = _rand_pt(rng, 2)
        Q = _rand_pt(rng, 2)
        while Q == P:
            Q = _rand_pt(rng, 2)
        V.append(vec(gerade2p, (P, Q), "Zufallswerte (seed 20261202)"))
    P3 = _rand_pt(rng, 3)
    Q3 = [p + z for p, z in zip(P3, _rand_nonzero_vec(rng, 3))]
    V.append(vec(gerade2p, (P3, Q3), "Zufallswerte R^3 (seed 20261202)"))

    # ------------------------------------------------------------------ geradekd
    V.append(vec(geradekd, (2, -3), "Nullstelle 1.5, alpha 63.43"))
    V.append(vec(geradekd, (Dec("-0.5"), 4), "a=0.5, b=1, c=4; g=(1,-0.5)"))
    V.append(vec(geradekd, (F(-1, 2), 4), "exakt"))
    V.append(vec(geradekd, (Dec("0.75"), 0), "k = 0.75: alpha = 36.87"))
    V.append(vec(geradekd, (0, 5), "waagrecht y = 5: keine Nullstelle"))
    V.append(vec(geradekd, (0, 0), "x-Achse: alle x"))
    V.append(vec(geradekd, (Sym("sqrt(3)", mp.sqrt(3)), 1), "k = sqrt(3): alpha = 60"))
    V.append(vec(geradekd, (-3, -6), "fallend: Nullstelle -2, alpha negativ"))
    V.append(vec(geradekd, (1000, 2500), "grosse Steigung"))
    V.append(vec(geradekd, (F(2, 3), F(-1, 4)), "Brueche"))
    for _ in range(3):
        k = rng.randint(-9, 9)
        d = rng.randint(-9, 9)
        V.append(vec(geradekd, (k, d), "Zufallswerte (seed 20261202)"))

    # ------------------------------------------------------------------ geradeabc
    V.append(vec(geradeabc, (2, 3, 12), "k=-2/3, d=4, Nullstelle 6"))
    V.append(vec(geradeabc, (2, 0, 8), "b = 0: senkrecht x = 4"))
    V.append(vec(geradeabc, (2, -1, 5), "k = 2, d = -5"))
    V.append(vec(geradeabc, (1, -1, 1), "Gerade g2"))
    V.append(vec(geradeabc, (Dec("0.5"), 1, 4), "allgemeine Form (Dezimal)"))
    V.append(vec(geradeabc, (0, 2, 6), "waagrecht y = 3"))
    V.append(vec(geradeabc, (0, -4, 0), "x-Achse: alle x"))
    V.append(vec(geradeabc, (-3, 0, 0), "y-Achse x = 0 (senkrecht)"))
    V.append(vec(geradeabc, (-4, 6, -9), "negative Werte"))
    V.append(vec(geradeabc, (0, 0, 5), "Fehlerfall a = b = 0"))
    V.append(vec(geradeabc, (0, 0, 0), "Fehlerfall a = b = c = 0"))
    for _ in range(3):
        a = rng.randint(-9, 9)
        b = rng.randint(-9, 9)
        c = rng.randint(-20, 20)
        if a == 0 and b == 0:
            a = 1
        V.append(vec(geradeabc, (a, b, c), "Zufallswerte (seed 20261202)"))

    # ------------------------------------------------------------------ geradepr
    V.append(vec(geradepr, ([1, 2], [3, 4]), "n=(-4,3), c=2, k=4/3, d=2/3"))
    V.append(vec(geradepr, ([1, 2], [3, 4]), "mit Matrix-Eingabe", forms=["row", "col"]))
    V.append(vec(geradepr, ([0, 4], [1, Dec("-0.5")]), "Parameterform (Dezimal)"))
    V.append(vec(geradepr, ([2, 1], [0, 3]), "senkrecht x = 2"))
    V.append(vec(geradepr, ([2, -1], [5, 0]), "waagrecht y = -1: keine Nullstelle"))
    V.append(vec(geradepr, ([Dec("0.5"), -1], [4, 2]), "Dezimalpunkt"))
    V.append(vec(geradepr, ([-7, 3], [-2, -6]), "negative Werte"))
    V.append(vec(geradepr, ([1, 2], [0, 0]), "Fehlerfall Nullvektor"))
    V.append(vec(geradepr, ([1, 0, -2], [2, -1, 3]), "Fehlerfall R^3 (nur Ebene)"))
    for _ in range(3):
        V.append(vec(geradepr, (_rand_pt(rng, 2), _rand_nonzero_vec(rng, 2)), "Zufallswerte (seed 20261202)"))

    # ------------------------------------------------------------------ geradepn
    V.append(vec(geradepn, ([3, 1], [2, -1]), "2x - y = 5, k = 2, d = -5"))
    V.append(vec(geradepn, ([1, 2], [-4, 3]), "Normalvektorform"))
    V.append(vec(geradepn, ([4, 0], [1, 0]), "senkrecht x = 4"))
    V.append(vec(geradepn, ([5, -2], [0, 3]), "waagrecht y = -2"))
    V.append(vec(geradepn, ([7, 0], [0, 1]), "x-Achse: alle x"))
    V.append(vec(geradepn, ([Dec("1.5"), Dec("2.5")], [Dec("0.5"), 1]), "Dezimalzahlen"))
    V.append(vec(geradepn, ([3, 1], [2, -1]), "Matrix-Eingabe", forms=["col", "row"]))
    V.append(vec(geradepn, ([3, 1], [0, 0]), "Fehlerfall Nullvektor"))
    V.append(vec(geradepn, ([3, 1, 0], [2, -1, 0]), "Fehlerfall R^3"))
    for _ in range(3):
        V.append(vec(geradepn, (_rand_pt(rng, 2), _rand_nonzero_vec(rng, 2)), "Zufallswerte (seed 20261202)"))

    # ------------------------------------------------------------------ schnittpunkt
    V.append(vec(schnittpunkt, (F(-2, 3), 4, 1, -1), "S(3|2), Winkel 78.69"))
    V.append(vec(schnittpunkt, (2, 1, F(-1, 2), 3), "normal: 1 + k1*k2 = 0 -> 90 Grad"))
    V.append(vec(schnittpunkt, (Dec("2"), 1, Dec("-0.5"), 3), "normal mit Dezimalzahlen"))
    V.append(vec(schnittpunkt, (3, 0, -1, 4), "1 + k1*k2 < 0: spitzer Winkel 63.43"))
    V.append(vec(schnittpunkt, (0, 2, 1, 0), "waagrecht und 45-Grad-Gerade"))
    V.append(vec(schnittpunkt, (2, 1, 2, 3), "parallel"))
    V.append(vec(schnittpunkt, (2, 1, 2, 1), "identisch"))
    V.append(vec(schnittpunkt, (Dec("0.5"), 1, F(1, 2), 1), "identisch (0.5 = 1/2)"))
    V.append(vec(schnittpunkt, (Dec("1.2"), Dec("-0.4"), Dec("-0.8"), Dec("2.6")), "Dezimalzahlen"))
    V.append(vec(schnittpunkt, (Sym("sqrt(3)", mp.sqrt(3)), 0, 0, 3), "k1 = sqrt(3): Winkel 60"))
    V.append(vec(schnittpunkt, (-1000, 5, 1000, -5), "grosse Steigungen"))
    for _ in range(3):
        k1, k2 = rng.randint(-6, 6), rng.randint(-6, 6)
        while k2 == k1:
            k2 = rng.randint(-6, 6)
        V.append(vec(schnittpunkt, (k1, rng.randint(-9, 9), k2, rng.randint(-9, 9)), "Zufallswerte (seed 20261202)"))

    # ------------------------------------------------------------------ schnittpar
    V.append(vec(schnittpar, ([1, 0, -2], [2, -1, 3], [4, -7, -3], [1, 5, 7]),
                 "S(5|-2|4), t = 2 auf g1, s = 1 auf g2"))
    V.append(vec(schnittpar, ([1, 0, -2], [2, -1, 3], [4, -7, -2], [1, 5, 7]), "windschief"))
    V.append(vec(schnittpar, ([0, 0], [1, 1], [2, 0], [-1, 1]), "R^2: S(1|1), normal"))
    V.append(vec(schnittpar, ([1, 2], [3, 4], [0, 0], [1, 0]), "R^2: Schnitt mit der x-Achse"))
    V.append(vec(schnittpar, ([1, 2], [3, 4], [4, 6], [-6, -8]), "R^2 identisch (Vielfaches, anderer Punkt)"))
    V.append(vec(schnittpar, ([1, 2], [3, 4], [0, 0], [6, 8]), "R^2 parallel"))
    V.append(vec(schnittpar, ([1, 0, 0], [1, 2, 3], [3, 4, 6], [2, 4, 6]), "R^3 identisch"))
    V.append(vec(schnittpar, ([1, 0, 0], [1, 2, 3], [0, 0, 0], [-2, -4, -6]), "R^3 parallel"))
    V.append(vec(schnittpar, ([0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]), "R^3 windschief (Koordinatenachsen verschoben)"))
    V.append(vec(schnittpar, ([2, 3, 4], [1, 1, 0], [2, 3, 4], [0, 1, 1]), "gleicher Aufpunkt: t = s = 0, Winkel 60"))
    V.append(vec(schnittpar, ([Dec("0.5"), -1, 2], [4, 2, -6], [Dec("1.5"), Dec("-0.5"), Dec("0.5")], [1, 1, 1]),
                 "Dezimalzahlen R^3"))
    V.append(vec(schnittpar, ([1, 2], [3, 4], [0, 0], [0, 0]), "Fehlerfall Nullvektor g2"))
    V.append(vec(schnittpar, ([1, 2], [0, 0], [0, 0], [1, 1]), "Fehlerfall Nullvektor g1"))
    V.append(vec(schnittpar, ([1, 2], [3, 4], [0, 0, 0], [1, 1, 1]), "Fehlerfall verschiedene Dimensionen"))
    V.append(vec(schnittpar, ([0, 0], [1, 1], [2, 0], [-1, 1]), "R^2 mit Matrix-Eingabe", forms=["row", "col", "col", "row"]))
    # tolerance of the decisions: must be scaled with the size of the coordinates, not with |P2-P1|
    V.append(vec(schnittpar, ([20000, 50000, 10000], [1, 3, 2], [F(60001, 3), 49996, F(30002, 3)], [0, 1, 0]),
                 "grosse Koordinaten, Schnitt bei t = 1/3 (im Approximate-Modus nicht windschief!)", tol="rel 1e-6"))
    V.append(vec(schnittpar, ([20000, 50000], [1, 3], [F(60001, 3), 50001], [2, 6]),
                 "grosse Koordinaten, identisch (im Approximate-Modus nicht parallel!)"))
    V.append(vec(schnittpar, ([0, 0], [1, 0], [100000000000, 1], [2, 0]),
                 "parallel im Abstand 1, Aufpunkt weit draussen (nicht identisch)"))
    V.append(vec(schnittpar, ([0, 0, 0], [1, 0, 0], [100000000000, 0, 1], [0, 1, 0]),
                 "windschief im Abstand 1, Aufpunkt weit draussen (kein Schnittpunkt)"))
    for _ in range(3):
        # construct an intersecting pair in R^3
        S = _rand_pt(rng, 3)
        g1 = _rand_nonzero_vec(rng, 3)
        g2 = _rand_nonzero_vec(rng, 3)
        while all(g1[i] * g2[j] - g1[j] * g2[i] == 0 for i in range(3) for j in range(i + 1, 3)):
            g2 = _rand_nonzero_vec(rng, 3)
        t, s = rng.randint(-3, 3), rng.randint(-3, 3)
        P1 = [a - t * b for a, b in zip(S, g1)]
        P2 = [a - s * b for a, b in zip(S, g2)]
        V.append(vec(schnittpar, (P1, g1, P2, g2), "Zufallswerte R^3 mit Schnittpunkt (seed 20261202)"))

    # ------------------------------------------------------------------ punktaufgerade
    V.append(vec(punktaufgerade, ([7, 10], [1, 2], [3, 4]), "t = 2"))
    V.append(vec(punktaufgerade, ([4, 7], [1, 2], [3, 4]), "nicht auf g"))
    V.append(vec(punktaufgerade, ([-3, 2, -8], [1, 0, -2], [2, -1, 3]), "t = -2"))
    V.append(vec(punktaufgerade, ([5, -2, 5], [1, 0, -2], [2, -1, 3]), "nicht auf g"))
    V.append(vec(punktaufgerade, ([-2, -2], [1, 2], [3, 4]), "t = -1"))
    V.append(vec(punktaufgerade, ([7, -3, 7], [1, 0, -2], [2, -1, 3]), "t = 3"))
    V.append(vec(punktaufgerade, ([Dec("1.5"), Dec("-0.5"), Dec("0.5")], [Dec("0.5"), -1, 2], [4, 2, -6]),
                 "t = 0.25, Dezimal"))
    V.append(vec(punktaufgerade, ([Dec("1.5"), Dec("-0.5"), Dec("0.6")], [Dec("0.5"), -1, 2], [4, 2, -6]),
                 "knapp daneben (Dezimal)"))
    V.append(vec(punktaufgerade, ([1, 2], [1, 2], [3, 4]), "X = P (t = 0)"))
    V.append(vec(punktaufgerade, ([3, 5], [3, 1], [0, 2]), "senkrechte Gerade, Punkt darauf"))
    V.append(vec(punktaufgerade, ([4, 5], [3, 1], [0, 2]), "senkrechte Gerade, Punkt daneben"))
    V.append(vec(punktaufgerade, ([7, 10], [1, 2], [3, 4]), "Matrix-Eingabe", forms=["col", "row", "col"]))
    V.append(vec(punktaufgerade, ([7, 10], [1, 2], [0, 0]), "Fehlerfall Nullvektor"))
    V.append(vec(punktaufgerade, ([7, 10, 0], [1, 2], [3, 4]), "Fehlerfall verschiedene Dimensionen"))
    V.append(vec(punktaufgerade, ([100000000000, 1], [0, 0], [1, 0]),
                 "exakte Eingabe, Abstand 1 von der x-Achse weit draussen (darf nicht true sein)"))
    V.append(vec(punktaufgerade, ([F(60001, 3), 50001], [20000, 50000], [1, 3]),
                 "grosse Koordinaten, t = 1/3: liegt auf g (auch im Approximate-Modus)"))
    for _ in range(3):
        P = _rand_pt(rng, 3)
        g = _rand_nonzero_vec(rng, 3)
        t = rng.randint(-4, 4)
        X = [p + t * z for p, z in zip(P, g)]
        if rng.random() < 0.5:
            X[rng.randrange(3)] += rng.choice([-1, 1])
        V.append(vec(punktaufgerade, (X, P, g), "Zufallswerte R^3 (seed 20261202)"))

    # ------------------------------------------------------------------ steigungswinkel
    V.append(vec(steigungswinkel, (2,), "k = 2"))
    V.append(vec(steigungswinkel, (1,), "k = 1: 45"))
    V.append(vec(steigungswinkel, (Dec("-0.5"),), "k = -0.5: negativ"))
    V.append(vec(steigungswinkel, (0,), "k = 0"))
    V.append(vec(steigungswinkel, (Sym("sqrt(3)", mp.sqrt(3)),), "k = sqrt(3): 60"))
    V.append(vec(steigungswinkel, (Dec("0.75"),), "75 % Steigung"))
    V.append(vec(steigungswinkel, (F(-1, 3),), "Bruch"))
    V.append(vec(steigungswinkel, (1000000,), "grosse Steigung (fast 90)"))
    V.append(vec(steigungswinkel, (-1000000,), "grosse negative Steigung (fast -90)"))
    V.append(vec(steigungswinkel, (Dec("0.17"),), "17 % Steigung"))

    # ------------------------------------------------------------------ steigung
    for a in (45, 30, 60, Dec("63.5"), -20, 135):
        V.append(vec(steigung, (a,), f"alpha = {calc_num(a)}"))
    V.append(vec(steigung, (0,), "alpha = 0: k = 0"))
    V.append(vec(steigung, (180,), "alpha = 180: k = 0"))
    V.append(vec(steigung, (Dec("89.9"),), "fast senkrecht"))
    V.append(vec(steigung, (90,), "Fehlerfall senkrecht (90)"))
    V.append(vec(steigung, (Dec("90."),), "Fehlerfall senkrecht (90. dezimal)"))
    V.append(vec(steigung, (-90,), "Fehlerfall senkrecht (-90)"))
    V.append(vec(steigung, (270,), "Fehlerfall senkrecht (270)"))
    V.append(vec(steigung, (F(45, 2),), "Bruch 45/2 = 22.5 Grad"))

    # ------------------------------------------------------------------ abstandpunktg
    V.append(vec(abstandpunktg, ([5, 0], [1, 2], [3, 4]), "Beispiel: Abstand 22/5"))
    V.append(vec(abstandpunktg, ([7, 10], [1, 2], [3, 4]), "Punkt auf der Geraden: 0"))
    V.append(vec(abstandpunktg, ([5, -2, 5], [1, 0, -2], [2, -1, 3]), "R^3, Punkt"))
    V.append(vec(abstandpunktg, ([1, 2, 3], [0, 0, 0], [1, 1, 1]), "R^3: Abstand sqrt(2)"))
    V.append(vec(abstandpunktg, ([0, 5], [3, 0], [0, 1]), "senkrechte Gerade x = 3: Abstand 3"))
    V.append(vec(abstandpunktg, ([Dec("1.5"), Dec("2.5")], [0, 0], [1, 0]), "Dezimalzahlen, x-Achse: 2.5"))
    V.append(vec(abstandpunktg, ([5, 0], [1, 2], [3, 4]), "Matrix-Eingabe", forms=["row", "col", "row"]))
    V.append(vec(abstandpunktg, ([5, 0], [1, 2], [0, 0]), "Fehlerfall Nullvektor"))
    V.append(vec(abstandpunktg, ([5, 0, 1], [1, 2], [3, 4]), "Fehlerfall verschiedene Dimensionen"))
    for _ in range(3):
        V.append(vec(abstandpunktg, (_rand_pt(rng, 3), _rand_pt(rng, 3), _rand_nonzero_vec(rng, 3)),
                     "Zufallswerte R^3 (seed 20261202)"))
    return V


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "..", "vectors", "p06a_geraden.verify.json")
    vecs = build_vectors()
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in vecs))
        fh.write("\n]\n")
    print(f"wrote {len(vecs)} vectors to {os.path.normpath(out)}")


if __name__ == "__main__":
    main()
