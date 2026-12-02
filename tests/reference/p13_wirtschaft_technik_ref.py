"""Independent reference implementation for package p13 (wirtschaft-technik).

Written from the textbook formulas of cost and price theory and of elementary mechanics (density,
force, work, power, uniform and accelerated motion, distance and velocity as integrals),
independently of p13_wirtschaft_technik_expected.py.  Symbolic work: sympy (exact rationals;
decimals of a call are converted to exact fractions); numbers: mpmath with 40 digits, converted
to float at the end.

Running this file runs self-checks (known textbook results, consistency facts of cost theory)
and writes tests/vectors/p13_wirtschaft_technik.verify.json (fixed random seed for the random cases).

Formulas (cost theory, x >= 0 is the quantity):
  F = K(0);  Kv(x) = K(x) - F;  K'(x);  Kq(x) = K(x)/x;  Kvq(x) = Kv(x)/x
  Betriebsoptimum x_opt: Kq'(x_opt) = 0, minimum of Kq;  langfristige PUG = Kq(x_opt)
  Betriebsminimum x_min: Kvq'(x_min) = 0, minimum of Kvq; kurzfristige PUG = Kvq(x_min)
      no interior minimum: unit costs increasing -> PUG = lim x->0+ (infimum, = K'(0) for Kvq;
      e.g. quadratic K), constant -> that constant, decreasing -> no PUG ("keine")
  Kostenkehre: K''(x) = 0 - the turn from degressive (K''<0) to progressive (K''>0) cost growth,
      i.e. an inflection point of K: a zero x > 0 at which K'' CHANGES SIGN (x = 0 is the border of
      the domain - K'' cannot change sign there; a double zero of K'' is no turn)
  Marktgleichgewicht pA(x) = pN(x) (x >= 0, price >= 0);  Hoechstpreis pN(0);  Saettigungsmenge pN(x) = 0
  E(x) = p*x bzw. pN(x)*x;  E'(x);  G(x) = E(x) - K(x);  G'(x)
  Gewinngrenzen G(xu) = G(xo) = 0, xu <= xo, Gewinnbereich [xu; xo]: xu = the zero where G changes
      from - to + (profit zone begins), xo = the zero where G changes from + to - (zone ends)
  gewinnmaximale Menge: maximum of G on x >= 0 (an interior maximum G'=0, G''<0; if producing nothing,
      G(0) = -F, is better than every interior maximum, the maximum is at x = 0)
  Cournot'scher Punkt C = (xC | pN(xC)) with G'(xC) = 0 (only for a price function pN(x))
Physics:  rho = m/V,  F = m*a,  W = F*s,  P = W/t,  v = s/t,  v = a*t + v0,
  v(t) = s'(t),  a(t) = v'(t) = s''(t);  s0 = s(0), v0 = v(0)  (s(t) = s0 + Int_0^t v, v(t) = v0 + Int_0^t a)
"""
import json
import os
import random
import re

import mpmath as mp
import sympy as sp

mp.mp.dps = 40

X, T, Q = sp.symbols("x t q")
ERR = "ERR"          # the function must answer with a "Fehler: ..." string


class Str:
    """Expected string (a table cell or the whole result), compared by its beginning."""

    def __init__(self, prefix):
        self.prefix = prefix

    def __repr__(self):
        return "Str(%r)" % self.prefix


# ============================================================================= helpers

_DEC = re.compile(r"(?<![\w.])(\d+\.\d*)")


def parse(text):
    """calculator argument text -> exact sympy expression ('x' alone stays the symbol x)."""
    s = _DEC.sub(lambda m: "Rational('%s')" % m.group(1), text).replace("^", "**")
    loc = {"x": X, "t": T, "q": Q, "ln": sp.log, "exp": sp.exp, "sqrt": sp.sqrt, "sin": sp.sin,
           "cos": sp.cos, "pi": sp.pi, "Rational": sp.Rational}
    return sp.sympify(s, locals=loc)


def N(e):
    """Real number of a constant sympy expression (40 digits)."""
    v = sp.N(e, 45)
    if not v.is_real:
        raise ValueError("not real: %r" % (e,))
    return mp.mpf(str(v))


def at(e, v, p):
    return N(e.subs(v, sp.Float(str(p), 45) if isinstance(p, mp.mpf) else p))


def _poly_roots(num, v):
    P = sp.Poly(num, v)
    out = []
    for r in set(P.real_roots()):
        out.append(N(r))
    return out


def _numeric_roots(f, v, lo, hi):
    """Sign changes of f on a log grid in (lo, hi], refined by bisection-type root finding."""
    g = sp.lambdify(v, f, "mpmath")
    pts = [lo + mp.mpf(10) ** (mp.mpf(k) / 200) - mp.mpf(10) ** -8 for k in range(-1600, int(200 * mp.log10(hi)) + 1)]
    pts = [p for p in pts if p > lo]
    roots = []
    prev_p, prev_v = None, None
    for p in pts:
        try:
            val = g(p)
            if isinstance(val, mp.mpc):
                if abs(val.imag) > mp.mpf(10) ** -30:
                    prev_p = prev_v = None
                    continue
                val = val.real
        except (ZeroDivisionError, ValueError):
            prev_p = prev_v = None
            continue
        if val == 0:
            roots.append(p)
        elif prev_v is not None and (prev_v < 0) != (val < 0):
            r = mp.findroot(g, (prev_p, p), solver="anderson")
            roots.append(r)
        prev_p, prev_v = p, val
    return roots


def real_zeros(f, v, lo=0, strict=False, hi=10 ** 7):
    """Real zeros of f in [lo, hi] (or (lo, hi] with strict), ascending, without duplicates."""
    f = sp.together(f)
    num, den = sp.fraction(f)
    num = sp.expand(num)
    if num == 0:
        raise ValueError("identically zero")
    if num.is_polynomial(v) and all(c.is_rational for c in sp.Poly(num, v).all_coeffs()):
        cand = _poly_roots(num, v)
    else:
        cand = _numeric_roots(f, v, mp.mpf(lo), mp.mpf(hi))
    out = []
    for r in sorted(cand):
        if r < lo or (strict and r == lo) or r > hi:
            continue
        if den.has(v) and abs(at(den, v, r)) < mp.mpf(10) ** -30:
            continue
        if out and abs(r - out[-1]) <= mp.mpf(10) ** -25 * max(1, abs(r)):
            continue
        out.append(r)
    return out


def sign_near(f, v, r, side):
    """Sign of f slightly right (side=+1) or left (side=-1) of r."""
    d = mp.mpf(10) ** -12 * max(1, abs(r))
    val = at(f, v, r + side * d)
    return 0 if val == 0 else (1 if val > 0 else -1)


def is_zero_expr(e):
    return sp.simplify(e) == 0


# ============================================================================= cost theory

