"""Expected values for the test vectors of package p07a_folgen (sequences, series, rates of change).

Run:  .venv/bin/python tests/vectors/p07a_folgen_expected.py
It recomputes every expected number from the usual textbook formulas for arithmetic and
geometric sequences and series and for rates of change with exact fractions
(fractions.Fraction), sympy (exact evaluation of function terms) and mpmath (40 digits)
-- independently of the Basic sources and of the emulator -- and writes
tests/vectors/p07a_folgen.json .

Formulas used:
  arithmetic sequence   a_n = a_1 + (n-1)*d          s_n = n/2*(a_1+a_n) = n/2*(2*a_1+(n-1)*d)
  geometric sequence    b_n = b_1*q^(n-1)            s_n = b_1*(q^n-1)/(q-1)  (q != 1; q = 1: n*b_1)
  infinite series       s = b_1/(1-q)  for |q| < 1
  absolute change f(b)-f(a); relative change (f(b)-f(a))/f(a); difference quotient (f(b)-f(a))/(b-a)
  geometric sum         S_n = sum_{k=0}^{n} q^k = (q^(n+1)-1)/(q-1)  (n+1 terms!)

Cross-checks (assert) against known results of the worked examples:
  wheat grains on a chessboard: S_63 = 2^64-1 = 1.8447e19 grains, about 9.2233e11 t (50 g per 1000 grains);
  cattle at 800 EUR: r_12 = 9600, r_13 = 10400, 10000 EUR -> 12.5 cattle;
  compound interest K_n = 600*1.08^n (rounded);  mean rates of change 0.3, 0.32, 0.325, 0.36, 0.43125.
"""
from __future__ import annotations

import json
from fractions import Fraction as Fr
from pathlib import Path

import mpmath as mp
import sympy as sp

mp.mp.dps = 40
REL = "rel 1e-9"
ABS = "abs 1e-12"

VECTORS: list[dict] = []


# ----------------------------------------------------------------------------- vector helpers
def num(v) -> float:
    if isinstance(v, (Fr, int)):
        return float(Fr(v))
    if isinstance(v, sp.Basic):
        return float(sp.N(v, 30))
    return float(v)


def tol_for(value: float, tol: str | None) -> str:
    return tol or (ABS if value == 0 else REL)


def lab(label: str, value, tol: str | None = None, col: int | None = None) -> dict:
    """Row of a label table (column 2, or ``col``)."""
    v = num(value)
    c = {"label": label, "value": v, "tol": tol_for(v, tol)}
    if col is not None:
        c["col"] = col
    return c


def labstr(label: str, text: str, col: int | None = None) -> dict:
    c = {"label": label, "string": text}
    if col is not None:
        c["col"] = col
    return c


def labstart(label: str, text: str) -> dict:
    return {"label": label, "startswith": text}


def labeq(label: str, expr: str, at: dict) -> dict:
    return {"label": label, "equals": expr, "at": at}


def val(value, tol: str | None = None) -> dict:
    v = num(value)
    return {"value": v, "tol": tol_for(v, tol)}


def lst(values, tol: str | None = None) -> dict:
    vs = [num(v) for v in values]
    return {"list": vs, "tol": tol or (ABS if any(v == 0 for v in vs) else REL)}


def eq(expr: str, at: dict) -> dict:
    return {"equals": expr, "at": at}


def start(text: str) -> dict:
    return {"startswith": text}


def vec(fn: str, call: str, source: str, *checks: dict) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": list(checks)})


def err(fn: str, call: str, prefix: str, source: str = "Fehlerfall") -> None:
    vec(fn, call, source, start(prefix))


E_X = "Fehler: genau eine Größe muss x sein"
E_N = "Fehler: n muss eine natürliche Zahl"


def F(x) -> Fr:
    """Exact value of a typed decimal (the calculator keeps the typed digits)."""
    return Fr(str(x)) if isinstance(x, float) else Fr(x)


# ============================================================================ arithmetic sequences
def ari_an(a1, d, n):
    return F(a1) + (F(n) - 1) * F(d)


def ari_sn(a1, d, n):
    a1, d, n = F(a1), F(d), F(n)
    s1 = n / 2 * (2 * a1 + (n - 1) * d)
    s2 = n / 2 * (a1 + ari_an(a1, d, n))
    s3 = sum(a1 + k * d for k in range(int(n))) if n.denominator == 1 else s1
    assert s1 == s2 == s3
    return s1


# ---- arifolge(a1,d,n,an)
def arifolge_table(a1, d, n):
    an = ari_an(a1, d, n)
    return [lab("a1", F(a1)), lab("d", F(d)), lab("n", F(n)), lab("an", an), lab("sn", ari_sn(a1, d, n))]


# r_n = 800*n (cattle at 800 EUR) is arithmetic with a1 = 800, d = 800
assert ari_an(800, 800, 12) == 9600 and ari_an(800, 800, 13) == 10400        # known r_12, r_13
assert Fr(10000, 800) == Fr(25, 2)                                              # known: 12.5 cattle
vec("arifolge", "arifolge(800,800,12,x)", "Lehrbuch: Rinder: r_12 = 9600", *arifolge_table(800, 800, 12))
vec("arifolge", "arifolge(800,800,13,x)", "Lehrbuch: Rinder: r_13 = 10400", lab("an", ari_an(800, 800, 13)))
vec("arifolge", "arifolge(800,800,x,10000)", "Lehrbuch: 10000 EUR reichen für 12,5 Rinder (kein Glied)",
    start("Fehler: an ist kein Glied dieser Folge (n = 12.5"))
vec("arifolge", "arifolge(3,4,10,x)", "Lehrbuch: Arithmetische Folge", *arifolge_table(3, 4, 10))
vec("arifolge", "arifolge(7.5,-1.25,17,x)", "Lehrbuch", *arifolge_table(7.5, -1.25, 17))
vec("arifolge", "arifolge(x,4,10,39)", "Lehrbuch: a1 gesucht: a1 = an-(n-1)*d", lab("a1", F(39) - 9 * 4), lab("sn", 210))
vec("arifolge", "arifolge(3,x,10,39)", "Lehrbuch: d gesucht: d = (an-a1)/(n-1)", lab("d", Fr(39 - 3, 9)))
vec("arifolge", "arifolge(3,4,x,39)", "Lehrbuch: n gesucht", lab("n", Fr(39 - 3, 4) + 1),
    lab("sn", ari_sn(3, 4, 10)))
