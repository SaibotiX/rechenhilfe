"""Independent reference implementation for package p07a (folgen-aenderung).

Written from the textbook formulas for sequences, series and rates of change listed below
(with the usual worked examples: r_n = 800 n, discrete growth y_n = a q^n, the geometric sum,
the wheat grains on the chessboard, compound interest, mean rates of change), independently
of tests/vectors/p07a_folgen_expected.py.

Method: wherever possible the reference does NOT use the closed formulas that the Basic code uses,
but an independent route:
  * sums are computed by direct summation of the terms with exact fractions (Fraction),
  * unknown indices n are found by brute-force search over n = 1, 2, 3, ... (exact),
  * unknown q of a finite geometric series by numpy/mpmath polynomial roots of
    b1*(1+q+...+q^(n-1)) - sn  (all real roots, q = 0 excluded),
  * f(a), f(b) by sympy substitution (radian mode for trig),
  * expected values are converted to float at the very end.

Formulas:
  arithmetische Folge   a_n = a_1 + (n-1)*d,   d = a_(n+1) - a_n
  arithm. Reihe         s_n = sum_{i=1..n} a_i = n/2*(a_1 + a_n) = n/2*[2*a_1 + (n-1)*d]
  geometrische Folge    b_n = b_1*q^(n-1),     q = b_(n+1)/b_n
  geom. Reihe           s_n = sum_{i=1..n} b_i = b_1*(q^n - 1)/(q - 1)   fuer q != 1
  unendl. geom. Reihe   konvergent genau dann, wenn |q| < 1;  s = b_1/(1-q)
  rates of change       absolute Aenderung f(b)-f(a); relative Aenderung (f(b)-f(a))/f(a), f(a) != 0;
                        Differenzenquotient (f(b)-f(a))/(b-a), b != a
  geometric sum         S_n = sum_{k=0..n} q^k = (q^(n+1)-1)/(q-1)  (n+1 Summanden!), q != 1
  mean rate of change   mittlere Aenderung (y1-y0)/(x1-x0)

Running this file writes tests/vectors/p07a_folgen.verify.json (fixed random seed) and runs
self-checks (forward/backward round trips).
"""
import json
import os
import random
from fractions import Fraction as F

import mpmath as mp
import numpy as np
import sympy as sp

mp.mp.dps = 40
ERR = "ERR"            # the function must answer with a "Fehler: ..." string
DIV = "DIVERGENT"      # the function must answer with a string starting "divergent"
UNDEF = "UNDEF"        # a table cell must be a string starting "nicht definiert"
NMAX = 200000          # brute-force search bound for an unknown index n


def Q(s):
    """Exact value of a typed number: '7.5' -> 15/2, '1/3' -> 1/3, '-2' -> -2."""
    if isinstance(s, F):
        return s
    if isinstance(s, int):
        return F(s)
    return F(str(s))


def is_nat(v, lo=1):
    return v.denominator == 1 and v >= lo


def fl(v):
    if isinstance(v, F):
        return float(mp.mpf(v.numerator) / v.denominator)
    return float(v)


def real_root(r, k):
    """Real k-th root of the Fraction r (r<0 only for odd k), as mpf."""
    r = mp.mpf(r.numerator) / r.denominator
    if r < 0:
        return -((-r) ** (mp.mpf(1) / k))
    return r ** (mp.mpf(1) / k)


# ============================================================================ arithmetic sequences

def ari_terms(a1, d, n):
    return [a1 + i * d for i in range(n)]


def arifolge(a1, d, n, an):
    """a_n = a_1 + (n-1)*d; None = x.  Returns dict label -> exact Fraction (or mpf)."""
    args = [a1, d, n, an]
    if args.count(None) != 1:
        return ERR
    if n is not None and not is_nat(n):
        return ERR
    if an is None:
        an = ari_terms(a1, d, int(n))[-1]
    elif a1 is None:
        a1 = an - (n - 1) * d        # forward check below
    elif d is None:
        if n == 1:
            return ERR
        d = (an - a1) / (n - 1)
    else:
        if d == 0:
            return ERR
        found = None
        # brute force: step through the sequence
        k = 1
        t = a1
        while k <= NMAX:
            if t == an:
                found = k
                break
            if (d > 0 and t > an) or (d < 0 and t < an):
                break
            k += 1
            t += d
        if found is None:
            return ERR
        n = F(found)
    terms = ari_terms(a1, d, int(n))
    assert terms[-1] == an
    return {"a1": a1, "d": d, "n": n, "an": an, "sn": sum(terms)}


def arireihe(a1, d, n, sn):
    """s_n = sum of the first n terms; None = x.  Two natural n -> list of two dicts (smaller n first)."""
    args = [a1, d, n, sn]
    if args.count(None) != 1:
        return ERR
    if n is not None and not is_nat(n):
        return ERR
    if sn is None:
        sn = sum(ari_terms(a1, d, int(n)))
    elif a1 is None:
        # s_n is linear in a1: s(a1) = n*a1 + d*n(n-1)/2  -> evaluate at a1=0 and a1=1
        s0 = sum(ari_terms(F(0), d, int(n)))
        s1 = sum(ari_terms(F(1), d, int(n)))
        a1 = (sn - s0) / (s1 - s0)
    elif d is None:
        if n == 1:
            return ERR
        s0 = sum(ari_terms(a1, F(0), int(n)))
        s1 = sum(ari_terms(a1, F(1), int(n)))
        d = (sn - s0) / (s1 - s0)
    else:
        if a1 == 0 and d == 0:
            return ERR
        sols = []
        s = F(0)
        t = a1
        for k in range(1, NMAX + 1):
            s += t
            if s == sn:
                sols.append(F(k))
            t += d
            if len(sols) == 2:
                break
        if not sols:
            return ERR
        if len(sols) == 2:
            return [{"a1": a1, "d": d, "n": m, "sn": sn, "an": ari_terms(a1, d, int(m))[-1]} for m in sols]
        n = sols[0]
    terms = ari_terms(a1, d, int(n))
    assert sum(terms) == sn
    return {"a1": a1, "d": d, "n": n, "sn": sn, "an": terms[-1]}


