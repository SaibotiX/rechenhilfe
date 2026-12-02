"""Independent reference implementation for package p11 (wahrscheinlichkeit).

Written from the textbook formulas of probability and statistics, independently of
p11_wahrscheinlichkeit_expected.py.  All mathematics is done with exact rationals (sympy) or with mpmath at
50 digits; nothing here uses the emulator.

Running this file writes tests/vectors/p11_wahrscheinlichkeit.verify.json (fixed random seed).

Formulas:
  rules  domain: n in N\\{0}; k in N with k <= n
        n! = n*(n-1)*...*1, 0! = 1, 1! = 1 ;  (n over k) = n!/(k!*(n-k)!)
        Laplace: P(A) = (favourable outcomes)/(possible outcomes)
        P(not A) = 1 - P(A) ; P(A and B) = P(A)*P(B|A) = P(B)*P(A|B) ; independent: P(A and B) = P(A)*P(B)
        P(A or B) = P(A) + P(B) - P(A and B) ; incompatible: P(A or B) = P(A) + P(B)
        P(A|B) = P(A and B)/P(B)
        Bayes: P(A|B) = P(A)*P(B|A)/P(B) = P(A)*P(B|A)/(P(A)*P(B|A) + P(not A)*P(B|not A))
  distributions  mu = E(X) = Sum x_i*P(X=x_i) ; sigma^2 = V(X) = Sum (x_i-mu)^2*P(X=x_i) ; sigma = sqrt(V(X))
        Binomial (domain: n in N\\{0}; k in N; p in R with k <= n and 0 <= p <= 1):
          P(X=k) = (n over k)*p^k*(1-p)^(n-k) ; E(X) = mu = n*p ; V(X) = sigma^2 = n*p*(1-p)
        Normal N(mu; sigma^2) (domain: sigma > 0): P(X <= x1) = F(x1) = Int_-inf^x1 f(x) dx,
          f(x) = 1/(sigma*sqrt(2*pi)) * e^(-1/2*((x-mu)/sigma)^2)
          sigma-Umgebungen 0.683 / 0.954 / 0.997 ; z = (x-mu)/sigma ; Phi(z) = P(Z <= z) ; Phi(-z) = 1-Phi(z)
          P(-z <= Z <= z) = 2*Phi(z) - 1 ; table 90 % -> 1.645, 95 % -> 1.960, 99 % -> 2.576
  intervals  domain: sigma > 0 and 0 < alpha < 1 ; z_(1-alpha/2) and t_(f;1-alpha/2) quantiles
        single value:  [mu - z*sigma ; mu + z*sigma]
        sample mean:   [mu - z*sigma/sqrt(n) ; mu + z*sigma/sqrt(n)]
        CI sigma known:   [xq - z*sigma/sqrt(n) ; xq + z*sigma/sqrt(n)]
        CI sigma unknown: [xq - t*s_(n-1)/sqrt(n) ; xq + t*s_(n-1)/sqrt(n)], f = n - 1
Derived (catalog): P(X<=k), P(X<k), P(X>=k), P(X>k), P(k1<=X<=k2) as sums of P(X=i);
  smallest n with 1-(1-p)^n >= Pmin ; P(a<=X<=b) = F(b)-F(a) ; P(X>=a) = 1-F(a) ; quantiles ;
  sample size n >= (z*sigma/b)^2 rounded up ; gamma = 1-alpha (catalog: a value < 0.5 is taken as alpha).

Error policy of this reference (ERR = the function must answer with a "Fehler: ..." string):
  non-integer / negative n, k ; k > n (domain k <= n) ; probabilities outside [0;1] ; contradictory
  probabilities (result outside [0;1], P(A and B) > P(A) or P(B)) ; P(B) = 0 in a conditional probability ;
  sigma <= 0 ; quantile probability not in (0;1) ; gamma/alpha not in (0;1) ; sum of the probabilities of a
  discrete random variable != 1 ; lists of different length ; a > b ; k1 > k2.
"""
import json
import math
import os
import random

import mpmath as mp
import sympy as sp

mp.mp.dps = 50

ERR = "ERR"


# ----------------------------------------------------------------------------- input parsing

class NonNumeric(ValueError):
    pass


def Q(s):
    """calculator number text -> exact sympy number (decimals are read as exact decimal fractions)."""
    if isinstance(s, (int, float)):
        s = repr(s)
    t = str(s).replace("^", "**").replace("%", "/100")
    e = sp.sympify(t, rational=True)
    if e.free_symbols or not e.is_real:
        raise NonNumeric(str(s))
    return e


def M(s):
    """exact sympy number -> mpf (50 digits)."""
    return mp.mpf(str(sp.N(Q(s) if not isinstance(s, sp.Basic) else s, 60)))


def is_int(v):
    v = sp.nsimplify(v) if not isinstance(v, sp.Basic) else v
    return bool(v.is_integer)


def _f(v):
    return float(v) if not isinstance(v, sp.Basic) else float(sp.N(v, 30))


# ----------------------------------------------------------------------------- special functions

def Phi(z):
    return mp.ncdf(z)


def phi_density(z):
    return mp.npdf(z)


def Phi_inv(p):
    p = mp.mpf(p)
    return mp.sqrt(2) * mp.erfinv(2 * p - 1)


def t_cdf(t, f):
    t = mp.mpf(t)
    f = mp.mpf(f)
    x = f / (f + t * t)
    tail = mp.betainc(f / 2, mp.mpf(1) / 2, 0, x, regularized=True) / 2
    return 1 - tail if t >= 0 else tail


def t_inv(p, f):
    p = mp.mpf(p)
    if p == mp.mpf("0.5"):
        return mp.mpf(0)
    # start value from a Cornish-Fisher-free bisection bracket, then secant/Newton via findroot
    lo, hi = mp.mpf(-1), mp.mpf(1)
    while t_cdf(lo, f) > p:
        lo *= 2
    while t_cdf(hi, f) < p:
        hi *= 2
    for _ in range(80):        # bisection to a good start
        mid = (lo + hi) / 2
        if t_cdf(mid, f) < p:
            lo = mid
        else:
            hi = mid
    return mp.findroot(lambda t: t_cdf(t, f) - p, (lo + hi) / 2)


# ----------------------------------------------------------------------------- 19.1-19.2

def fakultaet(n):
    n = Q(n)
    if n < 0 or not n.is_integer:
        return ERR
    return sp.factorial(n)


def binomialkoeff(n, k):
    n, k = Q(n), Q(k)
    if n < 0 or not n.is_integer or k < 0 or not k.is_integer or k > n:
        return ERR
    return sp.factorial(n) / (sp.factorial(k) * sp.factorial(n - k))


def laplace(g, m):
    g, m = Q(g), Q(m)
    if m <= 0 or not m.is_integer or g < 0 or not g.is_integer or g > m:
        return ERR
    return sp.Rational(g, m)


# ----------------------------------------------------------------------------- 19.3-19.5

def _prob_ok(*vals):
    return all(0 <= v <= 1 for v in vals)


def additionssatz(pa, pb, pab, pvb):
    args = [pa, pb, pab, pvb]
    unknown = [i for i, a in enumerate(args) if a == "x"]
    if len(unknown) != 1:
        return ERR
    vals = [None if a == "x" else Q(a) for a in args]
    if not _prob_ok(*[v for v in vals if v is not None]):
        return ERR
    a, b, c, d = vals
    u = unknown[0]
    if u == 3:
        d = a + b - c
    elif u == 2:
        c = a + b - d
    elif u == 0:
        a = d - b + c
    else:
        b = d - a + c
    # consistency of the four probabilities (all exact rationals here)
    if not _prob_ok(a, b, c, d) or c > a or c > b:
        return ERR
    return {"pa": a, "pb": b, "pab": c, "pvb": d}