vec("arifolge", "arifolge(7.5,-1.25,x,-12.5)", "Lehrbuch: n gesucht mit Dezimalzahlen",
    lab("n", (F(-12.5) - F(7.5)) / F(-1.25) + 1))
vec("arifolge", "arifolge(1,1,100,x)", "Lehrbuch: Gauß 1+2+...+100", lab("an", 100), lab("sn", ari_sn(1, 1, 100)))
vec("arifolge", "arifolge(3,4,n,x)", "Lehrbuch: allgemeines Glied mit Symbol n",
    labeq("an", "4*n-1", {"n": 7}), labeq("sn", "2*n^2+n", {"n": 7}), labeq("n", "n", {"n": 7}))
err("arifolge", "arifolge(3,4,10,39)", E_X)
err("arifolge", "arifolge(x,x,10,39)", E_X)
err("arifolge", "arifolge(3,4,2.5,x)", E_N)
err("arifolge", "arifolge(3,4,0,x)", E_N)
err("arifolge", "arifolge(3,x,1,5)", "Fehler: für n = 1 ist d nicht bestimmbar")
err("arifolge", "arifolge(3,0,x,5)", "Fehler: für d = 0 sind alle Glieder gleich")


# ---- arireihe(a1,d,n,sn)
def ari_n_from_sn(a1, d, sn):
    """Natural solutions n of n/2*(2*a1+(n-1)*d) = sn (quadratic d*n^2 + (2*a1-d)*n - 2*sn = 0)."""
    n = sp.symbols("n")
    sols = sp.solve(sp.Rational(F(d)) * n**2 + (2 * sp.Rational(F(a1)) - sp.Rational(F(d))) * n
                    - 2 * sp.Rational(F(sn)), n)
    return sorted(int(s) for s in sols if s.is_integer and s >= 1)


vec("arireihe", "arireihe(1,1,100,x)", "Lehrbuch: Endliche arithmetische Reihe, Gauß",
    lab("sn", ari_sn(1, 1, 100)), lab("an", ari_an(1, 1, 100)))
vec("arireihe", "arireihe(3,4,10,x)", "Lehrbuch",
    lab("sn", ari_sn(3, 4, 10)), lab("an", ari_an(3, 4, 10)))
vec("arireihe", "arireihe(7.5,-1.25,17,x)", "Lehrbuch",
    lab("sn", ari_sn(7.5, -1.25, 17)), lab("an", ari_an(7.5, -1.25, 17)))
vec("arireihe", "arireihe(x,4,10,210)", "Lehrbuch: a1 gesucht: a1 = sn/n-(n-1)*d/2", lab("a1", Fr(210, 10) - Fr(9 * 4, 2)))
vec("arireihe", "arireihe(3,x,10,210)", "Lehrbuch: d gesucht: d = 2*(sn-n*a1)/(n*(n-1))", lab("d", Fr(2 * (210 - 30), 90)))
assert ari_n_from_sn(3, 4, 210) == [10]
vec("arireihe", "arireihe(3,4,x,210)", "Lehrbuch: n gesucht", lab("n", 10), lab("an", 39))
assert ari_n_from_sn(10, -2, 30) == [5, 6] and ari_sn(10, -2, 5) == ari_sn(10, -2, 6) == 30
vec("arireihe", "arireihe(10,-2,x,30)", "Lehrbuch: n gesucht: zwei natürliche Lösungen (10+8+6+4+2+0)",
    lab("n", 5), lab("n", 6, col=3), lab("an", ari_an(10, -2, 5)), lab("an", ari_an(10, -2, 6), col=3))
assert ari_n_from_sn(10, -2, 29) == []
err("arireihe", "arireihe(10,-2,x,29)", "Fehler: kein natürliches n gefunden")
assert ari_n_from_sn(5, 0, 35) == [7]           # d = 0 is a linear case: n = sn/a1
vec("arireihe", "arireihe(5,0,x,35)", "Lehrbuch: n gesucht mit d = 0: n = sn/a1", lab("n", Fr(35, 5)))
err("arireihe", "arireihe(3,4,x,-5)", "Fehler: keine Lösung für n")
err("arireihe", "arireihe(3,x,1,3)", "Fehler: für n = 1 ist d nicht bestimmbar")
err("arireihe", "arireihe(0,0,x,5)", "Fehler: a1 = 0 und d = 0")
err("arireihe", "arireihe(1,1,100,5050)", E_X)
vec("arireihe", "arireihe(1,1,n,x)", "Lehrbuch: Summenformel 1+2+...+n mit Symbol n", labeq("sn", "n*(n+1)/2", {"n": 9}))


# ============================================================================ geometric sequences
def geo_bn(b1, q, n):
    return F(b1) * F(q) ** (int(n) - 1)


def geo_sn(b1, q, n):
    b1, q, n = F(b1), F(q), int(n)
    direct = sum(b1 * q**k for k in range(n))
    if q == 1:
        assert direct == n * b1
        return direct
    formula = b1 * (q**n - 1) / (q - 1)
    assert formula == direct
    return formula


# chessboard: W_n = 2^n on field n = 0..63 -> term number b_(n+1); S_63 = 2^64 - 1
S63 = 2**64 - 1
assert geo_sn(1, 2, 64) == S63 and geo_bn(1, 2, 64) == 2**63
assert abs(S63 / 1.8447e19 - 1) < 1e-4                         # known 1.8447*10^19
MASS_T = Fr(S63) * Fr(5, 100) / 10**6                         # 0.05 g per grain, in tonnes
assert abs(float(MASS_T) / 9.2233e11 - 1) < 1e-4               # known: about 9.2233*10^11 t

vec("geofolge", "geofolge(1,2,64,x)", "Lehrbuch: Feld 63 = 64. Glied, W_63 = 2^63, S_63 = 2^64-1",
    lab("bn", 2**63, "rel 1e-12"), lab("sn", S63, "rel 1e-12"), labeq("bn", "2^63", {}), labeq("sn", "2^64-1", {}))