def arifolge2(n1, v1, n2, v2):
    if not (is_nat(n1) and is_nat(n2)) or n1 == n2:
        return ERR
    d = (v2 - v1) / (n2 - n1)
    a1 = v1 - (n1 - 1) * d
    # verify with the explicit law
    assert a1 + (n2 - 1) * d == v2
    return {"a1": a1, "d": d}


# ============================================================================ geometric sequences

def geo_sum_exact(b1, q, n):
    s = F(0)
    t = b1
    for _ in range(int(n)):
        s += t
        t *= q
    return s


def geo_sum_mp(b1, q, n):
    b1 = mp.mpf(fl(b1)) if isinstance(b1, F) else mp.mpf(b1)
    q = mp.mpf(q) if not isinstance(q, F) else mp.mpf(q.numerator) / q.denominator
    s = mp.mpf(0)
    t = b1
    for _ in range(int(n)):
        s += t
        t *= q
    return s


def geofolge(b1, q, n, bn):
    args = [b1, q, n, bn]
    if args.count(None) != 1:
        return ERR
    if n is not None and not is_nat(n):
        return ERR
    for v in (b1, q, bn):
        if v is not None and v == 0:
            return ERR
    if bn is None:
        bn = b1 * q ** (int(n) - 1)
    elif b1 is None:
        b1 = bn / q ** (int(n) - 1)
    elif q is None:
        if n == 1:
            return ERR
        k = int(n) - 1
        r = bn / b1
        if k % 2 == 0:
            if r < 0:
                return ERR
            qp = real_root(r, k)
            out = []
            for qq in (qp, -qp):
                out.append({"b1": b1, "q": qq, "n": n, "bn": bn, "sn": geo_sum_mp(b1, qq, n)})
            return out
        qq = real_root(r, k)
        return {"b1": b1, "q": qq, "n": n, "bn": bn, "sn": geo_sum_mp(b1, qq, n)}
    else:
        if abs(q) == 1:
            return ERR
        found = None
        t = b1
        for k in range(1, 5000):
            if t == bn:
                found = k
                break
            if abs(t) > abs(bn) * 10 ** 6 and abs(q) > 1:
                break
            if abs(q) < 1 and abs(t) < abs(bn) * F(1, 10 ** 6):
                break
            t *= q
        if found is None:
            return ERR
        n = F(found)
    return {"b1": b1, "q": q, "n": n, "bn": bn, "sn": geo_sum_exact(b1, q, n)}


def geofolge2(n1, v1, n2, v2):
    if not (is_nat(n1) and is_nat(n2)) or n1 == n2 or v1 == 0 or v2 == 0:
        return ERR
    if n1 > n2:
        n1, v1, n2, v2 = n2, v2, n1, v1
    k = int(n2 - n1)
    r = v2 / v1
    if k % 2 == 0 and r < 0:
        return ERR
    qp = real_root(r, k)
    v1m = mp.mpf(v1.numerator) / v1.denominator
    if k % 2 == 0:
        return [{"b1": v1m / qq ** (int(n1) - 1), "q": qq} for qq in (qp, -qp)]
    return {"b1": v1m / qp ** (int(n1) - 1), "q": qp}


def georeihe(b1, q, n, sn):
    args = [b1, q, n, sn]
    if args.count(None) != 1:
        return ERR
    if n is not None and not is_nat(n):
        return ERR
    for v in (b1, q):
        if v is not None and v == 0:
            return ERR
    if sn is None:
        sn = geo_sum_exact(b1, q, n)
    elif b1 is None:
        g = geo_sum_exact(F(1), q, n)
        if g == 0 or sn == 0:
            return ERR
        b1 = sn / g
    elif n is None:
        if q == -1:
            return ERR
        found = None
        s = F(0)
        t = b1
        for k in range(1, 5000):
            s += t
            if s == sn:
                found = k
                break
            t *= q
            if abs(s) > abs(sn) * 10 ** 6 + 10 ** 6:
                break
        if found is None:
            return ERR
        n = F(found)
    else:
        if n == 1:
            return ERR
        N = int(n)
        r = sn / b1
        # 1 + q + ... + q^(N-1) - r = 0, coefficients highest degree first
        coeffs = [1.0] * N
        coeffs[-1] = fl(1 - r)
        roots = np.roots(coeffs)
        real = sorted({round(float(z.real), 9) for z in roots if abs(z.imag) < 1e-7 and abs(z.real) > 1e-12},
                      reverse=True)
        # polish each root with mpmath (findroot on the exact polynomial)
        rm = mp.mpf(r.numerator) / r.denominator
        pol = lambda x: sum(x ** j for j in range(N)) - rm
        sols = []
        for z in real:
            zz = mp.findroot(pol, mp.mpf(z))
            if all(abs(zz - s0) > 1e-9 for s0 in sols):
                sols.append(zz)
        if not sols:
            return ERR
        out = [{"b1": b1, "q": qq, "n": n, "sn": sn, "bn": (mp.mpf(b1.numerator) / b1.denominator) * qq ** (N - 1)}
               for qq in sorted(sols, reverse=True)]
        return out if len(out) == 2 else (out[0] if len(out) == 1 else ERR)
    return {"b1": b1, "q": q, "n": n, "sn": sn, "bn": b1 * q ** (int(n) - 1)}