def multiplsatz(pa, pba, pab):
    args = [pa, pba, pab]
    unknown = [i for i, a in enumerate(args) if a == "x"]
    if len(unknown) != 1:
        return ERR
    vals = [None if a == "x" else Q(a) for a in args]
    if not _prob_ok(*[v for v in vals if v is not None]):
        return ERR
    a, b, c = vals
    u = unknown[0]
    if u == 2:
        c = a * b
    elif u == 0:
        if b == 0:
            return ERR            # P(A) undetermined (c = 0) or contradiction (c > 0)
        a = c / b
    else:
        if a == 0:
            return ERR            # P(B|A) undefined for P(A) = 0
        b = c / a
    if not _prob_ok(a, b, c):
        return ERR
    return {"pa": a, "pba": b, "pab": c}


def bedingtew(pab, pb):
    c, b = Q(pab), Q(pb)
    if not _prob_ok(c, b) or b == 0 or c > b:
        return ERR
    return c / b


def bayes(pa, pba, pbna):
    a, b, c = Q(pa), Q(pba), Q(pbna)
    if not _prob_ok(a, b, c):
        return ERR
    ab = a * b
    nab = (1 - a) * c
    pB = ab + nab
    if pB == 0:
        return ERR
    return {"pna": 1 - a, "pab": ab, "pnab": nab, "pb": pB, "pagb": ab / pB, "pnagb": nab / pB}


def vierfeldertafel(pa, pb, pab):
    a, b, c = Q(pa), Q(pb), Q(pab)
    if not _prob_ok(a, b, c) or c > a or c > b or a + b - c > 1:
        return ERR
    r = {"AB": c, "nAB": b - c, "AnB": a - c, "nAnB": 1 - a - b + c, "A": a, "nA": 1 - a,
         "B": b, "nB": 1 - b,
         "agb": None if b == 0 else c / b,
         "bga": None if a == 0 else c / a,
         "indep": (c == a * b)}
    return r


# ----------------------------------------------------------------------------- 19.6 discrete random variable

def erwartungswert(xs, ps):
    if len(xs) != len(ps):
        return ERR
    X = [Q(v) for v in xs]
    P = [Q(v) for v in ps]
    if not _prob_ok(*P):
        return ERR
    s = sum(P)
    if abs(s - 1) > sp.Rational(1, 10 ** 9):
        return ERR
    mu = sum(x * p for x, p in zip(X, P))
    var = sum((x - mu) ** 2 * p for x, p in zip(X, P))
    return {"sum": s, "mu": mu, "var": var, "sd": sp.sqrt(var)}


# ----------------------------------------------------------------------------- 19.7 binomial

def _binom_pmf(n, p, k):
    return sp.binomial(n, k) * p ** k * (1 - p) ** (n - k)


def _binom_checks(n, p):
    return n.is_integer and n >= 1 and 0 <= p <= 1


def binomialvert(n, p, k):
    n, p, k = Q(n), Q(p), Q(k)
    if not _binom_checks(n, p) or not k.is_integer or k < 0 or k > n:
        return ERR
    pm = [_binom_pmf(n, p, i) for i in range(int(n) + 1)]
    kk = int(k)
    return {"eq": pm[kk], "le": sum(pm[:kk + 1]), "lt": sum(pm[:kk]), "ge": sum(pm[kk:]), "gt": sum(pm[kk + 1:]),
            "mu": n * p, "var": n * p * (1 - p), "sd": sp.sqrt(n * p * (1 - p))}


def binomialbereich(n, p, k1, k2):
    n, p, k1, k2 = Q(n), Q(p), Q(k1), Q(k2)
    if not _binom_checks(n, p):
        return ERR
    if not k1.is_integer or not k2.is_integer or k1 < 0 or k2 < 0 or k2 > n or k1 > k2:
        return ERR
    return sum(_binom_pmf(n, p, i) for i in range(int(k1), int(k2) + 1))


def binomialminn(p, pw):
    p, pw = Q(p), Q(pw)
    if p <= 0 or p > 1 or pw <= 0 or pw >= 1:
        return ERR
    if p == 1:
        return sp.Integer(1)
    # exact search: smallest n with 1-(1-p)^n >= pw  <=>  (1-p)^n <= 1-pw
    q = 1 - p
    nr = mp.log(M(1 - pw)) / mp.log(M(q))
    n = max(1, int(mp.ceil(nr)) - 2)
    while not (1 - q ** n >= pw):
        n += 1
    while n > 1 and 1 - q ** (n - 1) >= pw:
        n -= 1
    return sp.Integer(n)


# ----------------------------------------------------------------------------- 19.8 normal

def _sig_ok(s):
    return s > 0


def normalvert(mu, sig, a, b):
    mu, sig, a, b = M(mu), M(sig), M(a), M(b)
    if not _sig_ok(sig) or a > b:
        return ERR
    return Phi((b - mu) / sig) - Phi((a - mu) / sig)


def normalbis(mu, sig, b):
    mu, sig, b = M(mu), M(sig), M(b)
    if not _sig_ok(sig):
        return ERR
    return Phi((b - mu) / sig)


def normalab(mu, sig, a):
    mu, sig, a = M(mu), M(sig), M(a)
    if not _sig_ok(sig):
        return ERR
    return 1 - Phi((a - mu) / sig)


def normalinfo(mu, sig, xw):
    mu, sig, x = M(mu), M(sig), M(xw)
    if not _sig_ok(sig):
        return ERR
    z = (x - mu) / sig
    return {"z": z, "le": Phi(z), "ge": 1 - Phi(z), "f": phi_density(z) / sig}


def normalquantil(mu, sig, p):
    mu, sig, p = M(mu), M(sig), M(p)
    if not _sig_ok(sig) or not (0 < p < 1):
        return ERR
    return mu + sig * Phi_inv(p)


def normalsymm(mu, sig, p):
    mu, sig, p = M(mu), M(sig), M(p)
    if not _sig_ok(sig) or not (0 < p < 1):
        return ERR
    z = Phi_inv((1 + p) / 2)
    return {"z": z, "lo": mu - z * sig, "hi": mu + z * sig}


def normalgl(mu, sig, xw, p):
    args = [mu, sig, xw, p]
    unknown = [i for i, a in enumerate(args) if a == "x"]
    if len(unknown) != 1:
        return ERR
    v = [None if a == "x" else M(a) for a in args]
    m, s, x, pp = v
    if s is not None and s <= 0:
        return ERR
    if pp is not None and not (0 < pp < 1):
        return ERR
    u = unknown[0]
    if u == 3:
        pp = Phi((x - m) / s)
    elif u == 2:
        x = m + s * Phi_inv(pp)
    elif u == 0:
        m = x - s * Phi_inv(pp)
    else:
        z = Phi_inv(pp)
        if z == 0:
            return ERR          # p = 0.5: x1 = mu, sigma not determined
        s = (x - m) / z
        if s <= 0:
            return ERR
    return {"mu": m, "sig": s, "x1": x, "p": pp, "z": (x - m) / s}


def phi(z):
    return Phi(M(z))


def phiinvers(p):
    p = M(p)
    if not (0 < p < 1):
        return ERR
    return Phi_inv(p)


def zwert(xw, mu, sig):
    x, mu, sig = M(xw), M(mu), M(sig)
    if not _sig_ok(sig):
        return ERR
    return (x - mu) / sig


def sigmaumgebung(mu, sig):
    mu, sig = M(mu), M(sig)
    if not _sig_ok(sig):
        return ERR
    r = {}
    for k in (1, 2, 3):
        r["lo%d" % k] = mu - k * sig
        r["hi%d" % k] = mu + k * sig
        r["p%d" % k] = 2 * Phi(k) - 1          # P(-z<=Z<=z) = 2*Phi(z)-1
    return r


# ----------------------------------------------------------------------------- 19.9 intervals