vec("geofolge", "geofolge(3,2,10,x)", "Lehrbuch: Geometrische Folge",
    lab("b1", 3), lab("q", 2), lab("n", 10), lab("bn", geo_bn(3, 2, 10)), lab("sn", geo_sn(3, 2, 10)))
vec("geofolge", "geofolge(500,0.8,6,x)", "Lehrbuch",
    lab("bn", geo_bn(500, 0.8, 6)), lab("sn", geo_sn(500, 0.8, 6)))
vec("geofolge", "geofolge(4,-0.5,5,x)", "Lehrbuch",
    lab("bn", geo_bn(4, -0.5, 5)), lab("sn", geo_sn(4, -0.5, 5)))
# discrete growth y_n = a*(1+-p)^n with y_0 = a: y_n is the (n+1)-th term b_(n+1)
vec("geofolge", "geofolge(100,1.05,11,x)", "Lehrbuch: diskret: y_10 = 100*1.05^10 (Glied Nr. 11)",
    lab("bn", Fr(100) * Fr(105, 100) ** 10))
vec("geofolge", "geofolge(100,0.88,9,x)", "Lehrbuch: diskret: Abnahme 12 %, y_8 = 100*0.88^8 (Glied Nr. 9)",
    lab("bn", Fr(100) * Fr(88, 100) ** 8))
vec("geofolge", "geofolge(x,2,10,1536)", "Lehrbuch: b1 gesucht: b1 = bn/q^(n-1)", lab("b1", Fr(1536, 2**9)))
vec("geofolge", "geofolge(3,x,10,1536)", "Lehrbuch: q gesucht: q = (bn/b1)^(1/(n-1))", lab("q", 2), lab("sn", 3069))
vec("geofolge", "geofolge(4,x,5,0.25)", "Lehrbuch: q gesucht, n-1 gerade: q = 0.5 oder q = -0.5",
    lab("q", 0.5), lab("q", -0.5, col=3), lab("sn", geo_sn(4, 0.5, 5)), lab("sn", geo_sn(4, -0.5, 5), col=3))
vec("geofolge", "geofolge(3,x,4,-24)", "Lehrbuch: q gesucht, n-1 ungerade, negatives q", lab("q", -2),
    lab("sn", geo_sn(3, -2, 4)))
err("geofolge", "geofolge(1,x,3,-4)", "Fehler: kein reelles q")
vec("geofolge", "geofolge(3,2,x,1536)", "Lehrbuch: n gesucht: n = ln(bn/b1)/ln(q)+1",
    lab("n", mp.log(mp.mpf(1536) / 3) / mp.log(2) + 1))
vec("geofolge", "geofolge(4,-0.5,x,-0.5)", "Lehrbuch: n gesucht mit q < 0", lab("n", 4), lab("sn", geo_sn(4, -0.5, 4)))
err("geofolge", "geofolge(4,-0.5,x,-0.25)", "Fehler: bn ist kein Glied dieser Folge")
err("geofolge", "geofolge(3,2,x,1000)", "Fehler: bn ist kein Glied dieser Folge (n = ")
vec("geofolge", "geofolge(5,1,7,x)", "Lehrbuch: Sonderfall q = 1", lab("bn", 5), lab("sn", geo_sn(5, 1, 7)))
err("geofolge", "geofolge(5,1,x,5)", "Fehler: für q = 1 oder q = -1")
err("geofolge", "geofolge(0,2,5,x)", "Fehler: b1 darf nicht 0 sein")
err("geofolge", "geofolge(3,0,5,x)", "Fehler: q darf nicht 0 sein")
err("geofolge", "geofolge(3,x,1,3)", "Fehler: für n = 1 ist q nicht bestimmbar")
err("geofolge", "geofolge(x,2,10,x)", E_X)
vec("geofolge", "geofolge(3,q,n,x)", "Lehrbuch: allgemeines Glied mit Symbolen q, n",
    labeq("bn", "3*q^(n-1)", {"q": 1.5, "n": 4}), labeq("sn", "3*(q^n-1)/(q-1)", {"q": 1.5, "n": 4}))


# ---- georeihe(b1,q,n,sn)
def real_q_roots(b1, n, sn):
    """Real q != 0 with b1*(1+q+...+q^(n-1)) = sn, sorted descending (mpmath polyroots, 40 digits)."""
    r = mp.mpf(F(sn).numerator) / F(sn).denominator / (mp.mpf(F(b1).numerator) / F(b1).denominator)
    coeffs = [mp.mpf(1)] * (n - 1) + [1 - r]
    roots = mp.polyroots(coeffs, maxsteps=400, extraprec=200)
    real = sorted({mp.nstr(mp.re(z), 30): mp.re(z) for z in roots if abs(mp.im(z)) < mp.mpf(10) ** -25
                   and abs(mp.re(z)) > mp.mpf(10) ** -25}.values(), reverse=True)
    for q in real:            # each root really reproduces sn
        assert abs(sum(q**k for k in range(n)) - r) < mp.mpf(10) ** -25 * max(1, abs(r))
    return real


vec("georeihe", "georeihe(1,2,64,x)", "Lehrbuch: S_63 = 1+2+...+2^63 = 2^64-1 (64 Glieder)",
    lab("sn", S63, "rel 1e-12"), labeq("sn", "2^64-1", {}), lab("bn", 2**63, "rel 1e-12"))
vec("georeihe", "georeihe(3,2,10,x)", "Lehrbuch: Endliche geometrische Reihe",
    lab("sn", geo_sn(3, 2, 10)), lab("bn", geo_bn(3, 2, 10)))
vec("georeihe", "georeihe(500,0.8,6,x)", "Lehrbuch", lab("sn", geo_sn(500, 0.8, 6)))
vec("georeihe", "georeihe(4,-0.5,5,x)", "Lehrbuch", lab("sn", geo_sn(4, -0.5, 5)))
vec("georeihe", "georeihe(5,1,7,x)", "Lehrbuch: Sonderfall q = 1: sn = n*b1", lab("sn", 35))
vec("georeihe", "georeihe(x,2,10,3069)", "Lehrbuch: b1 gesucht: b1 = sn*(q-1)/(q^n-1)", lab("b1", Fr(3069) * 1 / (2**10 - 1)))
vec("georeihe", "georeihe(x,1,7,35)", "Lehrbuch: b1 gesucht mit q = 1: b1 = sn/n", lab("b1", Fr(35, 7)))
vec("georeihe", "georeihe(3,2,x,3069)", "Lehrbuch: n gesucht: n = ln(sn*(q-1)/b1+1)/ln(q)",
    lab("n", mp.log(mp.mpf(3069) * (2 - 1) / 3 + 1) / mp.log(2)))