def georeiheunendl(b1, q, s):
    args = [b1, q, s]
    if args.count(None) != 1:
        return ERR
    if (b1 is not None and b1 == 0) or (s is not None and s == 0):
        return ERR
    if q is None:
        q = 1 - b1 / s
        if abs(q) >= 1 or q == 0:
            return ERR
    else:
        if q == 0:
            return ERR
        if abs(q) >= 1:
            return DIV
        # partial sums converge to the limit: sum of the first 4000 terms (|q| <= 0.9 in the tests)
        if s is None:
            s = b1 / (1 - q)
            part = geo_sum_mp(b1, q, 4000)
            assert abs(part - mp.mpf(fl(s))) < 1e-9 * max(1, abs(part))
        else:
            b1 = s * (1 - q)
    return {"b1": b1, "q": q, "s": s}


def geosumme(q, n):
    if not is_nat(n, 0):
        return ERR
    return sum((q ** k for k in range(int(n) + 1)), F(0))


# ============================================================================ folgentyp, lists

def folgentyp(lst):
    if len(lst) < 3:
        return ERR
    dif = [lst[i + 1] - lst[i] for i in range(len(lst) - 1)]
    ari = all(x == dif[0] for x in dif)
    geo = all(v != 0 for v in lst)
    if geo:
        quo = [lst[i + 1] / lst[i] for i in range(len(lst) - 1)]
        geo = all(x == quo[0] for x in quo)
    if ari and geo:
        return {"Typ": "konstant", "d": F(0), "q": F(1), "nächstes Glied": lst[-1]}
    if ari:
        return {"Typ": "arithmetisch", "d": dif[0], "a1": lst[0], "nächstes Glied": lst[-1] + dif[0]}
    if geo:
        return {"Typ": "geometrisch", "q": quo[0], "b1": lst[0], "nächstes Glied": lst[-1] * quo[0]}
    return {"Typ": "weder"}


X = sp.Symbol("x")


def S(text):
    """Calculator-like expression text -> sympy (radian mode)."""
    return sp.sympify(text.replace("^", "**"), locals={"pi": sp.pi, "e": sp.E})


def folgenglieder(t, v, n1, n2):
    if n2 < n1:
        return ERR
    e = S(t)
    vs = sp.Symbol(v)
    return [e.subs(vs, k) for k in range(n1, n2 + 1)]


def folgerekursiv(a1, t, v, n):
    if not is_nat(F(n)):
        return ERR
    e = S(t)
    vs = sp.Symbol(v)
    out = [sp.nsimplify(a1) if isinstance(a1, str) else sp.Rational(a1)]
    for _ in range(int(n) - 1):
        out.append(sp.nsimplify(e.subs(vs, out[-1])))
    return out


def summe(t, v, a, b):
    if b < a:
        return ERR
    e = S(t)
    vs = sp.Symbol(v)
    return sum((e.subs(vs, k) for k in range(a, b + 1)), sp.Integer(0))


# ============================================================================ rates of change

def aenderung(f, v, a, b):
    e = S(f)
    vs = sp.Symbol(v)
    fa = e.subs(vs, S(a))
    fb = e.subs(vs, S(b))
    if fa.has(sp.zoo, sp.nan) or fb.has(sp.zoo, sp.nan):
        return ERR
    ab = fb - fa
    rel = UNDEF if sp.simplify(fa) == 0 else ab / fa
    pr = UNDEF if rel == UNDEF else 100 * rel
    dq = UNDEF if sp.simplify(S(b) - S(a)) == 0 else ab / (S(b) - S(a))
    return {"f(a)": fa, "f(b)": fb, "abs. Änderung": ab, "rel. Änderung": rel, "rel. Änd. in %": pr,
            "Differenzenquot.": dq}


def aenderungwerte(ya, yb):
    ab = yb - ya
    if ya == 0:
        return {"abs. Änderung": ab, "rel. Änderung": UNDEF, "rel. Änd. in %": UNDEF, "Faktor yb/ya": UNDEF}
    return {"abs. Änderung": ab, "rel. Änderung": ab / ya, "rel. Änd. in %": 100 * ab / ya, "Faktor yb/ya": yb / ya}


def diffquotient(f, v, a, b):
    e = S(f)
    vs = sp.Symbol(v)
    A, B = S(a), S(b)
    if sp.simplify(B - A) == 0:
        return ERR
    fa, fb = e.subs(vs, A), e.subs(vs, B)
    if fa.has(sp.zoo, sp.nan) or fb.has(sp.zoo, sp.nan):
        return ERR
    return sp.simplify((fb - fa) / (B - A))


def mittlaenderung(xl, yl):
    if len(xl) != len(yl) or len(xl) < 2:
        return ERR
    out = []
    for i in range(len(xl) - 1):
        dx = xl[i + 1] - xl[i]
        if dx == 0:
            return ERR
        out.append((yl[i + 1] - yl[i]) / dx)
    return out


# ============================================================================ vector generation

def num(v):
    """Expected number for JSON."""
    if isinstance(v, F):
        return fl(v)
    if isinstance(v, (sp.Basic,)):
        return float(sp.N(v, 30))
    return float(v)


def tol_for(v):
    return "abs 1e-12" if abs(num(v)) < 1e-300 else "rel 1e-9"


def table_checks(d, labels, col=None):
    out = []
    for L in labels:
        v = d[L]
        if v == UNDEF:
            c = {"label": L, "startswith": "nicht definiert"}
        else:
            c = {"label": L, "value": num(v), "tol": tol_for(v)}
        if col:
            c["col"] = col
        out.append(c)
    return out


def checks_for(res, labels):
    if res == ERR:
        return [{"startswith": "Fehler"}]
    if res == DIV:
        return [{"startswith": "divergent"}]
    if isinstance(res, list):
        out = [{"label": "Lösung", "value": 1, "tol": "abs 0"}, {"label": "Lösung", "value": 2, "tol": "abs 0", "col": 3}]
        out += table_checks(res[0], labels)
        out += table_checks(res[1], labels, col=3)
        return out
    return table_checks(res, labels)


def tiarg(s):
    return "x" if s is None else str(s)


def P(s):
    return None if s == "x" else Q(s)