def _fixkosten(K, v):
    F = sp.limit(K, v, 0)
    if F.has(sp.oo, -sp.oo, sp.zoo, sp.nan) or F.free_symbols:
        return None
    return F


def _unit_min(h, v, word):
    """Minimum of the unit-cost function h on x > 0 -> (x or Str, PUG or Str)."""
    h1 = sp.diff(h, v)
    if is_zero_expr(h1):
        return Str("keines"), N(h)
    h2 = sp.diff(h1, v)
    crit = real_zeros(h1, v, 0, strict=True)
    mins = [(r, at(h, v, r)) for r in crit if at(h2, v, r) > 0]
    if mins:
        return min(mins, key=lambda p: p[1])
    if not crit:
        s1 = at(h1, v, 1)
        if s1 > 0:
            lim = sp.limit(h, v, 0, "+")
            return Str("keines"), (N(lim) if lim.is_finite else Str("keine"))
        return Str("keines"), Str("keine")
    return Str("keines"), Str("keine")


def _kehren(K, v):
    """Kostenkehren: zeros x > 0 of K'' with a sign change of K''."""
    K2 = sp.diff(K, v, 2)
    if is_zero_expr(K2):
        return None
    out = []
    for r in real_zeros(K2, v, 0, strict=True):
        if sign_near(K2, v, r, -1) * sign_near(K2, v, r, 1) < 0:
            out.append(r)
    return out