vec("georeihe", "georeihe(5,1,x,35)", "Lehrbuch: n gesucht mit q = 1: n = sn/b1", lab("n", 7))
vec("georeihe", "georeihe(4,-0.5,x,2.75)", "Lehrbuch: n gesucht mit q < 0", lab("n", 5))
vec("georeihe", "georeihe(4,-0.5,x,2.5)", "Lehrbuch: n gesucht mit q < 0 (gerades n)", lab("n", 4))
roots = real_q_roots(3, 10, 3069)
assert len(roots) == 1 and abs(roots[0] - 2) < 1e-30
vec("georeihe", "georeihe(3,x,10,3069)", "Lehrbuch: q gesucht (numerisch)", lab("q", roots[0]), lab("bn", 1536))
roots = real_q_roots(1, 3, 7)
assert len(roots) == 2
vec("georeihe", "georeihe(1,x,3,7)", "Lehrbuch: q gesucht: 1+q+q^2 = 7 hat q = 2 und q = -3",
    lab("q", roots[0]), lab("q", roots[1], col=3), lab("bn", roots[0] ** 2), lab("bn", roots[1] ** 2, col=3))
roots = real_q_roots(4, 5, 2.75)
assert len(roots) == 2 and abs(roots[0] + mp.mpf("0.5")) < 1e-30
vec("georeihe", "georeihe(4,x,5,2.75)", "Lehrbuch: q gesucht: zwei negative Lösungen",
    lab("q", roots[0]), lab("q", roots[1], col=3), lab("bn", 4 * roots[1] ** 4, col=3))
# geometric sum: 1+1.05+...+1.05^20 = 35.71925180803282 (21 terms)
S_105 = sum(Fr(105, 100) ** k for k in range(21))
assert abs(float(S_105) - 35.71925180803282) < 1e-12
roots = real_q_roots(1, 21, Fr(str(round(float(S_105), 12))))
assert len(roots) == 2 and abs(roots[0] - mp.mpf("1.05")) < 1e-10
vec("georeihe", "georeihe(1,x,21,35.719251808033)", "Lehrbuch: Kasten: Summe der Potenzen von 1.05 (k = 0..20)",
    lab("q", roots[0]), lab("q", roots[1], col=3))
roots = real_q_roots(5, 7, 35)
assert len(roots) == 2 and abs(roots[0] - 1) < 1e-30
vec("georeihe", "georeihe(5,x,7,35)", "Lehrbuch: q gesucht: q = 1 (sn = n*b1) und eine negative Lösung",
    lab("q", roots[0]), lab("q", roots[1], col=3))
err("georeihe", "georeihe(x,-1,4,0)", "Fehler: hier ist q^n = 1")
err("georeihe", "georeihe(4,-0.5,x,2.6)", "Fehler: kein natürliches n")
err("georeihe", "georeihe(2,-1,x,2)", "Fehler: für q = -1")
err("georeihe", "georeihe(1,x,2,1)", "Fehler: es gibt kein reelles q")
err("georeihe", "georeihe(3,x,1,3)", "Fehler: für n = 1 ist q nicht bestimmbar")
err("georeihe", "georeihe(0,2,3,x)", "Fehler: b1 darf nicht 0 sein")
err("georeihe", "georeihe(3,2,x,-5)", "Fehler: kein n möglich")
err("georeihe", "georeihe(3,2,10,3069)", E_X)
err("georeihe", "georeihe(2,x,1001,5000)", "Fehler: für q = x ist n höchstens 1000")


# ---- georeiheunendl(b1,q,s)
def geo_inf(b1, q):
    b1, q = F(b1), F(q)
    assert abs(q) < 1
    s = b1 / (1 - q)
    # numerical cross-check: partial sum s_400
    part = sum(mp.mpf(b1.numerator) / b1.denominator * (mp.mpf(q.numerator) / q.denominator) ** k for k in range(400))
    assert abs(part - mp.mpf(s.numerator) / s.denominator) < mp.mpf(10) ** -30
    return s


assert geo_inf(1, Fr(1, 2)) == 2 and geo_inf(1, -0.25) == Fr(4, 5)     # 1/(1-q)
vec("georeiheunendl", "georeiheunendl(1,1/2,x)", "Lehrbuch: Kasten: 1+q+q^2+... = 1/(1-q), q = 1/2",
    lab("s", geo_inf(1, Fr(1, 2))), labeq("s", "2", {}))
vec("georeiheunendl", "georeiheunendl(1,-0.25,x)", "Lehrbuch: Kasten: q = -0.25", lab("s", geo_inf(1, -0.25)))
vec("georeiheunendl", "georeiheunendl(500,0.8,x)", "Lehrbuch: Unendliche geometrische Reihe",
    lab("s", geo_inf(500, 0.8)))
vec("georeiheunendl", "georeiheunendl(4,-0.5,x)", "Lehrbuch", lab("s", geo_inf(4, -0.5)))
vec("georeiheunendl", "georeiheunendl(x,0.8,2500)", "Lehrbuch: b1 gesucht: b1 = s*(1-q)", lab("b1", F(2500) * (1 - F(0.8))))
vec("georeiheunendl", "georeiheunendl(500,x,2500)", "Lehrbuch: q gesucht: q = 1-b1/s", lab("q", 1 - Fr(500, 2500)))
for call, src in (("georeiheunendl(1,1.5,x)", "q = 1.5"),
                  ("georeiheunendl(2,-1,x)", "q = -1"),
                  ("georeiheunendl(2,1,x)", "q = 1"),
                  ("georeiheunendl(x,1.5,3)", "b1 gesucht, aber |q| >= 1")):
    vec("georeiheunendl", call, "Lehrbuch: Konvergenz nur für |q| < 1 (" + src + ")", start("divergent"))