def _alpha(ga):
    ga = M(ga)
    if not (0 < ga < 1):
        return None
    return ga if ga < mp.mpf("0.5") else 1 - ga


def streubereich(mu, sig, ga):
    mu, sig = M(mu), M(sig)
    al = _alpha(ga)
    if not _sig_ok(sig) or al is None:
        return ERR
    z = Phi_inv(1 - al / 2)
    h = z * sig
    return {"ga": 1 - al, "al": al, "z": z, "lo": mu - h, "hi": mu + h, "h": h}


def streubereichmw(mu, sig, n, ga):
    mu, sig = M(mu), M(sig)
    nq = Q(n)
    al = _alpha(ga)
    if not _sig_ok(sig) or al is None or not nq.is_integer or nq < 1:
        return ERR
    z = Phi_inv(1 - al / 2)
    h = z * sig / mp.sqrt(M(nq))
    return {"ga": 1 - al, "al": al, "z": z, "lo": mu - h, "hi": mu + h, "h": h}


def konfintervall(xq, sig, n, ga):
    return streubereichmw(xq, sig, n, ga)


def konfintervallt(xq, s, n, ga):
    xq, s = M(xq), M(s)
    nq = Q(n)
    al = _alpha(ga)
    if s <= 0 or al is None or not nq.is_integer or nq < 2:
        return ERR
    f = int(nq) - 1
    t = t_inv(1 - al / 2, f)
    h = t * s / mp.sqrt(M(nq))
    return {"ga": 1 - al, "al": al, "f": f, "t": t, "lo": xq - h, "hi": xq + h, "h": h}


def konfintliste(lst, ga):
    X = [Q(v) for v in lst]
    n = len(X)
    al = _alpha(ga)
    if n < 2 or al is None:
        return ERR
    mean = sum(X) / n
    s2 = sum((x - mean) ** 2 for x in X) / (n - 1)
    if s2 == 0:
        return ERR
    s = mp.sqrt(M(s2))
    t = t_inv(1 - al / 2, n - 1)
    h = t * s / mp.sqrt(n)
    mm = M(mean)
    return {"n": n, "mean": mean, "s": s, "ga": 1 - al, "al": al, "f": n - 1, "t": t,
            "lo": mm - h, "hi": mm + h, "h": h}


def stichprobenumf(sig, br, ga):
    sig, br = M(sig), M(br)
    al = _alpha(ga)
    if not _sig_ok(sig) or br <= 0 or al is None:
        return ERR
    z = Phi_inv(1 - al / 2)
    nr = (z * sig / br) ** 2
    return int(mp.ceil(nr)), nr


def tquantil(p, f):
    p = M(p)
    fq = Q(f)
    if not (0 < p < 1) or not fq.is_integer or fq < 1:
        return ERR
    return t_inv(p, int(fq))


# ----------------------------------------------------------------------------- vector generation

LABELS = {
    "additionssatz": [("pa", "P(A)"), ("pb", "P(B)"), ("pab", "P(A und B)"), ("pvb", "P(A oder B)")],
    "multiplsatz": [("pa", "P(A)"), ("pba", "P(B|A)"), ("pab", "P(A und B)")],
    "bayes": [("pna", "P(nicht A)"), ("pab", "P(A und B)"), ("pnab", "P(nicht A und B)"),
              ("pb", "P(B) totale W."), ("pagb", "P(A|B)"), ("pnagb", "P(nicht A|B)")],
    "erwartungswert": [("sum", "Summe P(X=xi)"), ("mu", "μ = E(X)"), ("var", "σ² = V(X)"), ("sd", "σ = √V(X)")],
    "binomialvert": [("eq", "P(X=k)"), ("le", "P(X≤k)"), ("lt", "P(X<k)"), ("ge", "P(X≥k)"), ("gt", "P(X>k)"),
                     ("mu", "μ = n·p"), ("var", "σ² = n·p·(1-p)"), ("sd", "σ")],
    "normalinfo": [("z", "z = (x1-μ)/σ"), ("le", "P(X≤x1)"), ("ge", "P(X≥x1)"), ("f", "Dichte f(x1)")],
    "normalsymm": [("z", "z"), ("lo", "untere Grenze"), ("hi", "obere Grenze")],
    "normalgl": [("mu", "μ"), ("sig", "σ"), ("x1", "x1"), ("p", "p = P(X≤x1)"), ("z", "z = (x1-μ)/σ")],
    "sigmaumgebung": [("lo1", "μ-σ"), ("hi1", "μ+σ"), ("p1", "P(μ-σ≤X≤μ+σ)"),
                      ("lo2", "μ-2σ"), ("hi2", "μ+2σ"), ("p2", "P(μ-2σ≤X≤μ+2σ)"),
                      ("lo3", "μ-3σ"), ("hi3", "μ+3σ"), ("p3", "P(μ-3σ≤X≤μ+3σ)")],
    "streubereich": [("ga", "γ = 1-α"), ("al", "α"), ("z", "z(1-α/2)"), ("lo", "untere Grenze"),
                     ("hi", "obere Grenze"), ("h", "halbe Breite")],
    "konfintervallt": [("ga", "γ = 1-α"), ("al", "α"), ("f", "f = n-1"), ("t", "t(1-α/2)"),
                       ("lo", "untere Grenze"), ("hi", "obere Grenze"), ("h", "halbe Breite")],
    "konfintliste": [("n", "n"), ("mean", "Mittelwert"), ("s", "Std.abw. s(n-1)"), ("ga", "γ = 1-α"), ("al", "α"),
                     ("f", "f = n-1"), ("t", "t(1-α/2)"), ("lo", "untere Grenze"), ("hi", "obere Grenze"),
                     ("h", "halbe Breite")],
}
LABELS["streubereichmw"] = LABELS["streubereich"]
LABELS["konfintervall"] = LABELS["streubereich"]

# functions whose values come from numeric distribution algorithms on the device
NUMERIC_FNS = {"binomialvert", "binomialbereich", "normalvert", "normalbis", "normalab", "normalinfo",
               "normalquantil", "normalsymm", "normalgl", "phi", "phiinvers", "sigmaumgebung", "streubereich",
               "streubereichmw", "konfintervall", "konfintervallt", "konfintliste", "tquantil"}


def _tol(fn, v):
    v = abs(_f(v))
    if fn in NUMERIC_FNS:
        if v < 1e-3:
            return "abs 1e-12"
        return "rel 1e-8"
    if v < 1e-12:
        return "abs 1e-12"
    return "rel 1e-9"


def _num(fn, v, label=None, col=None):
    c = {"value": _f(v), "tol": _tol(fn, v)}
    if label is not None:
        c = {"label": label, **c}
        if col is not None:
            c["col"] = col
    return c


def _split(a):
    a = a.strip()
    assert a.startswith("{") and a.endswith("}")
    return [t.strip() for t in a[1:-1].split(",")]


def compute(fn, args):
    g = globals()[fn]
    if fn in ("erwartungswert",):
        return g(_split(args[0]), _split(args[1]))
    if fn == "konfintliste":
        return g(_split(args[0]), args[1])
    return g(*args)