def kostenanalyse(K, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    F = _fixkosten(K, v)
    if F is None:
        return ERR
    xo, po = _unit_min(sp.expand(K / v), v, "K/x")
    xm, pm = _unit_min(sp.expand((K - F) / v), v, "Kv/x")
    kk = _kehren(K, v)
    if kk is None or len(kk) == 0:
        kcell = Str("keine")
    elif len(kk) == 1:
        kcell = kk[0]
    else:
        kcell = Str("{")
    return {"Fixkosten F": F, "var. Kosten Kv": sp.expand(K - F), "Grenzkosten K'": sp.diff(K, v),
            "Stückkosten K/x": K / v, "var. Stückkosten": (K - F) / v,
            "Betriebsoptimum": xo, "PUG langfristig": po, "Betriebsminimum": xm, "PUG kurzfristig": pm,
            "Kostenkehre": kcell}


def betriebsoptimum(K, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    xo, po = _unit_min(sp.expand(K / v), v, "K/x")
    return {"Betriebsoptimum": xo, "PUG langfristig": po}


def betriebsminimum(K, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    F = _fixkosten(K, v)
    if F is None:
        return ERR
    xm, pm = _unit_min(sp.expand((K - F) / v), v, "Kv/x")
    return {"Betriebsminimum": xm, "PUG kurzfristig": pm}


def kostenkehre(K, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    kk = _kehren(K, v)
    if not kk:
        return Str("Keine Kostenkehre")
    return kk


def stueckkosten(K, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    return K / v


def grenzkosten(K, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    return sp.diff(K, v)


def erloes(p, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    E = p * v
    return {"Erlös E(x)": E, "Grenzerlös E'(x)": sp.diff(E, v)}


def gewinn(K, p, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    return p * v - K


def gewinnanalyse(K, p, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    G = sp.expand(p * v - K)
    if is_zero_expr(G):
        return ERR
    G1, G2 = sp.diff(G, v), sp.diff(G, v, 2)
    zs = real_zeros(G, v, 0)
    ups = [r for r in zs if sign_near(G, v, r, 1) > 0]                      # profit zone begins
    downs = [r for r in zs if r > 0 and sign_near(G, v, r, -1) > 0]         # profit zone ends
    touch = [r for r in zs if r > 0 and sign_near(G, v, r, -1) < 0 and sign_near(G, v, r, 1) < 0
             and abs(at(G1, v, r)) < mp.mpf(10) ** -20]
    xu = ups[0] if ups else None
    xo = downs[-1] if downs else None
    if xu is None and xo is None and touch:
        xu = xo = touch[0]
    xu = Str("keine") if xu is None else xu
    xo = Str("keine") if xo is None else xo
    # interior maxima
    maxima = []
    if not is_zero_expr(G1):
        for r in real_zeros(G1, v, 0, strict=True):
            if at(G2, v, r) < 0:
                maxima.append((r, at(G, v, r)))
    best = max(maxima, key=lambda m: m[1]) if maxima else None
    xm, gm = (best if best else (Str("keine"), Str("keiner")))
    G0 = N(G.subs(v, 0)) if best else None
    if best and G0 is not None and G0 > best[1]:
        xm, gm = mp.mpf(0), G0                                               # better: produce nothing
    if is_zero_expr(sp.diff(p, v)):
        xc, pc = Str("entfällt"), Str("entfällt")
    elif best:
        xc, pc = best[0], at(p, v, best[0])
    else:
        xc, pc = Str("keiner"), Str("keiner")
    return {"Gewinn G(x)": G, "Gewinngrenze xu": xu, "Gewinngrenze xo": xo, "gewinnmax. Menge": xm,
            "max. Gewinn": gm, "Cournot-Menge xC": xc, "Cournot-Preis pC": pc, "Grenzgewinn G'": G1}


def marktgleichgew(pa, pn, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    d = pa - pn
    if is_zero_expr(d):
        return ERR
    sols = [(r, at(pn, v, r)) for r in real_zeros(d, v, 0)]
    sols = [s for s in sols if s[1] >= 0]
    if not sols:
        return Str("Kein Marktgleichgewicht")
    if len(sols) > 1:
        return Str("Mehrere Marktgleichgewichte")
    return {"Gleichgew.-Menge": sols[0][0], "Gleichgew.-Preis": sols[0][1]}


def hoechstpreis(pn, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    h = sp.limit(pn, v, 0)
    if not h.is_finite:
        return ERR
    return h


def saettigung(pn, v):
    if not isinstance(v, sp.Symbol):
        return ERR
    if is_zero_expr(pn):
        return ERR
    zs = real_zeros(pn, v, 0, strict=True)
    if not zs:
        return Str("Keine Sättigungsmenge")
    return zs


# ============================================================================= physics (x-style)

def _one_unknown(*a):
    return [x is None for x in a].count(True) == 1


def dichte(rho, m, V):
    if not _one_unknown(rho, m, V):
        return ERR
    if any(q is not None and q <= 0 for q in (rho, m, V)):
        return ERR
    if rho is None:
        rho = m / V
    elif m is None:
        m = rho * V
    else:
        V = m / rho
    return {"ρ": rho, "m": m, "V": V}


def kraft(F, m, a):
    if not _one_unknown(F, m, a):
        return ERR
    if m is not None and m <= 0:
        return ERR
    if F is None:
        F = m * a
    elif m is None:
        if a == 0:
            return ERR
        m = F / a
        if m <= 0:
            return ERR
    else:
        a = F / m
    return {"F": F, "m": m, "a": a}


def arbeit(W, F, s):
    if not _one_unknown(W, F, s):
        return ERR
    if W is None:
        W = F * s
    elif F is None:
        if s == 0:
            return ERR
        F = W / s
    else:
        if F == 0:
            return ERR
        s = W / F
    return {"W": W, "F": F, "s": s}


def leistung(P, W, t):
    if not _one_unknown(P, W, t):
        return ERR
    if t is not None and t <= 0:
        return ERR
    if P is None:
        P = W / t
    elif W is None:
        W = P * t
    else:
        if P == 0:
            return ERR
        t = W / P
        if t <= 0:
            return ERR
    return {"P": P, "W": W, "t": t}


def geschwindigkeit(v, s, t):
    if not _one_unknown(v, s, t):
        return ERR
    if t is not None and t <= 0:
        return ERR
    if v is None:
        v = s / t
    elif s is None:
        s = v * t
    else:
        if v == 0:
            return ERR
        t = s / v
        if t <= 0:
            return ERR
    return {"v": v, "s": s, "t": t}


def beschleunigt(v, a, t, v0):
    if not _one_unknown(v, a, t, v0):
        return ERR
    if t is not None and t < 0:
        return ERR
    if v is None:
        v = a * t + v0
    elif a is None:
        if t == 0:
            return ERR
        a = (v - v0) / t
    elif t is None:
        if a == 0:
            return ERR
        t = (v - v0) / a
        if t < 0:
            return ERR
    else:
        v0 = v - a * t
    return {"v": v, "a": a, "t": t, "v0": v0}


# ============================================================================= motion (symbolic, radians)

def bewegung(s, tv):
    if not isinstance(tv, sp.Symbol):
        return ERR
    return {"s(t)": s, "v(t) = s'(t)": sp.diff(s, tv), "a(t) = s''(t)": sp.diff(s, tv, 2)}


def _from_zero(f, tv, c0):
    """c0 + Int_0^t f (antiderivative F - F(0+)); None if F has no finite value at t = 0."""
    F = sp.integrate(f, tv)
    F0 = sp.limit(F, tv, 0, "+")
    if not F0.is_finite:
        return None
    return F - F0 + c0


def bewegungausv(vf, tv, s0):
    if not isinstance(tv, sp.Symbol):
        return ERR
    s = _from_zero(vf, tv, s0)
    if s is None:
        return ERR
    return {"s(t)": s, "v(t)": vf, "a(t) = v'(t)": sp.diff(vf, tv)}


def bewegungausa(af, tv, v0, s0):
    if not isinstance(tv, sp.Symbol):
        return ERR
    vf = _from_zero(af, tv, v0)
    if vf is None:
        return ERR
    s = _from_zero(vf, tv, s0)
    if s is None:
        return ERR
    return {"s(t)": s, "v(t)": vf, "a(t)": af}


SYMBOLIC = {"kostenanalyse", "betriebsoptimum", "betriebsminimum", "kostenkehre", "stueckkosten",
            "grenzkosten", "erloes", "gewinn", "gewinnanalyse", "marktgleichgew", "hoechstpreis",
            "saettigung", "bewegung", "bewegungausv", "bewegungausa"}
REF = {f.__name__: f for f in (kostenanalyse, betriebsoptimum, betriebsminimum, kostenkehre, stueckkosten,
                               grenzkosten, erloes, gewinn, gewinnanalyse, marktgleichgew, hoechstpreis,
                               saettigung, dichte, kraft, arbeit, leistung, geschwindigkeit, beschleunigt,
                               bewegung, bewegungausv, bewegungausa)}


# ============================================================================= vector generation

def split_args(text):
    depth, cur, out = 0, "", []
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    return out


def ctext(e):
    """sympy expression -> calculator entry-line text (prefix minus allowed in vector expressions)."""
    s = sp.sstr(e)
    s = s.replace("**", "^").replace("log(", "ln(")
    if re.search(r"\bE\b|\bI\b|oo", s):
        raise ValueError(s)
    return s


def _tol(v, rel="1e-9"):
    if abs(v) < mp.mpf("1e-7"):
        return "abs 1e-10"
    return "rel " + rel


def check_of(label, v, atp, rel):
    c = {} if label is None else {"label": label}
    if isinstance(v, Str):
        c["startswith"] = v.prefix
    elif isinstance(v, mp.mpf):
        c.update({"value": float(v), "tol": _tol(v, rel)})
    elif isinstance(v, sp.Basic) and not v.free_symbols:
        n = N(v)
        c.update({"value": float(n), "tol": _tol(n, rel)})
    elif isinstance(v, sp.Basic):
        c.update({"equals": ctext(v), "at": atp})
    else:
        raise TypeError((label, v))
    return c


def make(fn, call, source, at_points=None, rel="1e-9", only=None, result=None):
    """call = complete calculator call text; the arguments are parsed and fed to the reference
    (or `result` is used for wrapped calls such as 'x:=5:fn(...)')."""
    if result is None:
        inner = call[len(fn) + 1:-1]
        args = [parse(a) for a in split_args(inner)]
        if fn not in SYMBOLIC:
            args = [None if a == X else N(a) for a in args]
        result = REF[fn](*args)
    at_points = at_points or [{"x": 3.7}]
    checks = []
    if result == ERR:
        checks = [{"startswith": "Fehler"}]
    elif isinstance(result, Str):
        checks = [{"startswith": result.prefix}]
    elif isinstance(result, dict):
        for lab, v in result.items():
            if only is not None and lab not in only:
                continue
            if isinstance(v, sp.Basic) and v.free_symbols:
                for p in at_points:
                    checks.append(check_of(lab, v, p, rel))
            else:
                checks.append(check_of(lab, v, None, rel))
    elif isinstance(result, list):
        checks = [{"list": [float(r) for r in result], "tol": "rel " + rel if all(abs(r) > 1e-7 for r in result)
                   else "abs 1e-10"}]
    elif isinstance(result, sp.Basic) and result.free_symbols:
        checks = [check_of(None, result, p, rel) for p in at_points]
    else:
        checks = [check_of(None, result if not isinstance(result, sp.Basic) else N(result), None, rel)]
    return {"fn": fn, "call": call, "source": "verify: " + source, "checks": checks}


def fmt(v, digits=14):
    v = mp.mpf(v)
    if v == 0:
        return "0"
    s = mp.nstr(v, digits, strip_zeros=True, min_fixed=-mp.inf, max_fixed=mp.inf)
    if "e" in s:
        raise ValueError(s)
    return s


def xvariants(fn, base, source, rel="1e-9"):
    """base: argument texts with exactly one 'x' (the forward unknown). One vector per x-position."""
    vals = [None if a == "x" else N(parse(a)) for a in base]
    full = REF[fn](*vals)
    assert full != ERR, (fn, base)
    keys = list(full.keys())
    txt = [fmt(full[k]) if a == "x" else a for a, k in zip(base, keys)]
    out = []
    for i in range(len(base)):
        a = list(txt)
        a[i] = "x"
        out.append(make(fn, "%s(%s)" % (fn, ",".join(a)), "%s (x an Position %d)" % (source, i + 1), rel=rel))
    return out


K1 = "x^3-12*x^2+60*x+98"
K3 = "x^2/2+20*x+450"
K4 = "0.01*x^3-0.9*x^2+40*x+1500"
KLIN = "12*x+3000"
KSQ = "100+20*sqrt(x)+x^2"
KQ2 = "x^4/12-x^3+4*x^2+20*x+100"          # K'' = (x-2)(x-4): two Kostenkehren


def specs():
    rnd = random.Random(1313)
    V = []
    PX = [{"x": 3.7}, {"x": 5}]
    # ---------------------------------------------------------------- kostenanalyse
    V.append(make("kostenanalyse", "kostenanalyse(%s,x)" % K1, "Lehrbuch: Gesamtbeispiel, Kostenwerte bei x=5", PX))
    V.append(make("kostenanalyse", "kostenanalyse(%s,x)" % K3, "Lehrbuch: quadratisches K: kein inneres Betriebsminimum, kurzfr. PUG 20"))
    V.append(make("kostenanalyse", "kostenanalyse(%s,x)" % K4, "Lehrbuch: Dezimalkoeffizienten"))
    V.append(make("kostenanalyse", "kostenanalyse(x^3/100-9*x^2/10+40*x+1500,x)", "Lehrbuch: exakt eingegeben"))
    V.append(make("kostenanalyse", "kostenanalyse(%s,x)" % KLIN, "Lehrbuch: lineares K"))
    V.append(make("kostenanalyse", "kostenanalyse(%s,x)" % KSQ, "nicht-polynomiale Kostenfunktion (Wurzel)", [{"x": 3.7}]))
    V.append(make("kostenanalyse", "kostenanalyse(%s,x)" % KQ2, "zwei Kostenkehren (K'' = (x-2)(x-4))"))
    V.append(make("kostenanalyse", "kostenanalyse(q^3-12*q^2+60*q+98,q)", "Lehrbuch: mit Mengenvariable q",
                  [{"q": 3.7}]))
    V.append(make("kostenanalyse", "kostenanalyse(x^3-12*x^2+60*x,x)", "edge: Fixkosten 0 (K/x = Kv/x)"))
    V.append(make("kostenanalyse", "kostenanalyse(1/x+x,x)", "edge: K(0) nicht definiert"))
    V.append(make("kostenanalyse", "x:=5:kostenanalyse(x^3+98,x)", "edge: Variable mit gespeichertem Wert", result=ERR))
    # ---------------------------------------------------------------- betriebsoptimum
    V.append(make("betriebsoptimum", "betriebsoptimum(%s,x)" % K1, "Lehrbuch: xopt 7, langfr. PUG 39"))
    V.append(make("betriebsoptimum", "betriebsoptimum(%s,x)" % K3, "Lehrbuch: xopt 30, PUG 50"))
    V.append(make("betriebsoptimum", "betriebsoptimum(%s,x)" % K4, "Lehrbuch"))
    V.append(make("betriebsoptimum", "betriebsoptimum(%s,x)" % KLIN, "edge: lineares K, K/x fällt (kein Optimum)"))
    V.append(make("betriebsoptimum", "betriebsoptimum(500+10*x+exp(0.05*x),x)", "nicht-polynomiales K (exp)"))
    V.append(make("betriebsoptimum", "betriebsoptimum(2*10^6+500*x+0.002*x^2,x)",
                  "große Werte: xopt = sqrt(F/a) = 31622.78, PUG = 500+2*sqrt(F*a)"))
    V.append(make("betriebsoptimum", "betriebsoptimum(x^2+5*x,x)", "edge: F = 0, K/x steigt (PUG = Grenzwert 5)"))
    V.append(make("betriebsoptimum", "betriebsoptimum(12*x,x)", "edge: K/x konstant 12"))
    V.append(make("betriebsoptimum", "betriebsoptimum(%s,5)" % K1, "edge: Zahl statt Variable"))
    # ---------------------------------------------------------------- betriebsminimum
    V.append(make("betriebsminimum", "betriebsminimum(%s,x)" % K1, "Lehrbuch: xmin 6, kurzfr. PUG 24"))
    V.append(make("betriebsminimum", "betriebsminimum(%s,x)" % K3, "Lehrbuch: kein inneres Minimum, kurzfr. PUG 20"))
    V.append(make("betriebsminimum", "betriebsminimum(%s,x)" % K4, "Lehrbuch: xmin 45, PUG 19.75"))
    V.append(make("betriebsminimum", "betriebsminimum(%s,x)" % KLIN, "edge: lineares K, Kv/x konstant 12"))
    V.append(make("betriebsminimum", "betriebsminimum(%s,x)" % KSQ, "nicht-polynomiales K (Wurzel): xmin = 10^(2/3)"))
    V.append(make("betriebsminimum", "betriebsminimum(100+20*sqrt(x),x)", "edge: Kv/x fällt überall (keine PUG)"))
    V.append(make("betriebsminimum", "betriebsminimum(ln(x)+x,x)", "edge: K(0) nicht definiert"))
    V.append(make("betriebsminimum", "x:=2:betriebsminimum(x^3+98,x)", "edge: Variable mit gespeichertem Wert", result=ERR))
    # ---------------------------------------------------------------- kostenkehre
    V.append(make("kostenkehre", "kostenkehre(%s,x)" % K1, "Lehrbuch: Kostenkehre 4"))
    V.append(make("kostenkehre", "kostenkehre(%s,x)" % K4, "Lehrbuch: Kostenkehre 30"))
    V.append(make("kostenkehre", "kostenkehre(x^3/100-9*x^2/10+40*x+1500,x)", "Lehrbuch: exakt eingegeben"))
    V.append(make("kostenkehre", "kostenkehre(%s,x)" % K3, "Lehrbuch: keine Kostenkehre (progressiv)"))
    V.append(make("kostenkehre", "kostenkehre(%s,x)" % KLIN, "edge: lineares K"))
    V.append(make("kostenkehre", "kostenkehre(%s,x)" % KQ2, "zwei Kostenkehren 2 und 4"))
    V.append(make("kostenkehre", "kostenkehre(%s,x)" % KSQ, "nicht-polynomiales K: x = 2.5^(2/3)"))
    V.append(make("kostenkehre", "kostenkehre(0.5*x^3+20*x+100,x)",
                  "edge: K''(0) = 0 am Rand, K'' > 0 für x > 0 - durchgehend progressiv, keine Kehre"))
    V.append(make("kostenkehre", "kostenkehre(x^4/12-x^3+4.5*x^2+10*x+50,x)",
                  "edge: K'' = (x-3)^2 Doppelnullstelle ohne Vorzeichenwechsel - keine Kehre"))
    V.append(make("kostenkehre", "kostenkehre(%s,7)" % K1, "edge: Zahl statt Variable"))
    # ---------------------------------------------------------------- stueckkosten / grenzkosten
    V.append(make("stueckkosten", "stueckkosten(%s,x)" % K1, "Lehrbuch: x=5: 44.6", PX))
    V.append(make("stueckkosten", "stueckkosten(%s,x)" % K3, "Lehrbuch"))
    V.append(make("stueckkosten", "stueckkosten(%s,x)" % K4, "Lehrbuch: Dezimalen"))
    V.append(make("stueckkosten", "stueckkosten(%s,x)" % KLIN, "lineares K"))
    V.append(make("stueckkosten", "stueckkosten(q^2+5*q+10,q)", "andere Mengenvariable q", [{"q": 2.5}]))
    V.append(make("stueckkosten", "x:=5:stueckkosten(x^2,x)", "edge: Variable mit Wert", result=ERR))
    V.append(make("grenzkosten", "grenzkosten(%s,x)" % K1, "Lehrbuch: K'(5) = 15", PX))
    V.append(make("grenzkosten", "grenzkosten(%s,x)" % K3, "Lehrbuch"))
    V.append(make("grenzkosten", "grenzkosten(%s,x)" % K4, "Lehrbuch: Dezimalen"))
    V.append(make("grenzkosten", "grenzkosten(%s,x)" % KLIN, "lineares K: K' = 12"))
    V.append(make("grenzkosten", "grenzkosten(%s,x)" % KSQ, "Wurzel-Kosten"))
    V.append(make("grenzkosten", "grenzkosten(x^2,3)", "edge: Zahl statt Variable"))
    # ---------------------------------------------------------------- erloes / gewinn
    V.append(make("erloes", "erloes(120-6*x,x)", "Lehrbuch: x=5: E=450, E'=60", PX))
    V.append(make("erloes", "erloes(75,x)", "Lehrbuch: fester Preis"))
    V.append(make("erloes", "erloes(150-0.5*x,x)", "Lehrbuch: Dezimalen"))
    V.append(make("erloes", "erloes(200/(x+2),x)", "nicht-lineare Preisfunktion"))
    V.append(make("erloes", "erloes(-3,x)", "edge: negativer Preis (formal)"))
    V.append(make("erloes", "erloes(120-6*x,4)", "edge: Zahl statt Variable"))
    V.append(make("gewinn", "gewinn(%s,120-6*x,x)" % K1, "Lehrbuch: G(5)=227", PX))
    V.append(make("gewinn", "gewinn(%s,75,x)" % K1, "Lehrbuch"))
    V.append(make("gewinn", "gewinn(%s,60,x)" % K3, "Lehrbuch"))
    V.append(make("gewinn", "gewinn(%s,150-0.5*x,x)" % K4, "Lehrbuch"))
    V.append(make("gewinn", "gewinn(%s,20,x)" % KLIN, "Lehrbuch: G = 8x-3000"))
    V.append(make("gewinn", "x:=1:gewinn(x^2,5,x)", "edge: Variable mit Wert", result=ERR))
    # ---------------------------------------------------------------- gewinnanalyse
    V.append(make("gewinnanalyse", "gewinnanalyse(%s,120-6*x,x)" % K1, "Lehrbuch: Monopol, Cournot"))
    V.append(make("gewinnanalyse", "gewinnanalyse(%s,75,x)" % K1, "Lehrbuch: fester Preis"))
    V.append(make("gewinnanalyse", "gewinnanalyse(%s,60,x)" % K3, "Lehrbuch"))
    V.append(make("gewinnanalyse", "gewinnanalyse(%s,150-0.5*x,x)" % K4, "Lehrbuch: Dezimalen"))
    V.append(make("gewinnanalyse", "gewinnanalyse(%s,20,x)" % KLIN, "Lehrbuch: nur xu = 375"))
    V.append(make("gewinnanalyse", "gewinnanalyse(%s,120-6*x,x)" % KLIN, "Monopol ohne Gewinnzone: Verlustminimum 9, pC 66"))
    V.append(make("gewinnanalyse", "gewinnanalyse(%s,30,x)" % K1,
                  "Preis 30 zwischen kurzfr. (24) und langfr. PUG (39): Verlustminimum innen (G > G(0) = -98)"))
    V.append(make("gewinnanalyse", "gewinnanalyse(x^3-12*x^2+60*x,50,x)",
                  "edge: F = 0, p < K'(0): G < 0 auf (0; 0.901) - Gewinnzone [6-sqrt(26); 6+sqrt(26)], nicht [0; ...]"))
    V.append(make("gewinnanalyse", "gewinnanalyse(%s,20,x)" % K1,
                  "edge: Preis 20 unter kurzfr. PUG 24: Produktion 0 (G(0) = -98) ist besser als das innere lokale Maximum (-121.3)"))
    V.append(make("gewinnanalyse", "gewinnanalyse(20*x,20,x)", "edge: G = 0 für alle x"))
    V.append(make("gewinnanalyse", "x:=3:gewinnanalyse(x^2,20,x)", "edge: Variable mit Wert", result=ERR))
    # ---------------------------------------------------------------- marktgleichgew
    V.append(make("marktgleichgew", "marktgleichgew(2*x+40,120-6*x,x)", "Lehrbuch: x = 10, p = 60"))
    V.append(make("marktgleichgew", "marktgleichgew(0.25*x+30,150-0.5*x,x)", "Lehrbuch: x = 160, p = 70"))
    V.append(make("marktgleichgew", "marktgleichgew(x/4+30,150-x/2,x)", "Lehrbuch: exakt eingegeben"))
    V.append(make("marktgleichgew", "marktgleichgew(10+x,100-x^2,x)", "quadratische Nachfrage: x = 9, p = 19"))
    V.append(make("marktgleichgew", "marktgleichgew(130+x,120-6*x,x)", "edge: Schnittpunkt bei x < 0"))
    V.append(make("marktgleichgew", "marktgleichgew(x-50,10-x,x)", "edge: Schnittpunkt mit negativem Preis"))
    V.append(make("marktgleichgew", "marktgleichgew(x^2-8*x+30,30-x,x)", "edge: zwei Gleichgewichte (x = 0 und 7)"))
    V.append(make("marktgleichgew", "marktgleichgew(120-6*x,120-6*x,x)", "edge: pA = pN"))
    V.append(make("marktgleichgew", "marktgleichgew(2*x+40,120-6*x,2)", "edge: Zahl statt Variable"))
    # ---------------------------------------------------------------- hoechstpreis
    V.append(make("hoechstpreis", "hoechstpreis(120-6*x,x)", "Lehrbuch: 120"))
    V.append(make("hoechstpreis", "hoechstpreis(150-0.5*x,x)", "Lehrbuch: 150"))
    V.append(make("hoechstpreis", "hoechstpreis(100-x^2,x)", "quadratische Nachfrage"))
    V.append(make("hoechstpreis", "hoechstpreis(100*exp(-0.1*x),x)", "exponentielle Nachfrage"))
    V.append(make("hoechstpreis", "hoechstpreis(200/(x+2),x)", "gebrochene Nachfrage"))
    V.append(make("hoechstpreis", "hoechstpreis(1/x,x)", "edge: pN(0) nicht definiert"))
    V.append(make("hoechstpreis", "hoechstpreis(120-6*x,0)", "edge: Zahl statt Variable"))
    # ---------------------------------------------------------------- saettigung
    V.append(make("saettigung", "saettigung(120-6*x,x)", "Lehrbuch: 20"))
    V.append(make("saettigung", "saettigung(150-0.5*x,x)", "Lehrbuch: 300"))
    V.append(make("saettigung", "saettigung(100-x^2,x)", "quadratisch: nur x = 10 > 0"))
    V.append(make("saettigung", "saettigung(100-4*sqrt(x),x)", "Wurzel: x = 625"))
    V.append(make("saettigung", "saettigung(x^2-30*x+200,x)", "zwei Nullstellen 10, 20 (sortiert)"))
    V.append(make("saettigung", "saettigung(100/(x+1),x)", "edge: keine Nullstelle"))
    V.append(make("saettigung", "saettigung(0,x)", "edge: pN = 0"))
    V.append(make("saettigung", "saettigung(120-6*x,1)", "edge: Zahl statt Variable"))
    # ---------------------------------------------------------------- physics x-style
    V += xvariants("dichte", ["x", "540", "200"], "Lehrbuch: Aluminium 2.7")
    V.append(make("dichte", "dichte(7.85,x,120)", "Lehrbuch: m = 942"))
    V.append(make("dichte", "dichte(0.8,1000,x)", "Lehrbuch: V = 1250"))
    V.append(make("dichte", "dichte(x,1,3)", "exakte Eingabe: 1/3"))
    V.append(make("dichte", "dichte(x,5.97*10^24,1.08321*10^21)", "große Werte (Erde)"))
    V.append(make("dichte", "dichte(x,540,0)", "edge: V = 0"))
    V.append(make("dichte", "dichte(x,-540,200)", "edge: negative Masse"))
    V.append(make("dichte", "dichte(0,540,x)", "edge: Dichte 0"))
    V.append(make("dichte", "dichte(x,x,200)", "edge: zwei Unbekannte"))
    V.append(make("dichte", "dichte(2.7,540,200)", "edge: keine Unbekannte"))
    V.append(make("dichte", "x:=5:dichte(x,540,200)", "edge: x hat einen Wert", result=ERR))
    V += xvariants("kraft", ["x", "1200", "2.5"], "Lehrbuch: 3000 N")
    V += xvariants("kraft", ["x", "75", "9.81"], "Lehrbuch: F = 735.75")
    V += xvariants("kraft", ["x", "1000", "-3"], "Bremskraft (a < 0)")
    V.append(make("kraft", "kraft(0,1200,x)", "F = 0 -> a = 0"))
    V.append(make("kraft", "kraft(3000,x,0)", "edge: a = 0 bei gesuchtem m"))
    V.append(make("kraft", "kraft(x,0,5)", "edge: m = 0"))
    V.append(make("kraft", "kraft(-3000,x,2.5)", "edge: m wäre negativ"))
    V.append(make("kraft", "kraft(x,x,2)", "edge: zwei Unbekannte"))
    V += xvariants("arbeit", ["x", "3000", "40"], "Lehrbuch: 120000 J")
    V += xvariants("arbeit", ["x", "735.75", "12"], "Lehrbuch: W = 8829")
    V.append(make("arbeit", "arbeit(x,-50,10)", "negative Arbeit (Kraft gegen den Weg)"))
    V.append(make("arbeit", "arbeit(x,2/3,9)", "exakte Eingabe: 6"))
    V.append(make("arbeit", "arbeit(120000,x,0)", "edge: s = 0"))
    V.append(make("arbeit", "arbeit(120000,0,x)", "edge: F = 0"))
    V.append(make("arbeit", "arbeit(1,2,3)", "edge: keine Unbekannte"))
    V += xvariants("leistung", ["x", "120000", "8"], "Lehrbuch: 15000 W")
    V += xvariants("leistung", ["x", "8829", "20"], "Lehrbuch: P = 441.45")
    V.append(make("leistung", "leistung(x,10^9,3600)", "große Werte (GJ in 1 h)"))
    V.append(make("leistung", "leistung(x,120000,0)", "edge: t = 0"))
    V.append(make("leistung", "leistung(x,120000,-8)", "edge: t negativ"))
    V.append(make("leistung", "leistung(0,120000,x)", "edge: P = 0 bei gesuchtem t"))
    V.append(make("leistung", "leistung(15000,-120000,x)", "edge: t wäre negativ"))
    V.append(make("leistung", "leistung(x,x,8)", "edge: zwei Unbekannte"))
    V += xvariants("geschwindigkeit", ["x", "150", "12"], "Lehrbuch: 12.5 m/s")
    V.append(make("geschwindigkeit", "geschwindigkeit(100,5,x)", "Lehrbuch: Autobahn: 5 km bei 100 km/h = 0.05 h = 3 min"))
    V.append(make("geschwindigkeit", "geschwindigkeit(100,120,x)", "Lehrbuch: Autobahn: 120 km bei 100 km/h = 1.2 h"))
    V.append(make("geschwindigkeit", "geschwindigkeit(x,1,3)", "exakte Eingabe 1/3"))
    V.append(make("geschwindigkeit", "geschwindigkeit(x,150,0)", "edge: t = 0"))
    V.append(make("geschwindigkeit", "geschwindigkeit(0,150,x)", "edge: v = 0 bei gesuchtem t"))
    V.append(make("geschwindigkeit", "geschwindigkeit(12.5,-150,x)", "edge: t wäre negativ"))
    V.append(make("geschwindigkeit", "geschwindigkeit(x,150,x)", "edge: zwei Unbekannte"))
    V += xvariants("beschleunigt", ["x", "2.5", "8", "5"], "Lehrbuch: v = 25")
    V += xvariants("beschleunigt", ["x", "-4", "3", "20"], "Lehrbuch: v = 8")
    V.append(make("beschleunigt", "beschleunigt(0,-4,x,20)", "Lehrbuch: Bremsen: Stillstand nach t = 5"))
    V.append(make("beschleunigt", "beschleunigt(x,1/3,3,0)", "exakte Eingabe"))
    V.append(make("beschleunigt", "beschleunigt(x,9.81,0,7)", "t = 0: v = v0"))
    V.append(make("beschleunigt", "beschleunigt(25,0,x,5)", "edge: a = 0 bei gesuchtem t"))
    V.append(make("beschleunigt", "beschleunigt(25,x,0,5)", "edge: t = 0 bei gesuchtem a"))
    V.append(make("beschleunigt", "beschleunigt(30,-4,x,20)", "edge: t wäre negativ"))
    V.append(make("beschleunigt", "beschleunigt(x,2,-1,5)", "edge: t negativ"))
    V.append(make("beschleunigt", "beschleunigt(x,x,8,5)", "edge: zwei Unbekannte"))
    # random x-style round trips (fixed seed)
    for _ in range(2):
        m, a = rnd.randint(2, 4000), round(rnd.uniform(-9, 9), 3)
        V += xvariants("kraft", ["x", str(m), fmt(a)], "Zufall (Seed 1313)")
        s, t = rnd.randint(1, 900), round(rnd.uniform(0.5, 60), 2)
        V += xvariants("geschwindigkeit", ["x", str(s), fmt(t)], "Zufall (Seed 1313)")
    # ---------------------------------------------------------------- motion
    PT = [{"t": 1.3}]
    V.append(make("bewegung", "bewegung(t^3-6*t^2+9*t,t)", "Lehrbuch: t=2: s=2, v=-3, a=0", [{"t": 2}, {"t": 1.3}]))
    V.append(make("bewegung", "bewegung(5*t^2+3*t,t)", "Lehrbuch: t=2: 26, 23, 10", [{"t": 2}]))
    V.append(make("bewegung", "bewegung(20*t-2*t^2,t)", "Lehrbuch: t=3: 42, 8, -4", [{"t": 3}]))
    V.append(make("bewegung", "bewegung(4*sin(2*t),t)", "Lehrbuch: Bogenmaß, t=pi/6",
                  [{"t": 0.5235987755982989}, {"t": 1.3}]))
    V.append(make("bewegung", "bewegung(100-4.905*t^2,t)", "freier Fall (Dezimalen)", PT))
    V.append(make("bewegung", "bewegung(3*exp(0.5*t),t)", "Exponentialfunktion", PT))
    V.append(make("bewegung", "bewegung(t^2,5)", "edge: Zahl statt Variable"))
    V.append(make("bewegung", "t:=2:bewegung(t^2,t)", "edge: t hat einen Wert", result=ERR))
    V.append(make("bewegungausv", "bewegungausv(2.5*t+5,t,0)", "Lehrbuch: s(8) = 120", [{"t": 8}]))
    V.append(make("bewegungausv", "bewegungausv(3*t^2+2,t,0)", "Lehrbuch: Weg als Integral: s = t^3+2t (s(3)-s(1) = 30)",
                  [{"t": 3}, {"t": 1}]))
    V.append(make("bewegungausv", "bewegungausv(0.5+7.5*t,t,0)", "Lehrbuch: Volumen aus Zuflussrate: V = 0.5t+3.75t^2, V(2) = 16", [{"t": 2}]))
    V.append(make("bewegungausv", "bewegungausv(0.5*sin(0.4*pi*t),t,0)",
                  "Lehrbuch: Volumen aus Zuflussrate, Bogenmaß: V = 5/(4pi)(1-cos(0.4pi t)), V(2.5) = 5/(2pi)", [{"t": 2.5}]))
    V.append(make("bewegungausv", "bewegungausv(12*exp(-t/4),t,0)", "Lehrbuch: Masse als Integral: 48(1-e^(-t/4)), m(4) = 30.3418",
                  [{"t": 4}]))
    V.append(make("bewegungausv", "bewegungausv(20-4*t,t,10)", "Bremsen mit Startwert s0 = 10", PT))
    V.append(make("bewegungausv", "bewegungausv(exp(t),t,3)", "Stammfunktion mit F(0) = 1: s = e^t+2", PT))
    V.append(make("bewegungausv", "bewegungausv(1/sqrt(t),t,0)", "uneigentliches Integral ab 0: s = 2*sqrt(t)", PT))
    V.append(make("bewegungausv", "bewegungausv(1/t,t,0)", "edge: Stammfunktion bei t = 0 nicht definiert"))
    V.append(make("bewegungausv", "bewegungausv(2*t,5,0)", "edge: Zahl statt Variable"))
    V.append(make("bewegungausa", "bewegungausa(2.5,t,5,0)", "Lehrbuch: v = a t + v0 (s(8) = 120)",
                  [{"t": 8}]))
    V.append(make("bewegungausa", "bewegungausa(-4,t,20,0)", "Lehrbuch: Bremsen: v(3) = 8, v(5) = 0", [{"t": 3}, {"t": 5}]))
    V.append(make("bewegungausa", "bewegungausa(6*t-12,t,9,0)", "Lehrbuch: Weg-Zeit-Funktion umgekehrt", [{"t": 2}]))
    V.append(make("bewegungausa", "bewegungausa(-16*sin(2*t),t,8,0)", "Lehrbuch: Weg-Zeit-Funktion umgekehrt (Bogenmaß)",
                  [{"t": 0.5235987755982989}]))
    V.append(make("bewegungausa", "bewegungausa(-9.81,t,0,100)", "freier Fall aus 100 m", PT))
    V.append(make("bewegungausa", "bewegungausa(1/2,t,1/3,-2)", "exakte Brüche", PT))
    V.append(make("bewegungausa", "bewegungausa(exp(-t),t,0,0)", "a(t) = e^(-t): v = 1-e^(-t), s = t-1+e^(-t)", PT))
    V.append(make("bewegungausa", "bewegungausa(1/t,t,0,0)", "edge: Stammfunktion bei t = 0 nicht definiert"))
    V.append(make("bewegungausa", "bewegungausa(2,7,0,0)", "edge: Zahl statt Variable"))
    return V


def build():
    vecs = specs()
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vectors", "p13_wirtschaft_technik.verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("[\n")
        fh.write(",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in vecs))
        fh.write("\n]\n")
    return out, len(vecs)


# ============================================================================= self-checks

def crosscheck():
    def close(a, b, rel=mp.mpf("1e-25")):
        return abs(mp.mpf(a) - mp.mpf(b)) <= rel * max(1, abs(mp.mpf(a)), abs(mp.mpf(b)))

    k1 = parse(K1)
    r = kostenanalyse(k1, X)
    assert r["Fixkosten F"] == 98 and close(r["Betriebsoptimum"], 7) and close(r["PUG langfristig"], 39)
    assert close(r["Betriebsminimum"], 6) and close(r["PUG kurzfristig"], 24) and close(r["Kostenkehre"], 4)
    # consistency facts: K'(xopt) = Kq(xopt), K'(xmin) = Kvq(xmin)
    assert close(at(sp.diff(k1, X), X, r["Betriebsoptimum"]), r["PUG langfristig"])
    assert close(at(sp.diff(k1, X), X, r["Betriebsminimum"]), r["PUG kurzfristig"])
    r = kostenanalyse(parse(K3), X)
    assert close(r["Betriebsoptimum"], 30) and close(r["PUG langfristig"], 50) and close(r["PUG kurzfristig"], 20)
    assert isinstance(r["Betriebsminimum"], Str) and isinstance(r["Kostenkehre"], Str)
    r = kostenanalyse(parse(K4), X)
    assert abs(float(r["Betriebsoptimum"]) - 63.56311671834232) < 1e-11
    assert abs(float(r["PUG langfristig"]) - 46.794484115472095) < 1e-11
    assert close(r["Betriebsminimum"], 45) and close(r["PUG kurzfristig"], mp.mpf("19.75")) and close(r["Kostenkehre"], 30)
    g = gewinnanalyse(k1, parse("120-6*x"), X)
    assert abs(float(g["Gewinngrenze xu"]) - 1.4701563151096668) < 1e-12
    assert abs(float(g["Gewinngrenze xo"]) - 10.737787311233538) < 1e-12
    assert close(g["gewinnmax. Menge"], 2 + 2 * mp.sqrt(6))
    assert abs(float(g["max. Gewinn"]) - 273.15101530718505) < 1e-10
    assert abs(float(g["Cournot-Preis pC"]) - 78.60612308660187) < 1e-11
    # E'(xC) = K'(xC)
    assert close(at(sp.diff(parse("120*x-6*x^2"), X), X, g["Cournot-Menge xC"]), at(sp.diff(k1, X), X, g["Cournot-Menge xC"]))
    g = gewinnanalyse(k1, sp.Integer(75), X)
    assert abs(float(g["Gewinngrenze xu"]) - 2.5199682430872574) < 1e-12
    assert abs(float(g["Gewinngrenze xo"]) - 12.573095062206356) < 1e-12
    assert close(g["gewinnmax. Menge"], 4 + mp.sqrt(21)) and isinstance(g["Cournot-Menge xC"], Str)
    g = gewinnanalyse(parse(K3), sp.Integer(60), X)
    assert close(g["gewinnmax. Menge"], 40) and close(g["max. Gewinn"], 350)
    g = gewinnanalyse(parse(K4), parse("150-0.5*x"), X)
    assert abs(float(g["Gewinngrenze xu"]) - 13.211303631779984) < 1e-11
    assert abs(float(g["Gewinngrenze xo"]) - 120.7876541435472) < 1e-10
    assert abs(float(g["max. Gewinn"]) - 4781.460764635142) < 1e-8
    assert abs(float(g["Cournot-Preis pC"]) - 112.33154127043622) < 1e-10
    g = gewinnanalyse(parse(KLIN), sp.Integer(20), X)
    assert close(g["Gewinngrenze xu"], 375) and isinstance(g["Gewinngrenze xo"], Str)
    g = gewinnanalyse(parse("x^3-12*x^2+60*x"), sp.Integer(50), X)
    assert close(g["Gewinngrenze xu"], 6 - mp.sqrt(26)) and close(g["Gewinngrenze xo"], 6 + mp.sqrt(26))
    g = gewinnanalyse(k1, sp.Integer(20), X)
    assert g["gewinnmax. Menge"] == 0 and close(g["max. Gewinn"], -98)
    m = marktgleichgew(parse("2*x+40"), parse("120-6*x"), X)
    assert close(m["Gleichgew.-Menge"], 10) and close(m["Gleichgew.-Preis"], 60)
    m = marktgleichgew(parse("0.25*x+30"), parse("150-0.5*x"), X)
    assert close(m["Gleichgew.-Menge"], 160) and close(m["Gleichgew.-Preis"], 70)
    assert hoechstpreis(parse("120-6*x"), X) == 120 and saettigung(parse("150-0.5*x"), X) == [300]
    assert isinstance(kostenkehre(parse("0.5*x^3+20*x+100"), X), Str)
    assert close(kostenkehre(parse(KQ2), X)[1], 4)
    assert close(betriebsoptimum(parse("2*10^6+500*x+0.002*x^2"), X)["Betriebsoptimum"], mp.sqrt(10 ** 9))
    # physics (textbook results)
    assert close(dichte(None, mp.mpf(540), mp.mpf(200))["ρ"], mp.mpf("2.7"))
    assert close(dichte(mp.mpf("7.85"), None, 120)["m"], 942)
    assert close(dichte(mp.mpf("0.8"), mp.mpf(1000), None)["V"], 1250)
    assert close(kraft(None, 75, mp.mpf("9.81"))["F"], mp.mpf("735.75"))
    assert close(arbeit(None, mp.mpf("735.75"), 12)["W"], 8829)
    assert close(leistung(None, mp.mpf(8829), mp.mpf(20))["P"], mp.mpf("441.45"))
    assert close(geschwindigkeit(None, mp.mpf(150), mp.mpf(12))["v"] * mp.mpf("3.6"), 45)
    assert close(beschleunigt(mp.mpf(0), mp.mpf(-4), None, mp.mpf(20))["t"], 5)
    b = bewegung(parse("4*sin(2*t)"), T)
    assert close(at(b["a(t) = s''(t)"], T, mp.pi / 6), -13.856406460551018, mp.mpf("1e-15"))
    s = bewegungausv(parse("2.5*t+5"), T, 0)["s(t)"]
    assert close(at(s, T, 8), 120)
    s = bewegungausv(parse("3*t^2+2"), T, 0)["s(t)"]
    assert close(at(s, T, 3) - at(s, T, 1), 30)
    s = bewegungausv(parse("0.5*sin(0.4*pi*t)"), T, 0)["s(t)"]
    assert close(at(s, T, mp.mpf("2.5")), 5 / (2 * mp.pi))
    s = bewegungausv(parse("12*exp(-t/4)"), T, 0)["s(t)"]
    assert abs(float(at(s, T, 4)) - 30.341786823770768) < 1e-12
    ba = bewegungausa(parse("-4"), T, 20, 0)
    assert close(at(ba["v(t)"], T, 3), 8) and close(at(ba["v(t)"], T, 5), 0)
    assert bewegungausv(parse("1/t"), T, 0) == ERR
    return True


if __name__ == "__main__":
    crosscheck()
    path, n = build()
    print("self-checks OK; wrote", n, "vectors to", os.path.normpath(path))