err("georeiheunendl", "georeiheunendl(3,x,1)", "Fehler: das ergibt q = ")
err("georeiheunendl", "georeiheunendl(2,x,2)", "Fehler: das ergibt q = 0")
err("georeiheunendl", "georeiheunendl(0,0.5,x)", "Fehler: b1 darf nicht 0 sein")
err("georeiheunendl", "georeiheunendl(1,x,x)", E_X)


# ---- arifolge2(n1,an1,n2,an2)
def ari_two(k, ak, m, am):
    d = (F(am) - F(ak)) / (F(m) - F(k))
    a1 = F(ak) - (F(k) - 1) * d
    assert ari_an(a1, d, k) == F(ak) and ari_an(a1, d, m) == F(am)
    return a1, d


a1, d = ari_two(3, 11, 8, 31)
assert (a1, d) == (3, 4)
vec("arifolge2", "arifolge2(3,11,8,31)", "Lehrbuch", lab("a1", a1), lab("d", d))
vec("arifolge2", "arifolge2(8,31,3,11)", "Lehrbuch: Glieder in umgekehrter Reihenfolge", lab("a1", a1), lab("d", d))
a1, d = ari_two(1, 7.5, 17, -12.5)
vec("arifolge2", "arifolge2(1,7.5,17,-12.5)", "Lehrbuch: fallende Folge, Gesetz als Text",
    lab("a1", a1), lab("d", d), labstr("Gesetz an =", "7.5-(n-1)·1.25"))
a1, d = ari_two(1, 2.5, 3, 6.5)
vec("arifolge2", "arifolge2(1,2.5,3,6.5)", "Lehrbuch: Gesetz in der Form a1+(n-1)·d und vereinfacht",
    lab("a1", a1), lab("d", d), labstr("Gesetz an =", "2.5+(n-1)·2."), labstr("vereinfacht an =", "2.·n+0.5"))
a1, d = ari_two(2, 5, 4, 6)
vec("arifolge2", "arifolge2(2,5,4,6)", "Lehrbuch: Bruch als Differenz", lab("a1", a1), lab("d", d))
a1, d = ari_two(12, 9600, 13, 10400)
vec("arifolge2", "arifolge2(12,9600,13,10400)", "Lehrbuch: aus r_12 und r_13 zurück zu r_n = 800*n",
    lab("a1", a1), lab("d", d))
err("arifolge2", "arifolge2(3,11,3,12)", "Fehler: n1 und n2 müssen verschieden sein")
err("arifolge2", "arifolge2(0,1,2,3)", "Fehler: n1 und n2 müssen natürliche Zahlen")
err("arifolge2", "arifolge2(1,a,2,b)", "Fehler: alle vier Angaben müssen Zahlen sein")


# ---- geofolge2(n1,bn1,n2,bn2)
def geo_two(k, bk, m, bm, sign=1):
    """b1 and q from two terms (mpmath); sign = -1 gives the negative root for even m-k."""
    bk, bm = mp.mpf(F(bk).numerator) / F(bk).denominator, mp.mpf(F(bm).numerator) / F(bm).denominator
    r = bm / bk
    e = m - k
    q = mp.root(abs(r), e) * (-1 if r < 0 else 1) * sign
    b1 = bk / q ** (k - 1)
    assert abs(b1 * q ** (m - 1) - bm) < mp.mpf(10) ** -30 * abs(bm)
    return b1, q


b1, q = geo_two(2, 6, 5, 48)
assert abs(b1 - 3) < 1e-30 and abs(q - 2) < 1e-30
vec("geofolge2", "geofolge2(2,6,5,48)", "Lehrbuch", lab("b1", b1), lab("q", q))
# compound interest: K_11 = 1398.98, K_18 = 2397.61 (K_0 = b_1, so K_11 = b_12 and K_18 = b_19)
b1, q = geo_two(12, 1398.98, 19, 2397.61)
assert abs(b1 - 600) < 0.01 and abs(q - mp.mpf("1.08")) < 1e-6         # known solution K_n = 600*1.08^n
vec("geofolge2", "geofolge2(12,1398.98,19,2397.61)", "Lehrbuch: K_11 = Glied 12, K_18 = Glied 19 -> K0 = 600, q = 1.08",
    lab("b1", b1), lab("q", q))
b1, q = geo_two(2, 6, 4, 24)
b1n, qn = geo_two(2, 6, 4, 24, sign=-1)
vec("geofolge2", "geofolge2(2,6,4,24)", "Lehrbuch: n2-n1 gerade: q = 2 oder q = -2",
    lab("b1", b1), lab("q", q), lab("b1", b1n, col=3), lab("q", qn, col=3))
b1, q = geo_two(1, 4, 4, -0.5)
vec("geofolge2", "geofolge2(1,4,4,-0.5)", "Lehrbuch: negatives q (n2-n1 ungerade)", lab("b1", b1), lab("q", q))
b1, q = geo_two(1, 2.0, 3, 4.5)
vec("geofolge2", "geofolge2(1,2.,3,4.5)", "Lehrbuch: Gesetz als Text (Dezimalzahlen)",
    lab("b1", b1), lab("q", q), labstr("Gesetz bn =", "2.·(1.5)^(n-1)"))
err("geofolge2", "geofolge2(1,4,3,-1)", "Fehler: kein reelles q")
err("geofolge2", "geofolge2(3,5,3,10)", "Fehler: n1 und n2 müssen verschieden sein")
err("geofolge2", "geofolge2(1,0,3,5)", "Fehler: die Glieder einer geometrischen Folge sind ungleich 0")
err("geofolge2", "geofolge2(1.5,2,3,8)", "Fehler: n1 und n2 müssen natürliche Zahlen")


# ---- folgentyp(liste)
def typ(values):
    v = [F(x) for x in values]
    diffs = [b - a for a, b in zip(v, v[1:])]
    ari = all(x == diffs[0] for x in diffs)
    geo = all(x != 0 for x in v) and all(b / a == v[1] / v[0] for a, b in zip(v, v[1:]))
    return ari, geo, diffs[0], (v[1] / v[0] if v[0] != 0 else None), v


ari, geo, d, q, v = typ([1, 2, 4, 8, 16, 32])
assert geo and not ari
vec("folgentyp", "folgentyp({1,2,4,8,16,32})", "Lehrbuch: Abbildung (Körner auf den Feldern 0..5)",
    labstr("Typ", "geometrisch"), lab("q", q), lab("b1", v[0]), lab("nächstes Glied", v[-1] * q))