VEC = []


def add(fn, call, source, checks):
    VEC.append({"fn": fn, "call": call, "source": "verify: " + source, "checks": checks})


def xstyle(fn, func, labels, args, source):
    call = f"{fn}({','.join(args)})"
    res = func(*[P(a) for a in args])
    add(fn, call, source, checks_for(res, labels))
    return res


def build():
    rnd = random.Random(20261202)
    LA = ["a1", "d", "n", "an", "sn"]
    LR = ["a1", "d", "n", "sn", "an"]
    LG = ["b1", "q", "n", "bn", "sn"]
    LGR = ["b1", "q", "n", "sn", "bn"]

    # ---------------------------------------------------------------- arifolge
    A = lambda args, src: xstyle("arifolge", arifolge, LA, args, src)
    A(["3", "4", "10", "x"], "a_n = a1+(n-1)d")
    A(["7.5", "-1.25", "17", "x"], "decimal, negative d")
    A(["3", "4", "x", "39"], "n aus a_n")
    A(["x", "4", "10", "39"], "a1 gesucht")
    A(["3", "x", "10", "39"], "d gesucht")
    A(["800", "800", "12", "x"], "r_12 = 9600 (Rinder)")
    A(["800", "800", "13", "x"], "r_13 = 10400")
    A(["800", "800", "x", "10000"], "10000 EUR -> 12,5 Rinder: kein Folgenglied -> Fehler")
    A(["800", "800", "x", "9600"], "r_n = 9600 -> n = 12")
    A(["1/2", "1/3", "7", "x"], "exact fractions")
    A(["x", "-1/3", "4", "1/2"], "exact fractions, a1 gesucht")
    A(["0.1", "0.1", "x", "0.3"], "decimal n search (0.1 steps)")
    A(["-5", "0", "1", "x"], "n = 1, d = 0: a1 = an")
    A(["1000000", "-2500", "401", "x"], "large values")
    A(["3", "0", "x", "3"], "error: d = 0, n not determinable")
    A(["3", "x", "1", "3"], "error: n = 1, d not determinable")
    A(["3", "4", "0", "x"], "error: n = 0")
    A(["3", "4", "2.5", "x"], "error: n not natural")
    A(["x", "x", "3", "4"], "error: two unknowns")
    A(["3", "4", "x", "-1"], "error: n = 0 would be needed")
    for _ in range(3):
        a1 = rnd.randint(-50, 50)
        d = rnd.choice([-7, -3, 2, 5, 11])
        n = rnd.randint(2, 60)
        an = a1 + (n - 1) * d
        A([str(a1), str(d), "x", str(an)], f"random (seed) n gesucht, a1={a1}, d={d}")
        A([str(a1), str(d), str(n), "x"], "random (seed) an gesucht")

    # ---------------------------------------------------------------- arireihe
    R = lambda args, src: xstyle("arireihe", arireihe, LR, args, src)
    R(["3", "4", "10", "x"], "s_n")
    R(["7.5", "-1.25", "17", "x"], "decimal, negative d")
    R(["1", "1", "100", "x"], "Gauss 1+...+100")
    R(["3", "4", "x", "210"], "n aus s_n")
    R(["x", "4", "10", "210"], "a1 gesucht")
    R(["3", "x", "10", "210"], "d gesucht")
    R(["10", "-2", "x", "30"], "n gesucht, zwei natuerliche Loesungen n = 5 und n = 6")
    R(["5", "0", "x", "35"], "d = 0: n = sn/a1 = 7")
    R(["1/2", "1/3", "6", "x"], "exact fractions")
    R(["x", "0.5", "8", "30"], "decimal d, a1 gesucht")
    R(["3", "4", "x", "200"], "error: no natural n")
    R(["1", "1", "x", "-10"], "error: no real n (negative discriminant)")
    R(["0", "0", "x", "5"], "error: a1 = d = 0")
    R(["3", "x", "1", "3"], "error: n = 1, d not determinable")
    R(["3", "4", "-2", "x"], "error: n negative")
    R(["x", "4", "x", "210"], "error: two unknowns")
    R(["-1000", "7", "x", "-41425"], "large values, n gesucht: n = 50 (other root 236.7 not natural)")
    for _ in range(3):
        a1 = rnd.randint(-30, 30)
        d = rnd.choice([1, 2, 3, 6])
        n = rnd.randint(2, 80)
        s = sum(ari_terms(F(a1), F(d), n))
        R([str(a1), str(d), "x", str(s)], f"random (seed) n gesucht a1={a1} d={d}")

    # ---------------------------------------------------------------- arifolge2
    def A2(args, src):
        res = arifolge2(*[Q(a) for a in args])
        call = f"arifolge2({','.join(args)})"
        if res == ERR:
            add("arifolge2", call, src, [{"startswith": "Fehler"}])
        else:
            add("arifolge2", call, src, table_checks(res, ["a1", "d"]))
        return res
    A2(["3", "11", "8", "31"], "d und a1 aus zwei Gliedern")
    A2(["8", "31", "3", "11"], "same, terms given in reverse order")
    A2(["12", "9600", "13", "10400"], "r_12, r_13 -> a1 = 800, d = 800")
    A2(["1", "10", "5", "2"], "decreasing, d = -2")
    A2(["2", "1/2", "5", "3/2"], "exact fractions d = 1/3")
    A2(["4", "2.5", "10", "-0.5"], "decimals d = -0.5")
    A2(["3", "5", "9", "5"], "constant sequence d = 0")
    A2(["3", "11", "3", "11"], "error: n1 = n2")
    A2(["0", "11", "3", "20"], "error: n1 = 0")
    A2(["1.5", "11", "3", "20"], "error: n1 not natural")
    # law strings: prefixes that are the same in Auto and Approximate documents
    add("arifolge2", "arifolge2(3,11,8,31)", "explizites Gesetz as text (prefix)",
        [{"label": "Gesetz an =", "startswith": "3"}, {"label": "vereinfacht an =", "startswith": "4"}])
    add("arifolge2", "arifolge2(1,1,5,5)", "a_n = n (vereinfacht exactly 'n' in every mode)",
        [{"label": "a1", "value": 1, "tol": "rel 1e-12"}, {"label": "d", "value": 1, "tol": "rel 1e-12"},
         {"label": "vereinfacht an =", "string": "n"}])
    add("arifolge2", "arifolge2(1,-1,4,-4)", "a_n = -n",
        [{"label": "vereinfacht an =", "string": "-n"}])

    # ---------------------------------------------------------------- geofolge
    G = lambda args, src: xstyle("geofolge", geofolge, LG, args, src)
    G(["3", "2", "10", "x"], "b_n")
    G(["500", "0.8", "6", "x"], "decimal q")
    G(["4", "-0.5", "5", "x"], "negative q")
    G(["3", "2", "x", "1536"], "n aus b_n")
    G(["x", "2", "10", "1536"], "b1 gesucht")
    G(["3", "x", "10", "1536"], "q gesucht, n-1 = 9 odd: one q")
    G(["3", "x", "11", "3072"], "q gesucht, n-1 = 10 even: q = +-2^(1/10)*... two solutions")
    G(["1", "x", "3", "4"], "q gesucht, n-1 = 2 even: q = 2 and q = -2")
    G(["1", "x", "4", "-8"], "q gesucht, n-1 = 3 odd, negative ratio: q = -2")
    G(["1", "x", "3", "-4"], "error: q gesucht, n-1 even, bn/b1 < 0")
    G(["1", "2", "64", "x"], "Sissa: field 63 = 64th term, W_63 = 2^63")
    G(["100", "1.05", "11", "x"], "y_10 = 100*1.05^10 (y_0 = b_1, so n = 11)")
    G(["100", "0.88", "9", "x"], "y_8 = 100*(1-0.12)^8 (n = 9)")
    G(["1/2", "1/3", "5", "x"], "exact fractions")
    G(["1", "-2", "x", "-8"], "n gesucht with negative q: n = 4")
    G(["1", "-2", "x", "8"], "error: n gesucht, sign does not fit (-2)^k = 8 impossible")
    G(["3", "2", "x", "1000"], "error: 1000 is no term")
    G(["0", "2", "5", "x"], "error: b1 = 0")
    G(["3", "0", "5", "x"], "error: q = 0")
    G(["3", "1", "x", "3"], "error: q = 1, n not determinable")
    G(["3", "x", "1", "3"], "error: n = 1, q not determinable")
    G(["3", "2", "0", "x"], "error: n = 0")
    G(["5", "1", "7", "x"], "q = 1: sn = n*b1 = 35")
    for _ in range(3):
        b1 = rnd.choice([1, 2, 3, 5, -4])
        q = rnd.choice([2, 3, -2, F(1, 2)])
        n = rnd.randint(2, 15)
        bn = F(b1) * F(q) ** (n - 1)
        G([str(b1), str(q), "x", str(bn)], f"random (seed) n gesucht b1={b1} q={q}")

    # ---------------------------------------------------------------- geofolge2
    def G2(args, src):
        res = geofolge2(*[Q(a) for a in args])
        call = f"geofolge2({','.join(args)})"
        if res == ERR:
            add("geofolge2", call, src, [{"startswith": "Fehler"}])
        elif isinstance(res, list):
            ch = [{"label": "Lösung", "value": 1, "tol": "abs 0"}]
            ch += table_checks(res[0], ["b1", "q"]) + table_checks(res[1], ["b1", "q"], col=3)
            add("geofolge2", call, src, ch)
        else:
            add("geofolge2", call, src, table_checks(res, ["b1", "q"]))
        return res
    G2(["2", "6", "5", "48"], "q und b1 aus zwei Gliedern")
    G2(["5", "48", "2", "6"], "same, reverse order")
    G2(["12", "1398.98", "19", "2397.61"], "K_11 = b_12, K_18 = b_19 -> b1 = K_0 = 600, q = 1.08")
    G2(["11", "1398.98", "18", "2397.61"], "typed with the indices 11 and 18: b1 = K_1 = 648")
    G2(["1", "2", "3", "18"], "n2-n1 = 2 even: q = 3 and q = -3")
    G2(["1", "2", "4", "-54"], "n2-n1 = 3 odd, signs differ: q = -3")
    G2(["2", "8", "4", "2"], "q = 1/2 and -1/2 (even), b1 = 16 / -16")
    G2(["1", "1", "3", "-4"], "error: n2-n1 even, signs differ")
    G2(["1", "0", "3", "4"], "error: term 0")
    G2(["2", "6", "2", "6"], "error: n1 = n2")
    G2(["1", "2", "2.5", "3"], "error: n not natural")
    add("geofolge2", "geofolge2(2,6,5,48)", "law text (prefix)",
        [{"label": "Gesetz bn =", "startswith": "3"}])

    # ---------------------------------------------------------------- georeihe
    GR = lambda args, src: xstyle("georeihe", georeihe, LGR, args, src)
    GR(["3", "2", "10", "x"], "s_n")
    GR(["500", "0.8", "6", "x"], "decimal q")
    GR(["4", "-0.5", "5", "x"], "negative q")
    GR(["5", "1", "7", "x"], "q = 1: s_n = n*b1")
    GR(["3", "2", "x", "3069"], "n aus s_n")
    GR(["x", "2", "10", "3069"], "b1 gesucht")
    GR(["3", "x", "10", "3069"], "q gesucht (numerisch): q = 2")
    GR(["1", "x", "3", "7"], "q gesucht: 1+q+q^2 = 7 -> q = 2 and q = -3")
    GR(["5", "x", "7", "35"], "q gesucht with q = 1 as a solution, plus a negative root")
    GR(["5", "x", "3", "5"], "q gesucht: 1+q+q^2 = 1 -> q = -1 (q = 0 excluded)")
    GR(["1", "x", "3", "0.5"], "error: q gesucht, 1+q+q^2 = 0.5 has no real root")
    GR(["1", "2", "64", "x"], "Sissa: S_63 = 2^64-1 (64 fields)")
    GR(["1", "3", "5", "x"], "Kasten: sum_{k=0}^{4} 3^k = 121 (n+1 = 5 Glieder)")
    GR(["1", "0.5", "11", "x"], "Kasten: sum_{k=0}^{10} 0.5^k = 2047/1024")
    GR(["1", "1.05", "21", "x"], "Kasten: sum_{k=0}^{20} 1.05^k")
    GR(["1/2", "1/3", "4", "x"], "exact fractions")
    GR(["5", "1", "x", "35"], "n gesucht with q = 1: n = 7")
    GR(["1", "-2", "x", "-5"], "n gesucht with negative q: 1-2+4-8 = -5 -> n = 4")
    GR(["1", "-1", "x", "1"], "error: q = -1, n not unique")
    GR(["3", "2", "x", "3000"], "error: no natural n")
    GR(["x", "-1", "4", "0"], "error: q^n = 1, b1 not determinable")
    GR(["0", "2", "5", "x"], "error: b1 = 0")
    GR(["3", "2", "1.5", "x"], "error: n not natural")
    GR(["3", "x", "1", "3"], "error: n = 1, q not determinable")
    for _ in range(3):
        b1 = rnd.choice([1, 2, 3, -5])
        q = rnd.choice([2, 3, F(1, 2), -2])
        n = rnd.randint(2, 12)
        s = geo_sum_exact(F(b1), F(q), n)
        GR([str(b1), str(q), "x", str(s)], f"random (seed) n gesucht b1={b1} q={q}")

    # ---------------------------------------------------------------- georeiheunendl
    GU = lambda args, src: xstyle("georeiheunendl", georeiheunendl, ["b1", "q", "s"], args, src)
    GU(["500", "0.8", "x"], "s = b1/(1-q)")
    GU(["4", "-0.5", "x"], "negative q")
    GU(["0.5", "0.5", "x"], "Beispiel")
    GU(["1", "1.5", "x"], "divergent q = 1.5")
    GU(["2", "-1", "x"], "divergent q = -1")
    GU(["2", "1", "x"], "divergent q = 1")
    GU(["1", "1/2", "x"], "Kasten: 1+q+q^2+... = 1/(1-q), q = 0.5 -> 2")
    GU(["1", "-0.25", "x"], "Kasten: q = -0.25 -> 0.8")
    GU(["500", "x", "2500"], "q gesucht")
    GU(["x", "0.8", "2500"], "b1 gesucht")
    GU(["x", "2", "10"], "b1 gesucht, |q| >= 1 -> divergent")
    GU(["1", "x", "0.4"], "error: q gesucht gives q = -1.5")
    GU(["3", "x", "3"], "error: q gesucht gives q = 0")
    GU(["0", "0.5", "x"], "error: b1 = 0")
    GU(["1", "0", "x"], "error: q = 0")
    GU(["x", "x", "2"], "error: two unknowns")
    GU(["-3", "1/3", "x"], "negative b1, exact q")

    # ---------------------------------------------------------------- geosumme
    def GS(q, n, src):
        res = geosumme(Q(q), Q(n))
        call = f"geosumme({q},{n})"
        add("geosumme", call, src, [{"startswith": "Fehler"}] if res == ERR else
            [{"value": num(res), "tol": tol_for(res)}])
    GS("3", "4", "Kasten q = 3, n = 4 -> 121")
    GS("0.5", "10", "Kasten q = 0.5, n = 10")
    GS("1/2", "10", "Kasten exact 2047/1024")
    GS("1.05", "20", "Kasten q = 1.05, n = 20")
    GS("2", "63", "S_63 = 2^64-1")
    GS("1", "5", "q = 1: n+1 = 6 terms")
    GS("-1", "4", "q = -1, n even -> 1")
    GS("-1", "5", "q = -1, n odd -> 0")
    GS("7", "0", "n = 0: only q^0 = 1")
    GS("-2", "9", "negative q")
    GS("2", "-1", "error: n negative")
    GS("2", "2.5", "error: n not natural")
    add("geosumme", "geosumme(2,n)", "S_n = 2^(n+1)-1 symbolic",
        [{"equals": "2^(n+1)-1", "at": {"n": 5}}])

    # ---------------------------------------------------------------- folgentyp
    def FT(lst, src, extra=None):
        vals = [Q(s) for s in lst]
        res = folgentyp(vals)
        call = "folgentyp({" + ",".join(lst) + "})"
        if res == ERR:
            add("folgentyp", call, src, [{"startswith": "Fehler"}])
            return
        typ = res["Typ"]
        ch = [{"label": "Typ", "startswith": typ}]
        for L in ("d", "q", "a1", "b1", "nächstes Glied"):
            if L in res:
                ch.append({"label": L, "value": num(res[L]), "tol": tol_for(res[L])})
        add("folgentyp", call, src, ch + (extra or []))
    FT(["3", "7", "11", "15"], "arithmetisch d = 4")
    FT(["1", "2", "4", "8", "16", "32"], "geometrisch q = 2")
    FT(["500", "400", "320"], "geometrisch q = 0.8")
    FT(["4", "-2", "1", "-1/2"], "geometrisch q = -1/2")
    FT(["7.5", "6.25", "5", "3.75"], "decimal arithmetisch d = -1.25")
    FT(["100", "105", "110.25", "115.7625"], "decimal geometrisch q = 1.05")
    FT(["5", "5", "5"], "konstant")
    FT(["1", "4", "9", "16"], "weder (Quadratzahlen)")
    FT(["0", "1", "2"], "arithmetisch with a zero term")
    FT(["9600", "10400", "11200"], "r_n = 800 n")
    FT(["1", "2"], "error: fewer than 3 terms")

    # ---------------------------------------------------------------- folgenglieder
    def FG(t, v, n1, n2, src):
        res = folgenglieder(t, v, n1, n2)
        call = f"folgenglieder({t},{v},{n1},{n2})"
        add("folgenglieder", call, src, [{"startswith": "Fehler"}] if res == ERR else
            [{"list": [num(z) for z in res], "tol": "rel 1e-9"}])
    FG("2^n", "n", 0, 7, "W_n = 2^n, n = 0..7")
    FG("3+(n-1)*4", "n", 1, 5, "a_n = 3+(n-1)*4")
    FG("800*n", "n", 12, 13, "r_12 = 9600, r_13 = 10400")
    FG("1/n", "n", 1, 4, "exact fractions")
    FG("100*1.05^n", "n", 0, 3, "y_n = 100*1.05^n")
    FG("sin(n*pi/2)", "n", 0, 4, "trig in radians")
    FG("(-1)^k*k", "k", -2, 2, "other variable name, negative indices")
    add("folgenglieder", "folgenglieder(2^n,n,5,3)", "error: n2 < n1", [{"startswith": "Fehler"}])
    add("folgenglieder", "folgenglieder(2^n,n,0.5,3)", "error: n1 not whole", [{"startswith": "Fehler"}])

    # ---------------------------------------------------------------- folgerekursiv
    def FR(a1, t, v, n, src):
        res = folgerekursiv(a1, t, v, n)
        call = f"folgerekursiv({a1},{t},{v},{n})"
        add("folgerekursiv", call, src, [{"startswith": "Fehler"}] if res == ERR else
            [{"list": [num(z) for z in res], "tol": "rel 1e-9"}])
    FR("1", "2*v", "v", 8, "doubling")
    FR("3", "v+4", "v", 5, "a_(n+1) = a_n + d")
    FR("500", "0.8*v", "v", 4, "b_(n+1) = b_n*q, q = 0.8")
    FR("100", "0.8*v+10", "v", 4, "affine recursion")
    FR("2", "v^2-1", "v", 4, "non-linear recursion")
    FR("7", "v/2", "v", 1, "n = 1: only a1")
    add("folgerekursiv", "folgerekursiv(1,2*v,v,0)", "error: n = 0", [{"startswith": "Fehler"}])
    add("folgerekursiv", "folgerekursiv(1,2*v,v,2.5)", "error: n not natural", [{"startswith": "Fehler"}])

    # ---------------------------------------------------------------- summe
    def SU(t, v, a, b, src):
        res = summe(t, v, a, b)
        call = f"summe({t},{v},{a},{b})"
        add("summe", call, src, [{"startswith": "Fehler"}] if res == ERR else
            [{"value": num(res), "tol": tol_for(res)}])
    SU("2^k", "k", 0, 63, "S_63 = 2^64-1")
    SU("k", "k", 1, 100, "Gauss 5050")
    SU("3+(k-1)*4", "k", 1, 10, "arithmetische Reihe 210")
    SU("0.5^k", "k", 0, 10, "Kasten q = 0.5")
    SU("500*0.8^(i-1)", "i", 1, 6, "geom. Reihe 1844.64")
    SU("1/k^2", "k", 1, 3, "exact fractions 49/36")
    SU("k^2", "k", -3, 3, "negative start")
    add("summe", "summe(k,k,5,3)", "error: b < a", [{"startswith": "Fehler"}])
    add("summe", "summe(k,k,1.5,3)", "error: a not whole", [{"startswith": "Fehler"}])
    add("summe", "summe(k,k,1,n)", "symbolic end: n(n+1)/2", [{"equals": "n*(n+1)/2", "at": {"n": 7}}])
    add("summe", "summe(0.5^k,k,0,infinity)", "infinite geometric series -> 2",
        [{"value": 2.0, "tol": "rel 1e-9"}])

    # ---------------------------------------------------------------- aenderung
    LAE = ["f(a)", "f(b)", "abs. Änderung", "rel. Änderung", "rel. Änd. in %", "Differenzenquot."]

    def AE(f, v, a, b, src):
        res = aenderung(f, v, a, b)
        call = f"aenderung({f},{v},{a},{b})"
        add("aenderung", call, src, [{"startswith": "Fehler"}] if res == ERR else table_checks(res, LAE))
    AE("x^2+1", "x", "1", "3", "Beispiel")
    AE("100*1.05^x", "x", "0", "10", "Beispiel")
    AE("x^3-6*x^2+9*x+2", "x", "1", "5", "Beispiel")
    AE("x^2-1", "x", "1", "3", "f(a) = 0: relative Aenderung nicht definiert")
    AE("x^2+1", "x", "2", "2", "b = a: Differenzenquotient nicht definiert")
    AE("sin(x)", "x", "0", "pi/2", "sin on [0, pi/2] (radian), f(a) = 0")
    AE("5*t^2", "t", "1", "3", "Durchschnittsgeschwindigkeit 20")
    AE("x^2-x-1", "x", "1", "3", "running example f = x^2-x-1")
    AE("-2*x", "x", "1", "3", "negative f(a): relative change -2")
    add("aenderung", "aenderung(1/x,x,0,1)", "error: f not defined at a", [{"startswith": "Fehler"}])

    # ---------------------------------------------------------------- aenderungwerte
    def AW(ya, yb, src):
        res = aenderungwerte(Q(ya), Q(yb))
        add("aenderungwerte", f"aenderungwerte({ya},{yb})", src,
            table_checks(res, ["abs. Änderung", "rel. Änderung", "rel. Änd. in %", "Faktor yb/ya"]))
    AW("10", "16.16", "Biomasse 10 g -> 16.16 g")
    AW("100", "80", "decrease by 20 %")
    AW("2", "10", "f(1) = 2, f(3) = 10 -> 400 %")
    AW("0", "5", "ya = 0: relative change nicht definiert")
    AW("-4", "-2", "negative values: (yb-ya)/ya = -0.5")
    AW("1/3", "1/2", "exact fractions")
    AW("1398.98", "2397.61", "capital growth in 7 years")

    # ---------------------------------------------------------------- diffquotient
    def DQ(f, v, a, b, src):
        res = diffquotient(f, v, a, b)
        call = f"diffquotient({f},{v},{a},{b})"
        add("diffquotient", call, src, [{"startswith": "Fehler"}] if res == ERR else
            [{"value": num(res), "tol": tol_for(res)}])
    DQ("x^2-x-1", "x", "1", "3", "Beispiel")
    DQ("sin(x)", "x", "0", "pi/2", "radian 2/pi")
    DQ("5*t^2", "t", "1", "3", "Durchschnittsgeschwindigkeit")
    DQ("x^2-x-1", "x", "2", "3", "secant h = 1 -> 4")
    DQ("x^2-x-1", "x", "2", "2.1", "secant h = 0.1 -> 3.1")
    DQ("x^2-x-1", "x", "2", "2.01", "secant h = 0.01 -> 3.01")
    DQ("x^2-x-1", "x", "2", "2.001", "secant h = 0.001 -> 3.001")
    DQ("x^2+1", "x", "3", "1", "reverse order gives the same slope")
    DQ("100*1.05^x", "x", "0", "10", "Beispiel")
    DQ("x^2+1", "x", "2", "2", "error: b = a")
    DQ("1/x", "x", "0", "1", "error: f not defined at a")
    add("diffquotient", "diffquotient(x^2-x-1,x,2,2+h)", "symbolic secant slope 3+h",
        [{"equals": "3+h", "at": {"h": 0.25}}])
    add("diffquotient", "diffquotient(x^2+1,x,x0,x0+h)", "difference quotient in [x; x+dx]: 2*x0+h",
        [{"equals": "2*x0+h", "at": {"x0": 1.5, "h": 0.25}}])

    # ---------------------------------------------------------------- mittlaenderung
    def ML(xl, yl, src):
        res = mittlaenderung([Q(s) for s in xl], [Q(s) for s in yl])
        call = "mittlaenderung({" + ",".join(xl) + "},{" + ",".join(yl) + "})"
        add("mittlaenderung", call, src, [{"startswith": "Fehler"}] if res == ERR else
            [{"list": [num(z) for z in res], "tol": "rel 1e-9"}])
    ML(["0", "1", "2", "4", "8", "16"], ["10", "10.3", "10.62", "11.27", "12.71", "16.16"],
       "Biomasse")
    ML(["0", "16"], ["10", "16.16"], "whole interval 0.385")
    ML(["1", "4"], ["2", "11"], "> 3")
    ML(["2", "6"], ["7", "5"], "> -1/2")
    ML(["-3", "-2", "-1", "0", "1", "2", "3", "4"], ["11", "5", "1", "-1", "-1", "1", "5", "11"],
       "Wertetabelle f = x^2-x-1")
    ML(["0", "1", "2"], ["1", "2"], "error: different lengths")
    ML(["1"], ["2"], "error: only one point")
    ML(["0", "1", "1"], ["1", "2", "3"], "error: equal x values")
    for _ in range(2):
        k = rnd.randint(3, 6)
        xs = sorted(rnd.sample(range(-20, 40), k))
        ys = [rnd.randint(-100, 100) for _ in range(k)]
        ML([str(v) for v in xs], [str(v) for v in ys], "random (seed)")