def make_vector(fn, args, src, call=None):
    call = call or "%s(%s)" % (fn, ",".join(args))
    try:
        R = compute(fn, args)
    except NonNumeric:
        R = ERR
    checks = []
    if R == ERR:
        checks.append({"startswith": "Fehler"})
    elif fn == "vierfeldertafel":
        checks += [{"label": "Ereignis", "string": "A"}, {"label": "Ereignis", "col": 3, "string": "nicht A"},
                   _num(fn, R["AB"], "B"), _num(fn, R["nAB"], "B", 3),
                   _num(fn, R["AnB"], "nicht B"), _num(fn, R["nAnB"], "nicht B", 3),
                   _num(fn, R["A"], "Summe"), _num(fn, R["nA"], "Summe", 3),
                   _num(fn, R["B"], "P(B)"), _num(fn, R["nB"], "P(nicht B)")]
        for key, lab in (("agb", "P(A|B)"), ("bga", "P(B|A)")):
            if R[key] is None:
                checks.append({"label": lab, "string": "nicht definiert"})
            else:
                checks.append(_num(fn, R[key], lab))
        checks.append({"label": "unabhängig", "bool": bool(R["indep"])})
    elif fn == "stichprobenumf":
        checks.append({"value": float(R[0]), "tol": "abs 0"})
    elif fn in ("binomialminn", "fakultaet", "binomialkoeff"):
        checks.append({"value": _f(R), "tol": "rel 1e-12" if fn != "binomialminn" else "abs 0"})
    elif isinstance(R, dict):
        for key, lab in LABELS[fn]:
            checks.append(_num(fn, R[key], lab))
    else:
        checks.append(_num(fn, R))
    return {"fn": fn, "call": call, "source": src, "checks": checks}