ari, geo, d, q, v = typ([3, 7, 11, 15])
assert ari and not geo
vec("folgentyp", "folgentyp({3,7,11,15})", "Lehrbuch: arithmetische Folge", labstr("Typ", "arithmetisch"),
    lab("d", d), lab("a1", v[0]), lab("nächstes Glied", v[-1] + d))
ari, geo, d, q, v = typ([800, 1600, 2400, 3200])
assert ari
vec("folgentyp", "folgentyp({800,1600,2400,3200})", "Lehrbuch: r_n = 800*n", labstr("Typ", "arithmetisch"),
    lab("d", d), lab("nächstes Glied", v[-1] + d))
ari, geo, d, q, v = typ([7.5, 6.25, 5, 3.75])
assert ari
vec("folgentyp", "folgentyp({7.5,6.25,5,3.75})", "Lehrbuch: fallende arithmetische Folge, Gesetz als Text",
    labstr("Typ", "arithmetisch"), lab("d", d), labstr("Gesetz an =", "7.5-(n-1)·1.25"), lab("nächstes Glied", v[-1] + d))
ari, geo, d, q, v = typ([500, 400, 320, 256])
assert geo
vec("folgentyp", "folgentyp({500,400,320,256})", "Lehrbuch: geometrische Folge (b1 = 500, q = 0.8)",
    labstr("Typ", "geometrisch"), lab("q", q), lab("nächstes Glied", v[-1] * q))
ari, geo, d, q, v = typ([4, -2, 1, -0.5])
assert geo
vec("folgentyp", "folgentyp({4,-2,1,-0.5})", "Lehrbuch: alternierende geometrische Folge",
    labstr("Typ", "geometrisch"), lab("q", q), lab("nächstes Glied", v[-1] * q))
ari, geo, d, q, v = typ([0.1, 0.2, 0.3, 0.4])
assert ari
vec("folgentyp", "folgentyp({0.1,0.2,0.3,0.4})", "Lehrbuch: Dezimalzahlen", labstr("Typ", "arithmetisch"), lab("d", d),
    lab("nächstes Glied", v[-1] + d))
ari, geo, d, q, v = typ([5, 5, 5])
assert ari and geo
vec("folgentyp", "folgentyp({5,5,5})", "Lehrbuch: konstante Folge (d = 0 und q = 1)", labstart("Typ", "konstant"),
    lab("d", 0), lab("q", 1), lab("nächstes Glied", 5))
ari, geo, d, q, v = typ([0, 0, 0])
assert ari and not geo
vec("folgentyp", "folgentyp({0,0,0})", "Randfall Nullfolge: nur arithmetisch", labstr("Typ", "arithmetisch"), lab("d", 0))
ari, geo, d, q, v = typ([1, 4, 9, 16])
assert not ari and not geo
vec("folgentyp", "folgentyp({1,4,9,16})", "Quadratzahlen: weder noch", labstr("Typ", "weder arithmetisch noch geometrisch"))
ari, geo, d, q, v = typ([10, 10.3, 10.62, 11.27])
assert not ari and not geo
vec("folgentyp", "folgentyp({10,10.3,10.62,11.27})", "Lehrbuch: Biomasse-Messwerte: weder noch",
    labstr("Typ", "weder arithmetisch noch geometrisch"))
err("folgentyp", "folgentyp({1,2})", "Fehler: mindestens 3 Glieder")
err("folgentyp", "folgentyp(5)", "Fehler: bitte eine Liste angeben")
err("folgentyp", "folgentyp({1,a,3})", "Fehler: die Liste darf nur Zahlen enthalten")


# ---- folgenglieder(t,n,n1,n2)
vec("folgenglieder", "folgenglieder(2^n,n,0,7)", "Lehrbuch: W_n = 2^n, erste Zeile des Schachbretts",
    lst([2**k for k in range(8)]))
vec("folgenglieder", "folgenglieder(3+(n-1)*4,n,1,5)", "Lehrbuch: explizites Gesetz a_n = a1+(n-1)*d",
    lst([ari_an(3, 4, k) for k in range(1, 6)]))
vec("folgenglieder", "folgenglieder(800*n,n,12,13)", "Lehrbuch: r_12 und r_13", lst([800 * 12, 800 * 13]))
vec("folgenglieder", "folgenglieder(100*1.05^n,n,0,3)", "Lehrbuch: diskret y_n = a*(1+p)^n",
    lst([Fr(100) * Fr(105, 100) ** k for k in range(4)]))
vec("folgenglieder", "folgenglieder(sin(n*pi/2),n,0,4)", "Bogenmaß auch im Grad-Dokument", lst([0, 1, 0, -1, 0], ABS))
err("folgenglieder", "folgenglieder(n,n,5,1)", "Fehler: n2 muss mindestens so groß wie n1 sein")
err("folgenglieder", "folgenglieder(n,n,1.5,3)", "Fehler: n1 und n2 müssen ganze Zahlen sein")


# ---- folgerekursiv(a1,t,v,n)
def recursive(a1, step, n):
    out = [a1]
    for _ in range(n - 1):
        out.append(step(out[-1]))
    return out


vec("folgerekursiv", "folgerekursiv(1,2*v,v,8)", "Lehrbuch: jedes Feld doppelt so viel wie das vorige",
    lst(recursive(Fr(1), lambda w: 2 * w, 8)))
vec("folgerekursiv", "folgerekursiv(3,v+4,v,5)", "Lehrbuch: rekursiv a_(n+1) = a_n + d", lst(recursive(Fr(3), lambda w: w + 4, 5)))
vec("folgerekursiv", "folgerekursiv(500,0.8*v,v,6)", "Lehrbuch: rekursiv b_(n+1) = b_n * q",
    lst(recursive(Fr(500), lambda w: w * Fr(8, 10), 6)))
vec("folgerekursiv", "folgerekursiv(100,0.8*v+10,v,4)", "lineare Rekursion (z. B. Medikamentenspiegel)",
    lst(recursive(Fr(100), lambda w: w * Fr(8, 10) + 10, 4)))