def selfcheck():
    # round trips
    r = arifolge(F(3), F(4), F(10), None)
    assert r["an"] == 39 and r["sn"] == 210
    assert arifolge(F(3), F(4), None, F(39))["n"] == 10
    assert arifolge(None, F(4), F(10), F(39))["a1"] == 3
    assert arifolge(F(3), None, F(10), F(39))["d"] == 4
    assert arireihe(F(3), F(4), None, F(210))["n"] == 10
    two = arireihe(F(10), F(-2), None, F(30))
    assert [t["n"] for t in two] == [5, 6]
    assert arireihe(None, F(4), F(10), F(210))["a1"] == 3
    assert arireihe(F(3), None, F(10), F(210))["d"] == 4
    assert geofolge(F(3), F(2), F(10), None)["bn"] == 1536
    assert geofolge(F(3), F(2), None, F(1536))["n"] == 10
    g = geofolge(F(1), None, F(3), F(4))
    assert abs(g[0]["q"] - 2) < 1e-30 and abs(g[1]["q"] + 2) < 1e-30
    assert georeihe(F(3), F(2), F(10), None)["sn"] == 3069
    assert georeihe(F(3), F(2), None, F(3069))["n"] == 10
    q2 = georeihe(F(1), None, F(3), F(7))
    assert abs(q2[0]["q"] - 2) < 1e-25 and abs(q2[1]["q"] + 3) < 1e-25
    assert geosumme(F(3), F(4)) == 121 and geosumme(F(1, 2), F(10)) == F(2047, 1024)
    assert geosumme(F(2), F(63)) == 2 ** 64 - 1
    assert georeiheunendl(F(500), F(4, 5), None)["s"] == 2500
    assert mittlaenderung([F(0), F(1)], [F(10), F(103, 10)]) == [F(3, 10)]
    assert diffquotient("x^2-x-1", "x", "2", "2.001") - 3.001 < 1e-12
    print("selfcheck ok")


if __name__ == "__main__":
    selfcheck()
    build()
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "..", "vectors", "p07a_folgen.verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in VEC))
        fh.write("\n]\n")
    from collections import Counter
    print(len(VEC), "vectors written to", os.path.normpath(out))
    print(Counter(v["fn"] for v in VEC))