def specs():
    S = []
    rng = random.Random(20261202)

    def add(fn, args, src, call=None):
        S.append((fn, [str(a) for a in args], src, call))

    def tb(topic):
        return "Lehrbuch: " + topic

    # ---------------------------------------------------------------- fakultaet
    for n in (0, 1, 5, 10, 20):
        add("fakultaet", [n], tb("Fakultät"))
    add("fakultaet", [25], "verify: großes n (exakt 25! = 15511210043330985984000000)")
    add("fakultaet", ["6."], "verify: Dezimaleingabe 6. (ganzzahlig)")
    add("fakultaet", [-3], "verify: Fehlerfall n negativ")
    add("fakultaet", ["2.5"], "verify: Fehlerfall n nicht ganzzahlig")
    add("fakultaet", ["1/2"], "verify: Fehlerfall n Bruch")
    # ---------------------------------------------------------------- binomialkoeff
    for n, k in ((5, 2), (10, 0), (10, 10), (45, 6), (49, 6), (20, 10)):
        add("binomialkoeff", [n, k], tb("Binomialkoeffizient"))
    add("binomialkoeff", [0, 0], "verify: Randfall (0 über 0) = 1")
    add("binomialkoeff", [100, 50], "verify: großes n (100 über 50)")
    add("binomialkoeff", ["12.", "4."], "verify: Dezimaleingabe")
    add("binomialkoeff", [5, 7], "verify: Fehlerfall k > n (Voraussetzung k ≤ n)")
    add("binomialkoeff", [-5, 2], "verify: Fehlerfall n negativ")
    add("binomialkoeff", [10, "2.5"], "verify: Fehlerfall k nicht ganzzahlig")
    add("binomialkoeff", [6, -1], "verify: Fehlerfall k negativ")
    # ---------------------------------------------------------------- laplace
    add("laplace", [6, 36], tb("Laplace-Versuch") + ", Augensumme 7")
    add("laplace", [1, 8145060], tb("Laplace-Versuch") + ", Lotto 6 aus 45")
    add("laplace", [0, 6], "verify: unmögliches Ereignis P = 0")
    add("laplace", [6, 6], "verify: sicheres Ereignis P = 1")
    add("laplace", [3, 8], "verify: dreimal Münze, genau 2-mal Kopf (3 von 8)")
    add("laplace", ["4.", "52."], "verify: Dezimaleingabe (Ass aus 52 Karten)")
    add("laplace", [7, 6], "verify: Fehlerfall g > m")
    add("laplace", [1, 0], "verify: Fehlerfall m = 0")
    add("laplace", [-1, 6], "verify: Fehlerfall g negativ")
    add("laplace", ["2.5", 6], "verify: Fehlerfall g nicht ganzzahlig")
    # ---------------------------------------------------------------- additionssatz (every x position)
    add("additionssatz", ["0.4", "0.5", "0.2", "x"], tb("Additionssatz"))
    add("additionssatz", ["0.2", "0.3", "0", "x"], tb("Additionssatz, A und B unvereinbar"))
    add("additionssatz", ["0.4", "0.5", "x", "0.7"], "verify: x an Position 3 (P(A und B) gesucht)")
    add("additionssatz", ["x", "0.5", "0.2", "0.7"], "verify: x an Position 1 (P(A) gesucht)")
    add("additionssatz", ["0.4", "x", "0.2", "0.7"], "verify: x an Position 2 (P(B) gesucht)")
    add("additionssatz", ["1/3", "1/4", "1/12", "x"], "verify: exakte Brüche")
    add("additionssatz", ["30%", "50%", "x", "65%"], "verify: Prozenteingabe")
    add("additionssatz", ["0.6", "0.7", "x", "1"], "verify: Randfall P(A oder B) = 1")
    add("additionssatz", ["0.4", "0.5", "0.2", "0.7"], "verify: Fehlerfall kein x")
    add("additionssatz", ["x", "x", "0.2", "0.7"], "verify: Fehlerfall zwei x")
    add("additionssatz", ["0.4", "1.2", "0.2", "x"], "verify: Fehlerfall P(B) > 1")
    add("additionssatz", ["0.4", "0.5", "0.6", "x"], "verify: Fehlerfall P(A und B) > P(A)")
    add("additionssatz", ["0.8", "0.7", "0.1", "x"], "verify: Fehlerfall P(A oder B) > 1")
    add("additionssatz", ["0.4", "0.5", "x", "0.95"], "verify: Fehlerfall P(A und B) < 0")
    add("additionssatz", ["x", "0.5", "0.2", "0.3"], "verify: Fehlerfall P(A oder B) < P(B)")
    # ---------------------------------------------------------------- multiplsatz
    add("multiplsatz", ["0.4", "0.25", "x"], tb("Multiplikationssatz"))
    add("multiplsatz", ["5/8", "4/7", "x"], tb("Multiplikationssatz, Urne ohne Zurücklegen") + ", exakt 5/14")
    add("multiplsatz", ["0.4", "0.5", "x"], tb("unabhängige Ereignisse") + ", P(B|A) = P(B)")
    add("multiplsatz", ["x", "0.25", "0.1"], "verify: x an Position 1 (P(A) gesucht)")
    add("multiplsatz", ["0.4", "x", "0.1"], "verify: x an Position 2 (P(B|A) gesucht)")
    add("multiplsatz", ["0.625", "x", "5/14"], "verify: Urne rückwärts, P(B|A) = 4/7")
    add("multiplsatz", ["0", "0.3", "x"], "verify: Randfall P(A) = 0")
    add("multiplsatz", ["0.5", "x", "0.5"], "verify: Randfall P(B|A) = 1")
    add("multiplsatz", ["x", "0", "0"], "verify: Fehlerfall P(B|A)=0 und P(A und B)=0 (P(A) unbestimmt)")
    add("multiplsatz", ["x", "0", "0.1"], "verify: Fehlerfall P(B|A)=0, P(A und B)>0")
    add("multiplsatz", ["0", "x", "0"], "verify: Fehlerfall P(A)=0 (P(B|A) nicht definiert)")
    add("multiplsatz", ["0.2", "x", "0.3"], "verify: Fehlerfall P(A und B) > P(A)")
    add("multiplsatz", ["x", "0.2", "0.3"], "verify: Fehlerfall P(A und B) > P(B|A)")
    add("multiplsatz", ["0.4", "0.25", "0.1"], "verify: Fehlerfall kein x")
    add("multiplsatz", ["1.5", "0.25", "x"], "verify: Fehlerfall P(A) > 1")
    # ---------------------------------------------------------------- bedingtew
    add("bedingtew", ["0.12", "0.3"], tb("bedingte Wahrscheinlichkeit"))
    add("bedingtew", ["1/6", "1/2"], tb("bedingte Wahrscheinlichkeit, Würfel") + ", exakt")
    add("bedingtew", ["0.16666666666666666", "0.5"], tb("bedingte Wahrscheinlichkeit, Würfel") + ", dezimal")
    add("bedingtew", ["0", "0.3"], "verify: Randfall P(A und B) = 0")
    add("bedingtew", ["0.3", "0.3"], "verify: Randfall P(A|B) = 1")
    add("bedingtew", ["12%", "30%"], "verify: Prozenteingabe")
    add("bedingtew", ["0.1", "0"], "verify: Fehlerfall P(B) = 0")
    add("bedingtew", ["0.4", "0.3"], "verify: Fehlerfall P(A und B) > P(B)")
    add("bedingtew", ["-0.1", "0.3"], "verify: Fehlerfall negativ")
    add("bedingtew", ["0.1", "1.3"], "verify: Fehlerfall P(B) > 1")
    # ---------------------------------------------------------------- bayes
    add("bayes", ["0.01", "0.95", "0.02"], tb("Satz von Bayes"))
    add("bayes", ["0.3", "0.8", "0.1"], tb("Satz von Bayes"))
    add("bayes", ["0.5", "0.5", "0.5"], tb("Satz von Bayes"))
    add("bayes", ["1/3", "3/4", "1/5"], "verify: exakte Brüche")
    add("bayes", ["0", "0.9", "0.1"], "verify: Randfall P(A) = 0")
    add("bayes", ["1", "0.9", "0.1"], "verify: Randfall P(A) = 1")
    add("bayes", ["0.2", "0", "0.4"], "verify: Randfall P(B|A) = 0")
    add("bayes", ["0.001", "0.99", "0.05"], "verify: seltene Krankheit")
    add("bayes", ["0.4", "0", "0"], "verify: Fehlerfall P(B) = 0")
    add("bayes", ["1", "0", "0.5"], "verify: Fehlerfall P(B) = 0 (P(A)=1, P(B|A)=0)")
    add("bayes", ["1.1", "0.5", "0.5"], "verify: Fehlerfall P(A) > 1")
    add("bayes", ["0.5", "-0.2", "0.5"], "verify: Fehlerfall negativ")
    # ---------------------------------------------------------------- vierfeldertafel
    add("vierfeldertafel", ["0.4", "0.5", "0.12"], tb("Prüfung auf Unabhängigkeit") + ", nicht unabhängig")
    add("vierfeldertafel", ["0.4", "0.5", "0.2"], tb("unabhängige Ereignisse") + ", unabhängig")
    add("vierfeldertafel", ["1/3", "1/2", "1/6"], "verify: exakte Brüche, unabhängig")
    add("vierfeldertafel", ["0.0095", "0.0293", "0.0095"], "verify: Bayes-Beispiel (A Teilmenge von B)")
    add("vierfeldertafel", ["0.3", "0", "0"], "verify: Randfall P(B) = 0 (P(A|B) nicht definiert)")
    add("vierfeldertafel", ["0", "0.6", "0"], "verify: Randfall P(A) = 0 (P(B|A) nicht definiert)")
    add("vierfeldertafel", ["0.6", "0.7", "0.3"], "verify: Randfall P(nicht A und nicht B) = 0")
    add("vierfeldertafel", ["0.3", "0.2", "0"], "verify: unvereinbare Ereignisse")
    add("vierfeldertafel", ["0.4", "0.5", "0.45"], "verify: Fehlerfall P(A und B) > P(A)")
    add("vierfeldertafel", ["0.7", "0.8", "0.4"], "verify: Fehlerfall P(A oder B) > 1")
    add("vierfeldertafel", ["1.2", "0.5", "0.1"], "verify: Fehlerfall P(A) > 1")
    # ---------------------------------------------------------------- erwartungswert
    add("erwartungswert", ["{0,1,2,3}", "{0.1,0.3,0.4,0.2}"], tb("Erwartungswert, Varianz, Standardabweichung"))
    add("erwartungswert", ["{1,2,3,4,5,6}", "{1/6,1/6,1/6,1/6,1/6,1/6}"], tb("Erwartungswert, Varianz, Standardabweichung") + ", exakt")
    add("erwartungswert", ["{-2,0,5}", "{0.5,0.3,0.2}"], tb("Erwartungswert, Varianz, Standardabweichung"))
    add("erwartungswert", ["{0,1,2}", "{0.2,0.3,0.4}"], tb("Summe der Wahrscheinlichkeiten ungleich 1"))
    add("erwartungswert", ["{5}", "{1}"], "verify: Randfall ein Wert (σ = 0)")
    add("erwartungswert", ["{-10,100}", "{99/100,1/100}"], "verify: Gewinnspiel, negativer Erwartungswert")
    add("erwartungswert", ["{1000,2000.5,-3000}", "{25%,50%,25%}"], "verify: große Werte, Prozent")
    add("erwartungswert", ["{0,1,2}", "{0.25,0.5,0.25}"], "verify: Binomial n=2, p=0.5")
    add("erwartungswert", ["{1,2,3}", "{0.5,0.5}"], "verify: Fehlerfall Listen verschieden lang")
    add("erwartungswert", ["{1,2,3}", "{1.2,-0.1,-0.1}"], "verify: Fehlerfall p negativ (Summe 1)")
    add("erwartungswert", ["{1,2,3,4,5,6}", "{0.17,0.17,0.17,0.17,0.17,0.17}"], "verify: Fehlerfall gerundet 0.17 (Summe 1.02)")
    # ---------------------------------------------------------------- binomialvert
    for n, p, k in ((10, "0.3", 3), (20, "0.5", 10), (50, "0.02", 0), (8, "1/6", 2),
                    (5, "0", 0), (5, "1", 5), (12, "0.25", 12)):
        add("binomialvert", [n, p, k], tb("Binomialverteilung"))
    add("binomialvert", [5, "0", 2], "verify: p = 0, k > 0")
    add("binomialvert", [5, "1", 3], "verify: p = 1, k < n")
    add("binomialvert", [1, "0.7", 1], "verify: Randfall n = 1")
    add("binomialvert", [200, "0.05", 10], "verify: großes n")
    add("binomialvert", [10, "30%", 3], "verify: Prozenteingabe p = 30%")
    add("binomialvert", ["10.", "0.3", "3."], "verify: Dezimaleingabe n, k")
    add("binomialvert", [10, "0.3", 11], "verify: Fehlerfall k > n")
    add("binomialvert", [0, "0.3", 0], "verify: Fehlerfall n = 0")
    add("binomialvert", [10, "1.3", 3], "verify: Fehlerfall p > 1")
    add("binomialvert", [10, "0.3", "2.5"], "verify: Fehlerfall k nicht ganzzahlig")
    add("binomialvert", ["10.5", "0.3", 2], "verify: Fehlerfall n nicht ganzzahlig")
    add("binomialvert", [10, "0.3", -1], "verify: Fehlerfall k negativ")
    # ---------------------------------------------------------------- binomialbereich
    add("binomialbereich", [10, "0.3", 2, 5], tb("Binomialverteilung, Bereich"))
    add("binomialbereich", [10, "0.3", 1, 10], tb("Binomialverteilung, P(X ≥ 1)"))
    add("binomialbereich", [10, "0.3", 0, 10], "verify: ganzer Bereich = 1")
    add("binomialbereich", [10, "0.3", 3, 3], "verify: k1 = k2 (= P(X=3))")
    add("binomialbereich", [8, "1/6", 0, 2], "verify: exakt p = 1/6")
    add("binomialbereich", [5, "0", 0, 2], "verify: p = 0")
    add("binomialbereich", [5, "0", 1, 3], "verify: p = 0, Bereich ohne 0")
    add("binomialbereich", [5, "1", 5, 5], "verify: p = 1")
    add("binomialbereich", [5, "1", 0, 4], "verify: p = 1, Bereich ohne n")
    add("binomialbereich", [100, "0.5", 40, 60], "verify: großes n")
    add("binomialbereich", [10, "0.3", 5, 2], "verify: Fehlerfall k1 > k2")
    add("binomialbereich", [10, "0.3", 2, 11], "verify: Fehlerfall k2 > n")
    add("binomialbereich", [10, "-0.3", 2, 5], "verify: Fehlerfall p < 0")
    add("binomialbereich", [10, "0.3", "1.5", 5], "verify: Fehlerfall k1 nicht ganzzahlig")
    # ---------------------------------------------------------------- binomialminn
    add("binomialminn", ["0.3", "0.95"], tb("Binomialverteilung, kleinstes n"))
    add("binomialminn", ["0.5", "0.75"], "verify: exakte Grenze 1-0.5^2 = 0.75 (n = 2)")
    add("binomialminn", ["0.1", "0.271"], "verify: exakte Grenze 1-0.9^3 = 0.271 (n = 3)")
    add("binomialminn", ["0.2", "0.36"], "verify: exakte Grenze 1-0.8^2 = 0.36 (n = 2)")
    add("binomialminn", ["1/6", "0.9"], "verify: Würfel, mindestens eine Sechs mit 90 %")
    add("binomialminn", ["0.001", "0.99"], "verify: kleines p")
    add("binomialminn", ["0.9", "0.5"], "verify: n = 1")
    add("binomialminn", ["1", "0.99"], "verify: p = 1")
    add("binomialminn", ["0.00001234567", "0.95"], "verify: sehr kleines p mit vielen Ziffern")
    add("binomialminn", ["1/700000", "0.5"], "verify: sehr kleines p als Bruch")
    add("binomialminn", ["0", "0.95"], "verify: Fehlerfall p = 0")
    add("binomialminn", ["0.3", "1"], "verify: Fehlerfall Pmin = 1")
    add("binomialminn", ["0.3", "0"], "verify: Fehlerfall Pmin = 0")
    add("binomialminn", ["1.2", "0.9"], "verify: Fehlerfall p > 1")
    # ---------------------------------------------------------------- normal: normalvert / bis / ab / info
    for a, b in ((85, 115), (90, 120)):
        add("normalvert", [100, 15, a, b], tb("Normalverteilung, P(a ≤ X ≤ b)"))
    add("normalvert", [50, 5, 45, 52], tb("Normalverteilung, P(a ≤ X ≤ b)"))
    add("normalvert", ["3.2", "0.4", "3", "3.5"], "verify: Dezimaleingabe")
    add("normalvert", [0, 1, -1, 1], "verify: Standardnormal ±1 (0.683)")
    add("normalvert", [100, 15, 100, 100], "verify: Randfall a = b")
    add("normalvert", [-20, 4, -30, -25], "verify: negatives μ")
    add("normalvert", ["1/3", "1/2", "0", "1"], "verify: exakte Brüche")
    add("normalvert", [100, 15, 115, 85], "verify: Fehlerfall a > b")
    add("normalvert", [100, 0, 85, 115], "verify: Fehlerfall σ = 0")
    add("normalvert", [100, -15, 85, 115], "verify: Fehlerfall σ < 0")
    for m, s, x in ((100, 15, 115), (100, 15, 130), (50, 5, "42.5"), (0, 1, 0), ("3.2", "0.4", "3.5")):
        add("normalbis", [m, s, x], tb("Normalverteilung"))
        add("normalab", [m, s, x], tb("Normalverteilung"))
        add("normalinfo", [m, s, x], tb("Normalverteilung"))
    add("normalbis", [0, 1, -8], "verify: weit links (kleiner Wert)")
    add("normalbis", [1000, 50, 1200], "verify: großes μ")
    add("normalbis", [100, 0, 115], "verify: Fehlerfall σ = 0")
    add("normalab", [0, 1, 8], "verify: weit rechts (kleiner Wert)")
    add("normalab", [-5, "2.5", -10], "verify: negatives μ")
    add("normalab", [100, -1, 115], "verify: Fehlerfall σ < 0")
    add("normalinfo", [-5, "2.5", -10], "verify: negatives μ und x1")
    add("normalinfo", ["1/2", "1/4", "1"], "verify: exakte Brüche")
    add("normalinfo", [100, 0, 115], "verify: Fehlerfall σ = 0")
    # ---------------------------------------------------------------- normalquantil / normalsymm / phiinvers / phi / zwert
    add("normalquantil", [100, 15, "0.9"], tb("Normalverteilung, Umkehraufgabe"))
    add("normalquantil", [50, 5, "0.025"], tb("Normalverteilung, Umkehraufgabe"))
    add("normalquantil", [0, 1, "0.5"], "verify: Median = μ")
    add("normalquantil", [-3, "0.2", "1/4"], "verify: negatives μ, exakter Bruch")
    add("normalquantil", [500, 20, "0.999"], "verify: Rand p nahe 1")
    add("normalquantil", [100, 15, "0"], "verify: Fehlerfall p = 0")
    add("normalquantil", [100, 15, "1"], "verify: Fehlerfall p = 1")
    add("normalquantil", [100, 0, "0.5"], "verify: Fehlerfall σ = 0")
    for P in ("0.9", "0.95", "0.99"):
        add("normalsymm", [0, 1, P], tb("z-Werte"))
    add("normalsymm", [100, 15, "0.95"], tb("Zufallsstreubereich Einzelwert"))
    add("normalsymm", [100, 15, "0.6826894921370859"], "verify: P = 1σ-Wahrscheinlichkeit → z = 1")
    add("normalsymm", [-4, "0.5", "1/2"], "verify: negatives μ, P = 1/2")
    add("normalsymm", [100, 15, "1"], "verify: Fehlerfall P = 1")
    add("normalsymm", [100, 15, "0"], "verify: Fehlerfall P = 0")
    add("normalsymm", [100, -15, "0.9"], "verify: Fehlerfall σ < 0")
    for z in ("0", "1", "1.96", "1.5", "-1.5", "2.576"):
        add("phi", [z], tb("Standardnormalverteilung"))
    add("phi", ["-6"], "verify: weit links")
    add("phi", ["1/3"], "verify: exakter Bruch")
    add("phi", ["10"], "verify: weit rechts (≈ 1)")
    for p in ("0.95", "0.975", "0.995"):
        add("phiinvers", [p], tb("z-Werte") + ", 1-α/2")
    add("phiinvers", ["0.5"], "verify: Median z = 0")
    add("phiinvers", ["0.025"], "verify: negatives z")
    add("phiinvers", ["1/10"], "verify: exakter Bruch")
    add("phiinvers", ["0"], "verify: Fehlerfall p = 0")
    add("phiinvers", ["1"], "verify: Fehlerfall p = 1")
    add("phiinvers", ["1.5"], "verify: Fehlerfall p > 1")
    add("zwert", [115, 100, 15], tb("Normalverteilung") + ", z = 1")
    add("zwert", ["42.5", 50, 5], tb("Normalverteilung") + ", z = -1.5")
    add("zwert", ["3.5", "3.2", "0.4"], tb("Normalverteilung") + ", z = 0.75")
    add("zwert", [100, 100, 15], "verify: x = μ → z = 0")
    add("zwert", [-7, -4, "1/3"], "verify: negative Werte, Bruch")
    add("zwert", [115, 100, 0], "verify: Fehlerfall σ = 0")
    add("zwert", [115, 100, -15], "verify: Fehlerfall σ < 0")
    # ---------------------------------------------------------------- normalgl (every x position)
    add("normalgl", [100, "x", 110, "0.9"], tb("Normalverteilung, σ gesucht"))
    add("normalgl", [100, 15, "x", "0.9"], tb("Normalverteilung, Umkehraufgabe") + ", x1 gesucht")
    add("normalgl", [50, 5, "x", "0.025"], tb("Normalverteilung, Umkehraufgabe") + ", x1 gesucht")
    add("normalgl", [100, 15, 115, "x"], tb("Normalverteilung") + ", p gesucht")
    add("normalgl", ["x", 15, 115, "0.8413447460685429"], "verify: μ gesucht (→ 100)")
    add("normalgl", ["x", "0.4", "3", "0.1"], "verify: μ gesucht, p < 0.5")
    add("normalgl", [50, "x", 45, "0.2"], "verify: σ gesucht, p < 0.5, x1 < μ")
    add("normalgl", [-10, 2, -13, "x"], "verify: negatives μ, p gesucht")
    add("normalgl", [100, "x", 100, "0.5"], "verify: Fehlerfall p = 0.5, σ gesucht")
    add("normalgl", [100, "x", 90, "0.9"], "verify: Fehlerfall kein σ > 0 (x1 < μ, p > 0.5)")
    add("normalgl", [100, "x", 110, "1"], "verify: Fehlerfall p = 1")
    add("normalgl", [100, -15, "x", "0.9"], "verify: Fehlerfall σ < 0")
    add("normalgl", [100, 15, 110, "0.9"], "verify: Fehlerfall kein x")
    add("normalgl", ["x", "x", 110, "0.9"], "verify: Fehlerfall zwei x")
    # ---------------------------------------------------------------- sigmaumgebung
    add("sigmaumgebung", [100, 15], tb("σ-Umgebungen"))
    add("sigmaumgebung", [0, 1], "verify: Standardnormalverteilung (gedruckt 0.683 / 0.954 / 0.997)")
    add("sigmaumgebung", ["3.2", "0.4"], "verify: Dezimaleingabe")
    add("sigmaumgebung", [-50, "1/2"], "verify: negatives μ, Bruch")
    add("sigmaumgebung", [100, 0], "verify: Fehlerfall σ = 0")
    add("sigmaumgebung", [100, -2], "verify: Fehlerfall σ < 0")
    # ---------------------------------------------------------------- streubereich / streubereichmw
    add("streubereich", [100, 15, "0.95"], tb("Zufallsstreubereich Einzelwert"))
    add("streubereich", [500, 8, "0.99"], tb("Zufallsstreubereich Einzelwert"))
    add("streubereich", [20, "0.5", "0.9"], tb("Zufallsstreubereich Einzelwert"))
    add("streubereich", [100, 15, "0.05"], "verify: α statt γ eingegeben (0.05 → γ = 0.95)")
    add("streubereich", [100, 15, "95%"], "verify: Prozenteingabe")
    add("streubereich", [-3, "1/4", "0.5"], "verify: Grenze γ = 0.5, negatives μ")
    add("streubereich", [100, 15, "1"], "verify: Fehlerfall γ = 1")
    add("streubereich", [100, 15, "0"], "verify: Fehlerfall γ = 0")
    add("streubereich", [100, 0, "0.95"], "verify: Fehlerfall σ = 0")
    add("streubereichmw", [100, 15, 25, "0.95"], tb("Zufallsstreubereich Stichprobenmittelwert"))
    add("streubereichmw", [500, 8, 10, "0.99"], tb("Zufallsstreubereich Stichprobenmittelwert"))
    add("streubereichmw", [100, 15, 1, "0.95"], "verify: n = 1 (= Einzelwert)")
    add("streubereichmw", [100, 15, 25, "0.01"], "verify: α statt γ (0.01 → γ = 0.99)")
    add("streubereichmw", ["2.5", "0.3", 1000, "0.9"], "verify: großes n")
    add("streubereichmw", [100, 15, 0, "0.95"], "verify: Fehlerfall n = 0")
    add("streubereichmw", [100, 15, "2.5", "0.95"], "verify: Fehlerfall n nicht ganzzahlig")
    add("streubereichmw", [100, -15, 25, "0.95"], "verify: Fehlerfall σ < 0")
    add("streubereichmw", [100, 15, 25, "1.5"], "verify: Fehlerfall γ > 1")
    # ---------------------------------------------------------------- konfintervall / konfintervallt / konfintliste
    add("konfintervall", ["50.3", 2, 16, "0.95"], tb("Konfidenzintervall, σ bekannt"))
    add("konfintervall", ["50.3", 2, 16, "0.99"], tb("Konfidenzintervall, σ bekannt"))
    add("konfintervall", [1012, 25, 40, "0.9"], tb("Konfidenzintervall, σ bekannt"))
    add("konfintervall", ["50.3", 2, 16, "0.05"], "verify: α statt γ")
    add("konfintervall", [-12, "1/2", 9, "0.8"], "verify: negatives xquer, Bruch")
    add("konfintervall", ["50.3", 2, 1, "0.95"], "verify: Randfall n = 1")
    add("konfintervall", ["50.3", 0, 16, "0.95"], "verify: Fehlerfall σ = 0")
    add("konfintervall", ["50.3", 2, 0, "0.95"], "verify: Fehlerfall n = 0")
    add("konfintervall", ["50.3", 2, 16, "0"], "verify: Fehlerfall γ = 0")
    add("konfintervallt", ["50.3", 2, 16, "0.95"], tb("Konfidenzintervall, σ unbekannt"))
    add("konfintervallt", ["50.3", 2, 16, "0.99"], tb("Konfidenzintervall, σ unbekannt"))
    add("konfintervallt", ["7.42", "0.35", 5, "0.95"], tb("Konfidenzintervall, σ unbekannt"))
    add("konfintervallt", ["50.3", 2, 2, "0.95"], "verify: Randfall n = 2 (f = 1)")
    add("konfintervallt", ["50.3", 2, 16, "0.05"], "verify: α statt γ")
    add("konfintervallt", [-8, "3/2", 30, "0.9"], "verify: negatives xquer, Bruch")
    add("konfintervallt", ["50.3", 2, 1, "0.95"], "verify: Fehlerfall n = 1")
    add("konfintervallt", ["50.3", 0, 16, "0.95"], "verify: Fehlerfall s = 0")
    add("konfintervallt", ["50.3", 2, "7.5", "0.95"], "verify: Fehlerfall n nicht ganzzahlig")
    add("konfintervallt", ["50.3", 2, 16, "1"], "verify: Fehlerfall γ = 1")
    add("konfintliste", ["{10.2,9.8,10.5,10.1,9.9,10.4,10.0,10.3}", "0.95"], tb("Konfidenzintervall aus einer Liste"))
    add("konfintliste", ["{1,2,3,4,5}", "0.95"], "verify: exakte ganze Zahlen")
    add("konfintliste", ["{1,2,3,4,5}", "0.05"], "verify: α statt γ")
    add("konfintliste", ["{-3,4}", "0.9"], "verify: Randfall n = 2, negative Werte")
    add("konfintliste", ["{1/2,1/3,1/4,1/5}", "0.99"], "verify: exakte Brüche")
    add("konfintliste", ["{5,5,5}", "0.95"], "verify: Fehlerfall alle Werte gleich")
    add("konfintliste", ["{5}", "0.95"], "verify: Fehlerfall nur ein Wert")
    add("konfintliste", ["{1,2,3}", "1"], "verify: Fehlerfall γ = 1")
    # ---------------------------------------------------------------- stichprobenumf
    add("stichprobenumf", [2, "0.5", "0.95"], tb("nötiger Stichprobenumfang"))
    add("stichprobenumf", [2, "0.5", "0.05"], "verify: α statt γ")
    add("stichprobenumf", [15, 3, "0.99"], "verify: 99 %")
    add("stichprobenumf", [10, 20, "0.9"], "verify: Randfall n = 1")
    add("stichprobenumf", ["0.3", "0.01", "0.95"], "verify: großes n")
    add("stichprobenumf", [0, "0.5", "0.95"], "verify: Fehlerfall σ = 0")
    add("stichprobenumf", [2, 0, "0.95"], "verify: Fehlerfall b = 0")
    add("stichprobenumf", [2, "0.5", "1"], "verify: Fehlerfall γ = 1")
    # ---------------------------------------------------------------- tquantil
    for f, p in ((7, "0.975"), (15, "0.975"), (9, "0.95"), (24, "0.995"), (4, "0.975"), (29, "0.975")):
        add("tquantil", [p, f], tb("t-Quantil"))
    add("tquantil", ["0.5", 10], "verify: Median t = 0")
    add("tquantil", ["0.025", 11], "verify: negatives t (Rechner-Anzeige invt(0.025,11) = -2.20099)")
    add("tquantil", ["0.975", 1], "verify: f = 1 (Cauchy, 12.7062)")
    add("tquantil", ["0.975", 1000], "verify: großes f (≈ z)")
    add("tquantil", ["1/4", 3], "verify: exakter Bruch")
    add("tquantil", ["0", 10], "verify: Fehlerfall p = 0")
    add("tquantil", ["0.975", 0], "verify: Fehlerfall f = 0")
    add("tquantil", ["0.975", "1.5"], "verify: Fehlerfall f nicht ganzzahlig")

    # ---------------------------------------------------------------- random typical cases (fixed seed)
    for _ in range(3):
        n = rng.randint(2, 40)
        p = "%.2f" % rng.uniform(0.05, 0.95)
        k = rng.randint(0, n)
        add("binomialvert", [n, p, k], "verify: Zufallsfall (Seed 20261202)")
        k1 = rng.randint(0, n)
        k2 = rng.randint(k1, n)
        add("binomialbereich", [n, p, k1, k2], "verify: Zufallsfall (Seed 20261202)")
    for _ in range(3):
        mu = rng.randint(-50, 200)
        s = "%.1f" % rng.uniform(0.5, 30)
        a = "%.1f" % (mu + rng.uniform(-40, 0))
        b = "%.1f" % (mu + rng.uniform(0, 40))
        add("normalvert", [mu, s, a, b], "verify: Zufallsfall (Seed 20261202)")
        add("normalinfo", [mu, s, b], "verify: Zufallsfall (Seed 20261202)")
        add("normalgl", [mu, s, "x", "%.3f" % rng.uniform(0.01, 0.99)], "verify: Zufallsfall (Seed 20261202)")
    for _ in range(3):
        pa = "%.2f" % rng.uniform(0.05, 0.95)
        pb = "%.2f" % rng.uniform(0.05, 0.95)
        lo = max(0.0, float(pa) + float(pb) - 1)
        hi = min(float(pa), float(pb))
        pab = "%.3f" % rng.uniform(lo + 0.001, hi - 0.001)
        add("vierfeldertafel", [pa, pb, pab], "verify: Zufallsfall (Seed 20261202)")
        add("additionssatz", [pa, pb, pab, "x"], "verify: Zufallsfall (Seed 20261202)")
        add("bayes", [pa, "%.2f" % rng.uniform(0, 1), "%.2f" % rng.uniform(0.01, 1)], "verify: Zufallsfall (Seed 20261202)")
    for _ in range(2):
        n = rng.randint(3, 12)
        data = ["%.1f" % rng.uniform(5, 15) for _ in range(n)]
        add("konfintliste", ["{" + ",".join(data) + "}", "%.2f" % rng.choice([0.9, 0.95, 0.99])],
            "verify: Zufallsfall (Seed 20261202)")
    for _ in range(2):
        xs = sorted(rng.sample(range(-5, 20), 4))
        w = [rng.randint(1, 9) for _ in range(4)]
        tot = sum(w)
        add("erwartungswert", ["{" + ",".join(map(str, xs)) + "}", "{" + ",".join("%d/%d" % (v, tot) for v in w) + "}"],
            "verify: Zufallsfall (Seed 20261202), exakte Brüche")
    return S