vec("folgerekursiv", "folgerekursiv(1,v/2+1/v,v,4)", "Heron-Verfahren für Wurzel 2 (exakte Brüche)",
    lst(recursive(Fr(1), lambda w: w / 2 + 1 / w, 4)))
vec("folgerekursiv", "folgerekursiv(2,v^2,v,1)", "Randfall n = 1", lst([2]))
err("folgerekursiv", "folgerekursiv(1,v,v,0)", "Fehler: n muss eine natürliche Zahl")
err("folgerekursiv", "folgerekursiv(1,v,v,2.5)", "Fehler: n muss eine natürliche Zahl")


# ---- geosumme(q,n)  (script form, n+1 terms)
def geosum(q, n):
    q = F(q)
    direct = sum(q**k for k in range(n + 1))
    if q != 1:
        assert direct == (q ** (n + 1) - 1) / (q - 1)
    return direct


assert geosum(2, 63) == S63
vec("geosumme", "geosumme(2,63)", "Lehrbuch: S_63 = 2^64-1 = 1,8447*10^19 Körner",
    val(geosum(2, 63), "rel 1e-12"), eq("2^64-1", {}))
vec("geosumme", "geosumme(2,63)*0.05/10^6", "Lehrbuch: Masse in Tonnen bei TKG 50 g (ca. 9,2233*10^11 t)",
    val(MASS_T))
vec("geosumme", "geosumme(2,n)", "Lehrbuch: S_n = 2^(n+1)-1", eq("2^(n+1)-1", {"n": 5}))
vec("geosumme", "geosumme(3,4)", "Lehrbuch: Kasten Geometrische Summe", val(geosum(3, 4)))
vec("geosumme", "geosumme(0.5,10)", "Lehrbuch: Kasten", val(geosum(0.5, 10)))
vec("geosumme", "geosumme(1.05,20)", "Lehrbuch: Kasten", val(geosum(1.05, 20)))
vec("geosumme", "geosumme(1,5)", "Sonderfall q = 1: n+1 Summanden", val(geosum(1, 5)))
vec("geosumme", "geosumme(q,3)", "Symbolisches q", eq("1+q+q^2+q^3", {"q": 1.7}))
err("geosumme", "geosumme(2,-1)", "Fehler: n muss eine natürliche Zahl ≥ 0")
err("geosumme", "geosumme(2,1.5)", "Fehler: n muss eine natürliche Zahl ≥ 0")


# ---- summe(t,k,a,b)
vec("summe", "summe(2^k,k,0,63)", "Lehrbuch: Summe aller Körner", val(S63, "rel 1e-12"), eq("2^64-1", {}))
vec("summe", "summe(k,k,1,100)", "Lehrbuch: Summenzeichen, Gauß", val(sum(range(1, 101))))
vec("summe", "summe(500*0.8^(k-1),k,1,6)", "Lehrbuch: s_n als Summe der b_i", val(geo_sn(500, 0.8, 6)))
vec("summe", "summe(k,k,1,n)", "Lehrbuch: Summenformel mit Symbol als Endwert", eq("n*(n+1)/2", {"n": 7}))
vec("summe", "summe(0.5^k,k,0,infinity)", "Lehrbuch: Kasten unendliche Reihe q = 0.5", val(geo_inf(1, 0.5)))
vec("summe", "summe(sin(k*pi/2),k,0,3)", "Bogenmaß auch im Grad-Dokument", val(0, ABS))
err("summe", "summe(k,k,5,1)", "Fehler: der Endwert b muss mindestens so groß")
err("summe", "summe(k,k,1.5,3)", "Fehler: der Startwert a muss eine ganze Zahl sein")


# ============================================================================ rates of change
X, T, H = sp.symbols("x t h")


def change(expr: str, var, a, b):
    f = sp.sympify(expr, locals={"x": X, "t": T})
    fa, fb = sp.nsimplify(f.subs(var, a)), sp.nsimplify(f.subs(var, b))
    fa, fb = sp.simplify(fa), sp.simplify(fb)
    out = {"fa": fa, "fb": fb, "abs": fb - fa}
    out["rel"] = (fb - fa) / fa if fa != 0 else None
    out["dq"] = (fb - fa) / (b - a) if b != a else None
    return out


def aend_checks(c):
    checks = [lab("f(a)", c["fa"]), lab("f(b)", c["fb"]), lab("abs. Änderung", c["abs"])]
    if c["rel"] is None:
        checks += [labstart("rel. Änderung", "nicht definiert"), labstart("rel. Änd. in %", "nicht definiert")]
    else:
        checks += [lab("rel. Änderung", c["rel"]), lab("rel. Änd. in %", 100 * c["rel"])]
    checks.append(lab("Differenzenquot.", c["dq"]) if c["dq"] is not None else labstart("Differenzenquot.", "nicht definiert"))
    return checks


c = change("x**2+1", X, 1, 3)
assert (c["fa"], c["fb"], c["abs"], c["rel"], c["dq"]) == (2, 10, 8, 4, 4)
vec("aenderung", "aenderung(x^2+1,x,1,3)", "Lehrbuch", *aend_checks(c))
c = change("100*Rational(105,100)**x", X, 0, 10)
vec("aenderung", "aenderung(100*1.05^x,x,0,10)", "Lehrbuch", *aend_checks(c))
c = change("x**3-6*x**2+9*x+2", X, 1, 5)
vec("aenderung", "aenderung(x^3-6*x^2+9*x+2,x,1,5)", "Lehrbuch", *aend_checks(c))
c = change("x**2-1", X, 1, 3)
assert c["rel"] is None
vec("aenderung", "aenderung(x^2-1,x,1,3)", "Lehrbuch: relative Änderung für f(a) = 0 nicht definiert", *aend_checks(c))
c = change("x**2+1", X, 2, 2)
assert c["dq"] is None
vec("aenderung", "aenderung(x^2+1,x,2,2)", "Lehrbuch: Differenzenquotient für b = a nicht definiert", *aend_checks(c))
c = change("x**2-x-1", X, 1, 3)
vec("aenderung", "aenderung(x^2-x-1,x,1,3)", "Lehrbuch", *aend_checks(c))
c = change("5*t**2", T, 1, 3)
vec("aenderung", "aenderung(5*t^2,t,1,3)", "Lehrbuch: Durchschnittsgeschwindigkeit",
    *aend_checks(c))