def build():
    vecs = [make_vector(fn, args, src, call) for fn, args, src, call in specs()]
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vectors",
                       "p11_wahrscheinlichkeit.verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in vecs))
        fh.write("\n]\n")
    return vecs


# ----------------------------------------------------------------------------- cross-checks

def crosscheck():
    """Compare the reference with known textbook results and with scipy (independent algorithms)."""
    from scipy import stats

    def close(a, b, rel=1e-12, ab=1e-15):
        return abs(_f(a) - b) <= max(rel * abs(b), ab)

    assert fakultaet(20) == 2432902008176640000 and fakultaet(0) == 1
    assert binomialkoeff(45, 6) == 8145060 and binomialkoeff(49, 6) == 13983816
    assert close(laplace(1, 8145060), 1.2277380399898834e-07)
    b = bayes("0.01", "0.95", "0.02")
    assert close(b["pb"], 0.0293) and close(b["pagb"], 0.3242320819112628) and close(b["pnagb"], 0.6757679180887372)
    e = erwartungswert(["0", "1", "2", "3"], ["0.1", "0.3", "0.4", "0.2"])
    assert close(e["mu"], 1.7) and close(e["var"], 0.81) and close(e["sd"], 0.9)
    e = erwartungswert(["-2", "0", "5"], ["0.5", "0.3", "0.2"])
    # check V = E(X^2) - mu^2
    assert close(e["var"], 7)
    r = binomialvert(10, "0.3", 3)
    assert close(r["eq"], 0.266827932) and close(r["le"], 0.6496107184) and close(r["ge"], 0.6172172136)
    for n, p, k in ((10, 0.3, 3), (20, 0.5, 10), (8, 1 / 6, 2), (200, 0.05, 10)):
        r = binomialvert(n, repr(p), k)
        assert close(r["le"], stats.binom.cdf(k, n, p), 1e-10)
        assert close(r["gt"], stats.binom.sf(k, n, p), 1e-10)
    assert binomialminn("0.3", "0.95") == 9
    assert binomialminn("0.5", "0.75") == 2 and binomialminn("0.1", "0.271") == 3
    assert close(normalvert(100, 15, 85, 115), 0.6826894921370859)
    assert close(normalinfo(100, 15, 115)["f"], 0.016131381634609556)
    assert close(normalinfo("3.2", "0.4", "3.5")["f"], stats.norm.pdf(3.5, 3.2, 0.4), 1e-12)
    assert close(phiinvers("0.975"), 1.959963984540054)
    assert close(normalquantil(50, 5, "0.025"), 40.20018007729973, 1e-12)
    assert close(normalgl(100, "x", 110, "0.9")["sig"], 7.803041460723791, 1e-12)
    for f, p, t in ((7, 0.975, 2.3646242515927853), (15, 0.975, 2.1314495455597755), (9, 0.95, 1.8331129326562372),
                    (24, 0.995, 2.796939504774456), (4, 0.975, 2.7764451051977943), (29, 0.975, 2.0452296421327043),
                    (1, 0.975, 12.706204736174698)):
        assert close(tquantil(repr(p), f), t, 1e-12)
        assert close(tquantil(repr(p), f), stats.t.ppf(p, f), 1e-11)
    assert close(tquantil("0.025", 11), stats.t.ppf(0.025, 11), 1e-12)
    k = konfintliste(["10.2", "9.8", "10.5", "10.1", "9.9", "10.4", "10.0", "10.3"], "0.95")
    assert close(k["lo"], 9.945217532771588, 1e-12) and close(k["hi"], 10.354782467228413, 1e-12)
    n, nr = stichprobenumf(2, "0.5", "0.95")
    assert n == 62 and close(nr, 61.46334113110601, 1e-12)
    s = streubereichmw(500, 8, 10, "0.99")
    assert close(s["lo"], 493.4836100295842, 1e-12)
    su = sigmaumgebung(0, 1)
    assert round(_f(su["p1"]), 3) == 0.683 and round(_f(su["p2"]), 3) == 0.954 and round(_f(su["p3"]), 3) == 0.997


if __name__ == "__main__":
    crosscheck()
    v = build()
    from collections import Counter
    print(len(v), "vectors", dict(Counter(x["fn"] for x in v)))