c = change("sin(t)", T, 0, sp.pi / 2)
vec("aenderung", "aenderung(sin(t),t,0,pi/2)", "Lehrbuch: sin auf [0, pi/2], Bogenmaß",
    *aend_checks(c))
err("aenderung", "aenderung(1/x,x,0,1)", "Fehler: f ist bei a oder bei b nicht definiert")


# ---- aenderungwerte(ya,yb)
def werte(ya, yb):
    ya, yb = F(ya), F(yb)
    if ya == 0:
        return [lab("abs. Änderung", yb - ya), labstart("rel. Änderung", "nicht definiert"),
                labstart("rel. Änd. in %", "nicht definiert"), labstart("Faktor yb/ya", "nicht definiert")]
    rel = (yb - ya) / ya
    assert yb / ya == 1 + rel
    return [lab("abs. Änderung", yb - ya), lab("rel. Änderung", rel), lab("rel. Änd. in %", 100 * rel),
            lab("Faktor yb/ya", yb / ya)]


vec("aenderungwerte", "aenderungwerte(10,16.16)", "Lehrbuch: Biomasse 10 g -> 16,16 g in 16 h", *werte(10, 16.16))
vec("aenderungwerte", "aenderungwerte(100,162.889462677744)", "Lehrbuch: relative Änderung",
    *werte(100, 162.889462677744))
vec("aenderungwerte", "aenderungwerte(200,150)", "Lehrbuch: Abnahme um 25 %", *werte(200, 150))
vec("aenderungwerte", "aenderungwerte(2,10)", "Lehrbuch: f(1) = 2, f(3) = 10", *werte(2, 10))
vec("aenderungwerte", "aenderungwerte(0,5)", "Lehrbuch: relative Änderung nur für f(a) ungleich 0", *werte(0, 5))


# ---- diffquotient(f,x,a,b)
def dq(expr: str, var, a, b):
    c = change(expr, var, a, b)
    return c["dq"]


assert dq("x**2-x-1", X, 1, 3) == 3
vec("diffquotient", "diffquotient(x^2-x-1,x,1,3)", "Lehrbuch", val(dq("x**2-x-1", X, 1, 3)))
vec("diffquotient", "diffquotient(sin(x),x,0,pi/2)", "Lehrbuch: sin auf [0, pi/2] = 2/pi",
    val(dq("sin(x)", X, 0, sp.pi / 2)), eq("2/pi", {}))
vec("diffquotient", "diffquotient(5*t^2,t,1,3)", "Lehrbuch: mittlere Geschwindigkeit",
    val(dq("5*t**2", T, 1, 3)))
for h in ("1", "0.1", "0.01", "0.001"):          # secant slopes -> tangent slope 3
    hb = sp.Rational(h)
    vec("diffquotient", f"diffquotient(x^2-x-1,x,2,{2 + float(hb):g})",
        f"Lehrbuch: Sekantensteigung mit h = {h}", val(dq("x**2-x-1", X, 2, 2 + hb)))
expr_h = sp.simplify((((2 + H) ** 2 - (2 + H) - 1) - (4 - 2 - 1)) / H)
assert sp.simplify(expr_h - (H + 3)) == 0
vec("diffquotient", "diffquotient(x^2-x-1,x,2,2+h)", "Lehrbuch: Differenzenquotient in [x; x+Δx] mit Symbol h",
    eq("h+3", {"h": 0.1}))
vec("diffquotient", "diffquotient(t^2,t,x,x+h)", "Lehrbuch: allgemeiner Differenzenquotient von t^2", eq("2*x+h", {"x": 1.3, "h": 0.2}))
vec("diffquotient", "diffquotient(100*1.05^x,x,0,10)", "Lehrbuch", val(dq("100*(105/100)**x", X, 0, 10)))
err("diffquotient", "diffquotient(x^2,x,2,2)", "Fehler: a und b müssen verschieden sein")
err("diffquotient", "diffquotient(1/x,x,0,1)", "Fehler: f ist bei a oder bei b nicht definiert")


# ---- mittlaenderung(xl,yl)
def mean_rates(xs, ys):
    xs, ys = [F(v) for v in xs], [F(v) for v in ys]
    return [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(len(xs) - 1)]


TIMES = [0, 1, 2, 4, 8, 16]
BIOMASS = [10, 10.3, 10.62, 11.27, 12.71, 16.16]
rates = mean_rates(TIMES, BIOMASS)
assert rates == [Fr(3, 10), Fr(8, 25), Fr(13, 40), Fr(9, 25), Fr(69, 160)]
vec("mittlaenderung", "mittlaenderung({0,1,2,4,8,16},{10,10.3,10.62,11.27,12.71,16.16})",
    "Lehrbuch: mittlere Änderung der Biomasse in g/h", lst(rates))
vec("mittlaenderung", "mittlaenderung({0,16},{10,16.16})", "Lehrbuch: gesamter Zeitraum [0,16]",
    lst(mean_rates([0, 16], [10, 16.16])))
vec("mittlaenderung", "mittlaenderung({1,4},{2,11})", "Lehrbuch: zwei Wertepaare",
    lst(mean_rates([1, 4], [2, 11])))
vec("mittlaenderung", "mittlaenderung({2,6},{7,5})", "Lehrbuch: fallende Werte",
    lst(mean_rates([2, 6], [7, 5])))
err("mittlaenderung", "mittlaenderung({1,1},{2,3})", "Fehler: zwei aufeinanderfolgende x-Werte sind gleich")
err("mittlaenderung", "mittlaenderung({1,2},{2})", "Fehler: xl und yl müssen gleich viele Werte haben")
err("mittlaenderung", "mittlaenderung({1},{2})", "Fehler: mindestens 2 Messpunkte")
err("mittlaenderung", "mittlaenderung(1,{2})", "Fehler: xl und yl müssen Listen sein")


# ----------------------------------------------------------------------------- write
if __name__ == "__main__":
    out = Path(__file__).with_name("p07a_folgen.json")
    out.write_text("[\n" + ",\n".join(json.dumps(v, ensure_ascii=False) for v in VECTORS) + "\n]\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors written to {out}")
    for fn, n in sorted(counts.items()):
        print(f"  {fn}: {n}")
