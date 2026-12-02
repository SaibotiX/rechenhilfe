#!/usr/bin/env python3
"""Independent expected values for package p11_wahrscheinlichkeit (probability and statistics).

Run this script to (re)write ``p11_wahrscheinlichkeit.json`` next to it:

    .venv/bin/python tests/vectors/p11_wahrscheinlichkeit_expected.py

Nothing here calls the Basic emulator.  Every expected number is computed from
the usual textbook formulas, by routes that differ from the Basic code (which uses
the calculator's built-ins nCr, binomPdf/binomCdf, normCdf, normPdf, invNorm, invt):

* factorials / binomial coefficients: plain integer products (math.prod), cross-checked
  with math.factorial / math.comb;
* elementary rules, Bayes, Vierfeldertafel, discrete random variables: exact fractions
  (Fraction) built from the decimal text the user types;
* binomial distribution: exact fractions, P(X=k) = C(n,k)·p^k·(1-p)^(n-k) summed term by
  term (cross-check scipy.stats.binom);
* "mindestens einmal": brute force over n with exact fractions (no logarithm);
* normal distribution: mpmath (40 digits), Phi(z) = erfc(-z/sqrt 2)/2, density
  f(x) = exp(-((x-mu)/sigma)^2/2)/(sigma·sqrt(2 pi)), quantiles z = sqrt(2)·erfinv(2p-1)
  (cross-check scipy.stats.norm);
* t distribution: mpmath regularized incomplete beta function for the CDF and
  mp.findroot for the quantile (cross-check scipy.stats.t.ppf).

Cases: the standard textbook cases for every rule (factorials, Laplace, addition and
multiplication rule, conditional probability, Bayes, discrete random variables,
binomial and normal distribution, scatter ranges, confidence intervals), the rounded
values of the usual printed tables (sigma ranges 0,683/0,954/0,997, z values
1,645/1,960/2,576) and own edge/error cases.
"""
from __future__ import annotations

import json
import math
from fractions import Fraction as F
from pathlib import Path

import mpmath as mp
import scipy.stats as st

mp.mp.dps = 40

REL = "rel 1e-9"
EXACT_REL = "rel 1e-12"
ABS0 = "abs 1e-12"

VECTORS: list[dict] = []

E_X = "Fehler: genau eine Größe muss x sein (x darf keinen Wert haben)"
E_PROB = "Fehler: Wahrscheinlichkeiten müssen zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)"
E_SIG = "Fehler: σ muss größer als 0 sein (Standardabweichung, nicht Varianz)"
E_GAMMA = "Fehler: γ muss zwischen 0 und 1 liegen (z. B. 0.95 oder 95%)"
E_P01 = "Fehler: p muss zwischen 0 und 1 liegen (0 und 1 selbst sind nicht erlaubt)"


# ----------------------------------------------------------------- helpers
def fr(v) -> F:
    """Exact fraction of an int, a Fraction or a decimal as typed (0.3 -> 3/10)."""
    if isinstance(v, F):
        return v
    return F(str(v))


def M(v) -> mp.mpf:
    """mpmath number of an int, a Fraction, a decimal as typed or an mpf."""
    if isinstance(v, mp.mpf):
        return v
    q = fr(v)
    return mp.mpf(q.numerator) / q.denominator


def num(label: str | None, value, tol: str | None = None, col: int | None = None) -> dict:
    v = float(value)
    chk = {"value": v, "tol": tol or (ABS0 if v == 0 else REL)}
    if label is not None:
        chk = {"label": label, **chk}
        if col is not None:
            chk["col"] = col
    return chk


def text(label: str, s: str, col: int | None = None) -> dict:
    chk = {"label": label, "string": s}
    if col is not None:
        chk["col"] = col
    return chk


def boolean(label: str, b: bool) -> dict:
    return {"label": label, "bool": b}


def add(fn: str, call: str, source: str, checks: list[dict]) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": checks})


def err(fn: str, call: str, source: str = "Fehlerfall", message: str | None = None) -> None:
    add(fn, call, source, [{"string": message} if message else {"startswith": "Fehler: "}])


def tb(note: str = "") -> str:
    """Source text of a textbook case, optionally followed by a short note."""
    return f"Lehrbuch: {note}" if note else "Lehrbuch"


# ------------------------------------------------------- independent maths
def fact(n: int) -> int:
    r = math.prod(range(1, n + 1))
    assert r == math.factorial(n)
    return r


def ncr(n: int, k: int) -> int:
    r = math.prod(range(n - k + 1, n + 1)) // math.prod(range(1, k + 1))
    assert r == math.comb(n, k) == fact(n) // (fact(k) * fact(n - k))
    return r


def binom_pmf(n: int, p: F, k: int) -> F:
    return ncr(n, k) * p ** k * (1 - p) ** (n - k)


def binom_range(n: int, p: F, a: int, b: int) -> F:
    if a > b:
        return F(0)
    return sum((binom_pmf(n, p, i) for i in range(a, b + 1)), F(0))


def Phi(z) -> mp.mpf:
    return mp.erfc(-mp.mpf(z) / mp.sqrt(2)) / 2


def norm_cdf(x, mu, sig) -> mp.mpf:
    return Phi((mp.mpf(x) - mu) / sig)


def norm_sf(x, mu, sig) -> mp.mpf:
    return mp.erfc((mp.mpf(x) - mu) / sig / mp.sqrt(2)) / 2


def norm_pdf(x, mu, sig) -> mp.mpf:
    mu, sig = mp.mpf(mu), mp.mpf(sig)
    return 1 / (sig * mp.sqrt(2 * mp.pi)) * mp.e ** (-(mp.mpf(1) / 2) * ((mp.mpf(x) - mu) / sig) ** 2)


def z_of(p) -> mp.mpf:
    """z with Phi(z) = p."""
    p = mp.mpf(fr(p).numerator) / fr(p).denominator
    z = mp.sqrt(2) * mp.erfinv(2 * p - 1)
    assert abs(Phi(z) - p) < mp.mpf(10) ** -30
    assert abs(float(z) - st.norm.ppf(float(p))) < 1e-12
    return z


def t_cdf(t, f) -> mp.mpf:
    t, f = mp.mpf(t), mp.mpf(f)
    tail = mp.betainc(f / 2, mp.mpf(1) / 2, 0, f / (f + t * t), regularized=True) / 2
    return 1 - tail if t >= 0 else tail


def t_of(p, f) -> mp.mpf:
    """t with P(T <= t) = p (f degrees of freedom)."""
    pp = mp.mpf(fr(p).numerator) / fr(p).denominator
    t = mp.findroot(lambda u: t_cdf(u, f) - pp, z_of(p))
    assert abs(t_cdf(t, f) - pp) < mp.mpf(10) ** -30
    assert abs(float(t) - st.t.ppf(float(pp), f)) < 1e-9
    return t


def alpha_of(ga) -> F:
    g = fr(ga)
    return g if g < F(1, 2) else 1 - g


# ======================================================= factorial
for n in [0, 1, 5, 10, 20]:
    add("fakultaet", f"fakultaet({n})", tb("n! = n·(n-1)·…·1, 0! = 1"), [num(None, fact(n), EXACT_REL)])
add("fakultaet", "fakultaet(7.)", "Lehrbuch: Fakultät, Dezimalzahl 7. eingegeben", [num(None, fact(7), EXACT_REL)])
err("fakultaet", "fakultaet(-1)", "Fehlerfall n negativ", "Fehler: n muss eine natürliche Zahl sein (0, 1, 2, 3, …)")
err("fakultaet", "fakultaet(2.5)", "Fehlerfall n keine ganze Zahl", "Fehler: n muss eine natürliche Zahl sein (0, 1, 2, 3, …)")

# ======================================================= binomial coefficient
for n, k in [(5, 2), (10, 0), (10, 10), (45, 6), (49, 6), (20, 10)]:
    add("binomialkoeff", f"binomialkoeff({n},{k})", tb("n!/(k!·(n-k)!)"),
        [num(None, ncr(n, k), EXACT_REL)])
err("binomialkoeff", "binomialkoeff(2,5)", "Fehlerfall k > n (n und k vertauscht)",
    "Fehler: k darf nicht größer als n sein (zuerst n, dann k eingeben)")
err("binomialkoeff", "binomialkoeff(5,-1)", "Fehlerfall k negativ", "Fehler: k muss eine natürliche Zahl sein (0, 1, 2, 3, …)")
err("binomialkoeff", "binomialkoeff(4.5,2)", "Fehlerfall n keine ganze Zahl",
    "Fehler: n muss eine natürliche Zahl sein (0, 1, 2, 3, …)")

# ======================================================= Laplace probability
add("laplace", "laplace(6,36)", tb("Augensumme 7 mit zwei Würfeln"), [num(None, F(6, 36))])
add("laplace", "laplace(1,8145060)", tb("Lotto-Sechser 6 aus 45"), [num(None, F(1, ncr(45, 6)))])
add("laplace", "laplace(0,6)", "Lehrbuch: Laplace: unmögliches Ereignis", [num(None, 0)])
add("laplace", "laplace(6,6)", "Lehrbuch: Laplace: sicheres Ereignis", [num(None, 1)])
add("laplace", "laplace(3,8)", "Lehrbuch: Laplace: 3 rote von 8 Kugeln", [{"equals": "3/8", "at": {}}])
err("laplace", "laplace(7,6)", "Fehlerfall g > m", "Fehler: g darf nicht größer als m sein (günstige ≤ mögliche Ausgänge)")
err("laplace", "laplace(1,0)", "Fehlerfall m = 0",
    "Fehler: m (mögliche Ausgänge) muss eine natürliche Zahl größer als 0 sein")
err("laplace", "laplace(1.5,6)", "Fehlerfall g keine ganze Zahl",
    "Fehler: g (günstige Ausgänge) muss eine natürliche Zahl sein (0, 1, 2, …)")


# ======================================================= addition rule
def add_checks(pa, pb, pab, pvb) -> list[dict]:
    pa, pb, pab, pvb = map(fr, (pa, pb, pab, pvb))
    assert pvb == pa + pb - pab
    return [num("P(A)", pa), num("P(B)", pb), num("P(A und B)", pab), num("P(A oder B)", pvb)]


add("additionssatz", "additionssatz(0.4,0.5,0.2,x)", tb("P(A oder B) gesucht"),
    add_checks(0.4, 0.5, 0.2, F(7, 10)))
add("additionssatz", "additionssatz(0.2,0.3,0,x)", tb("A, B unvereinbar"),
    add_checks(0.2, 0.3, 0, F(1, 2)))
add("additionssatz", "additionssatz(0.4,0.5,x,0.7)", tb("P(A und B) gesucht (umgeformt)"),
    add_checks(0.4, 0.5, F(1, 5), 0.7))
add("additionssatz", "additionssatz(x,0.5,0.2,0.7)", tb("P(A) gesucht (umgeformt)"),
    add_checks(F(2, 5), 0.5, 0.2, 0.7))
add("additionssatz", "additionssatz(0.4,x,0.2,0.7)", tb("P(B) gesucht (umgeformt)"),
    add_checks(0.4, F(1, 2), 0.2, 0.7))
add("additionssatz", "additionssatz(0.3,x,0,1)", tb("B = nicht A: P(nicht A) = 1 - P(A)"),
    add_checks(0.3, F(7, 10), 0, 1))
add("additionssatz", "additionssatz(1/3,1/3,x,2/3)", "Randfall Brüche: P(A und B) = 0 ohne Rundungsrest",
    add_checks(F(1, 3), F(1, 3), 0, F(2, 3)))
add("additionssatz", "additionssatz(30%,50%,15%,x)", "Lehrbuch: Additionssatz, Eingabe mit %",
    add_checks(F(3, 10), F(1, 2), F(3, 20), F(13, 20)))
err("additionssatz", "additionssatz(x,0.5,0.2,x)", "Fehlerfall zwei Unbekannte", E_X)
err("additionssatz", "additionssatz(0.4,0.5,0.2,0.7)", "Fehlerfall keine Unbekannte", E_X)
err("additionssatz", "additionssatz(1.2,0.5,0.2,x)", "Fehlerfall Wahrscheinlichkeit > 1", E_PROB)
err("additionssatz", "additionssatz(0.4,0.5,0.6,x)", "Fehlerfall P(A und B) > P(A)",
    "Fehler: widersprüchliche Angaben (P(A und B) darf nicht größer als P(A) oder P(B) sein)")
err("additionssatz", "additionssatz(0.8,0.7,0.2,x)", "Fehlerfall P(A oder B) wäre 1.3",
    "Fehler: widersprüchliche Angaben (Ergebnis liegt nicht zwischen 0 und 1)")


# ======================================================= multiplication rule
def mul_checks(pa, pba, pab) -> list[dict]:
    pa, pba, pab = map(fr, (pa, pba, pab))
    assert pab == pa * pba
    return [num("P(A)", pa), num("P(B|A)", pba), num("P(A und B)", pab)]


add("multiplsatz", "multiplsatz(0.4,0.25,x)", tb(), mul_checks(0.4, 0.25, F(1, 10)))
# urn 5 red / 3 blue, two draws without replacement; cross-check by counting all ordered pairs
pairs = [(a, b) for a in range(8) for b in range(8) if a != b]
assert F(sum(1 for a, b in pairs if a < 5 and b < 5), len(pairs)) == F(5, 14)
add("multiplsatz", "multiplsatz(5/8,4/7,x)", tb("Urne 5 rot/3 blau, rot-rot"),
    mul_checks(F(5, 8), F(4, 7), F(5, 14)))
add("multiplsatz", "multiplsatz(0.4,0.5,x)", tb("unabhängig: P(B|A) = P(B)"),
    mul_checks(0.4, 0.5, F(1, 5)))
add("multiplsatz", "multiplsatz(x,0.25,0.1)", tb("P(A) gesucht (umgeformt)"),
    mul_checks(F(2, 5), 0.25, 0.1))
add("multiplsatz", "multiplsatz(0.4,x,0.1)", tb("P(B|A) gesucht (umgeformt)"),
    mul_checks(0.4, F(1, 4), 0.1))
add("multiplsatz", "multiplsatz(0.5,x,0.5)", "Randfall P(B|A) = 1", mul_checks(0.5, 1, 0.5))
err("multiplsatz", "multiplsatz(x,0,0)", "Fehlerfall P(A) nicht bestimmt",
    "Fehler: bei P(B|A) = 0 und P(A und B) = 0 ist P(A) nicht bestimmt")
err("multiplsatz", "multiplsatz(0,x,0.1)", "Fehlerfall P(A) = 0, P(A und B) > 0",
    "Fehler: widersprüchliche Angaben (bei P(A) = 0 muss P(A und B) = 0 sein)")
err("multiplsatz", "multiplsatz(0.2,x,0.3)", "Fehlerfall P(B|A) wäre 1.5",
    "Fehler: widersprüchliche Angaben (P(A und B) darf nicht größer als P(A) oder P(B|A) sein)")
err("multiplsatz", "multiplsatz(x,x,0.1)", "Fehlerfall zwei Unbekannte", E_X)
err("multiplsatz", "multiplsatz(0.4,-0.25,x)", "Fehlerfall negative Wahrscheinlichkeit", E_PROB)

# ======================================================= conditional probability
add("bedingtew", "bedingtew(0.12,0.3)", tb(), [num(None, F(12, 100) / F(3, 10))])
add("bedingtew", "bedingtew(1/6,1/2)", tb("Sechs unter 'gerade'"),
    [num(None, F(1, 3))])
add("bedingtew", "bedingtew(0.3,0.3)", "Randfall A folgt aus B: P(A|B) = 1", [num(None, 1)])
add("bedingtew", "bedingtew(0,0.4)", "Randfall P(A und B) = 0", [num(None, 0)])
err("bedingtew", "bedingtew(0.1,0)", "Fehlerfall P(B) = 0",
    "Fehler: P(B) darf nicht 0 sein (B tritt nie ein, P(A|B) ist nicht definiert)")
err("bedingtew", "bedingtew(0.4,0.3)", "Fehlerfall P(A und B) > P(B)",
    "Fehler: widersprüchliche Angaben (P(A und B) darf nicht größer als P(B) sein)")
err("bedingtew", "bedingtew(-0.1,0.3)", "Fehlerfall negative Wahrscheinlichkeit", E_PROB)


# ======================================================= Bayes
def bayes_checks(pa, pba, pbna) -> list[dict]:
    pa, pba, pbna = map(fr, (pa, pba, pbna))
    pb = pa * pba + (1 - pa) * pbna
    # cross-check with a four-field table of 10^6 "cases"
    m = 10 ** 6
    ab, nab = pa * m * pba, (1 - pa) * m * pbna
    assert ab / (ab + nab) == pa * pba / pb
    return [num("P(nicht A)", 1 - pa), num("P(A und B)", pa * pba), num("P(nicht A und B)", (1 - pa) * pbna),
            num("P(B) totale W.", pb), num("P(A|B)", pa * pba / pb), num("P(nicht A|B)", (1 - pa) * pbna / pb)]


add("bayes", "bayes(0.01,0.95,0.02)", tb("Test: P(krank | positiv)"), bayes_checks(0.01, 0.95, 0.02))
add("bayes", "bayes(0.3,0.8,0.1)", tb(), bayes_checks(0.3, 0.8, 0.1))
add("bayes", "bayes(0.5,0.5,0.5)", tb("B unabhängig von A"), bayes_checks(0.5, 0.5, 0.5))
add("bayes", "bayes(1,0.7,0.2)", "Randfall P(A) = 1", bayes_checks(1, 0.7, 0.2))
err("bayes", "bayes(0,0.5,0)", "Fehlerfall P(B) = 0", "Fehler: P(B) = 0 (B tritt nie ein), P(A|B) ist nicht definiert")
err("bayes", "bayes(0.5,1.2,0.1)", "Fehlerfall Wahrscheinlichkeit > 1", E_PROB)


# ======================================================= two-way table (Vierfeldertafel)
def vft_checks(pa, pb, pab, independent: bool) -> list[dict]:
    pa, pb, pab = map(fr, (pa, pb, pab))
    # four cells from a population of 1000 cases (counting cross-check)
    cells = {("A", "B"): pab, ("nA", "B"): pb - pab, ("A", "nB"): pa - pab, ("nA", "nB"): 1 - pa - pb + pab}
    assert sum(cells.values()) == 1 and all(v >= 0 for v in cells.values())
    assert (pab == pa * pb) == independent
    out = [text("Ereignis", "A"), text("Ereignis", "nicht A", 3),
           num("B", cells[("A", "B")]), num("B", cells[("nA", "B")], col=3),
           num("nicht B", cells[("A", "nB")]), num("nicht B", cells[("nA", "nB")], col=3),
           num("Summe", cells[("A", "B")] + cells[("A", "nB")]), num("Summe", cells[("nA", "B")] + cells[("nA", "nB")], col=3),
           num("P(B)", pb), text("P(B)", "Summe Zeile B", 3),
           num("P(nicht B)", 1 - pb), boolean("unabhängig", independent)]
    out += [num("P(A|B)", pab / pb), text("P(A|B)", "= P(A und B)/P(B)", 3)] if pb else \
        [text("P(A|B)", "nicht definiert"), text("P(A|B)", "da P(B) = 0", 3)]
    out += [num("P(B|A)", pab / pa), text("P(B|A)", "= P(A und B)/P(A)", 3)] if pa else \
        [text("P(B|A)", "nicht definiert"), text("P(B|A)", "da P(A) = 0", 3)]
    return out


c = vft_checks(0.4, 0.5, 0.12, False)
c.append(text("unabhängig", "da P(A)·P(B) = 0.2 ≠ P(A und B)", 3))
add("vierfeldertafel", "vierfeldertafel(0.4,0.5,0.12)", tb("nicht unabhängig"), c)
c = vft_checks(0.4, 0.5, 0.2, True)
c.append(text("unabhängig", "da P(A und B) = P(A)·P(B)", 3))
add("vierfeldertafel", "vierfeldertafel(0.4,0.5,0.2)", tb("unabhängig"), c)
add("vierfeldertafel", "vierfeldertafel(0.3,0.5,0)", tb("P(nicht A) = 0.7; A, B unvereinbar"),
    vft_checks(0.3, 0.5, 0, False))
add("vierfeldertafel", "vierfeldertafel(0,0.5,0)", "Randfall P(A) = 0: P(B|A) nicht definiert",
    vft_checks(0, 0.5, 0, True))
add("vierfeldertafel", "vierfeldertafel(0.6,0.7,0.3)", "Randfall P(A oder B) = 1: P(nicht A und nicht B) = 0",
    vft_checks(0.6, 0.7, 0.3, False))
add("vierfeldertafel", "vierfeldertafel(1/2,1/3,1/6)", "Randfall Brüche: Würfel A = gerade, B = höchstens 2, unabhängig",
    vft_checks(F(1, 2), F(1, 3), F(1, 6), True))
err("vierfeldertafel", "vierfeldertafel(0.4,0.5,0.45)", "Fehlerfall P(A und B) > P(A)",
    "Fehler: widersprüchliche Angaben (P(A und B) darf nicht größer als P(A) oder P(B) sein)")
err("vierfeldertafel", "vierfeldertafel(0.8,0.7,0.2)", "Fehlerfall P(A oder B) wäre 1.3",
    "Fehler: widersprüchliche Angaben (P(A oder B) = P(A)+P(B)−P(A und B) wäre größer als 1)")
err("vierfeldertafel", "vierfeldertafel(1.1,0.5,0.2)", "Fehlerfall Wahrscheinlichkeit > 1", E_PROB)


# ======================================================= discrete random variable
def zv_checks(xs, ps) -> list[dict]:
    xs, ps = [fr(v) for v in xs], [fr(v) for v in ps]
    mu = sum(x * p for x, p in zip(xs, ps))
    var = sum((x - mu) ** 2 * p for x, p in zip(xs, ps))
    assert var == sum(x * x * p for x, p in zip(xs, ps)) - mu ** 2          # shift theorem (Steiner)
    return [num("Summe P(X=xi)", sum(ps)), num("μ = E(X)", mu), num("σ² = V(X)", var),
            num("σ = √V(X)", mp.sqrt(mp.mpf(var.numerator) / var.denominator))]


add("erwartungswert", "erwartungswert({0,1,2,3},{0.1,0.3,0.4,0.2})", tb(),
    zv_checks([0, 1, 2, 3], [0.1, 0.3, 0.4, 0.2]))
add("erwartungswert", "erwartungswert({1,2,3,4,5,6},{1/6,1/6,1/6,1/6,1/6,1/6})", tb("Würfel"),
    zv_checks([1, 2, 3, 4, 5, 6], [F(1, 6)] * 6))
add("erwartungswert", "erwartungswert({-2,0,5},{0.5,0.3,0.2})", tb("μ = 0"),
    zv_checks([-2, 0, 5], [0.5, 0.3, 0.2]))
add("erwartungswert", "erwartungswert({5},{1})", "Randfall ein sicherer Wert: σ = 0", zv_checks([5], [1]))
err("erwartungswert", "erwartungswert({0,1,2},{0.2,0.3,0.4})", tb("Summe 0.9"),
    "Fehler: die Summe der Wahrscheinlichkeiten ist 0.9, sie muss 1 sein (Brüche wie 1/6 genau eingeben)")
err("erwartungswert", "erwartungswert({0,1,2},{0.5,0.5})", "Fehlerfall verschieden lange Listen",
    "Fehler: Werteliste und Wahrscheinlichkeitsliste müssen gleich lang sein")
err("erwartungswert", "erwartungswert({0,1,2},{0.5,0.7,-0.2})", "Fehlerfall negative Wahrscheinlichkeit", E_PROB)
err("erwartungswert", "erwartungswert(5,1)", "Fehlerfall keine Liste", "Fehler: die Werte müssen eine Liste sein, z. B. {0,1,2}")


# ======================================================= binomial distribution
def bin_checks(n, p, k) -> list[dict]:
    p = fr(p)
    pk = binom_pmf(n, p, k)
    le, lt = binom_range(n, p, 0, k), binom_range(n, p, 0, k - 1)
    ge, gt = binom_range(n, p, k, n), binom_range(n, p, k + 1, n)
    assert le + gt == 1 and lt + ge == 1 and le - lt == pk
    if 0 < p < 1:
        assert abs(float(pk) - st.binom.pmf(k, n, float(p))) < 1e-12
    var = n * p * (1 - p)
    return [num("P(X=k)", pk), num("P(X≤k)", le), num("P(X<k)", lt), num("P(X≥k)", ge), num("P(X>k)", gt),
            num("μ = n·p", n * p), num("σ² = n·p·(1-p)", var), num("σ", mp.sqrt(mp.mpf(var.numerator) / var.denominator))]


for n, p, k in [(10, 0.3, 3), (20, 0.5, 10), (50, 0.02, 0), (8, "1/6", 2), (5, 0, 0), (5, 1, 5), (12, 0.25, 12)]:
    pv = F(1, 6) if p == "1/6" else p
    add("binomialvert", f"binomialvert({n},{p},{k})", tb(), bin_checks(n, pv, k))
add("binomialvert", "binomialvert(5,0,2)", "Randfall p = 0, k > 0", bin_checks(5, 0, 2))
add("binomialvert", "binomialvert(5,1,3)", "Randfall p = 1, k < n", bin_checks(5, 1, 3))
err("binomialvert", "binomialvert(10,0.3,11)", "Fehlerfall k > n", "Fehler: k darf nicht größer als n sein")
err("binomialvert", "binomialvert(0,0.5,0)", "Fehlerfall n = 0",
    "Fehler: n (Anzahl der Versuche) muss eine natürliche Zahl ≥ 1 sein")
err("binomialvert", "binomialvert(10,1.5,3)", "Fehlerfall p > 1", "Fehler: p muss zwischen 0 und 1 liegen (z. B. 0.3 oder 30%)")
err("binomialvert", "binomialvert(10,0.3,2.5)", "Fehlerfall k keine ganze Zahl",
    "Fehler: k muss eine natürliche Zahl sein (0, 1, 2, …)")

add("binomialbereich", "binomialbereich(10,0.3,2,5)", tb("P(2 ≤ X ≤ 5)"),
    [num(None, binom_range(10, F(3, 10), 2, 5))])
v = binom_range(10, F(3, 10), 1, 10)
assert v == 1 - F(7, 10) ** 10
add("binomialbereich", "binomialbereich(10,0.3,1,10)", tb("P(X ≥ 1) = 1-(1-p)^n"), [num(None, v)])
add("binomialbereich", "binomialbereich(10,0.3,3,3)", tb("P(X = 3)"),
    [num(None, binom_pmf(10, F(3, 10), 3))])
add("binomialbereich", "binomialbereich(10,0.3,0,10)", "Randfall alle Werte: 1", [num(None, 1)])
add("binomialbereich", "binomialbereich(5,0,0,2)", "Randfall p = 0", [num(None, 1)])
add("binomialbereich", "binomialbereich(5,1,0,4)", "Randfall p = 1", [num(None, 0)])
add("binomialbereich", "binomialbereich(100,0.5,40,60)", "Lehrbuch: Binomialverteilung n = 100",
    [num(None, binom_range(100, F(1, 2), 40, 60))])
err("binomialbereich", "binomialbereich(10,0.3,5,2)", "Fehlerfall k1 > k2",
    "Fehler: k1 darf nicht größer als k2 sein (zuerst untere, dann obere Grenze)")
err("binomialbereich", "binomialbereich(10,0.3,2,11)", "Fehlerfall k2 > n", "Fehler: k2 darf nicht größer als n sein")
err("binomialbereich", "binomialbereich(10,0.3,-1,5)", "Fehlerfall k1 negativ",
    "Fehler: k1 und k2 müssen natürliche Zahlen sein (0, 1, 2, …)")


def min_n(p, pw) -> int:
    p, pw = fr(p), fr(pw)
    n = 1
    while 1 - (1 - p) ** n < pw:
        n += 1
    return n


assert min_n(0.3, 0.95) == 9 and abs(math.log(0.05) / math.log(0.7) - 8.39905444568761) < 1e-12
add("binomialminn", "binomialminn(0.3,0.95)", tb("n ≥ 8.399 → 9"), [num(None, min_n(0.3, 0.95))])
add("binomialminn", "binomialminn(0.5,0.75)", "Randfall Grenze genau erreicht: 1-0.5^2 = 0.75", [num(None, min_n(0.5, 0.75))])
add("binomialminn", "binomialminn(0.5,0.5)", "Randfall n = 1 reicht genau", [num(None, min_n(0.5, 0.5))])
add("binomialminn", "binomialminn(1/6,0.9)", "Lehrbuch: Binomialverteilung: mindestens eine Sechs mit 90 %", [num(None, min_n(F(1, 6), 0.9))])
add("binomialminn", "binomialminn(0.01,0.99)", "Lehrbuch: Binomialverteilung: seltenes Ereignis", [num(None, min_n(0.01, 0.99))])
add("binomialminn", "binomialminn(1,0.99)", "Randfall p = 1", [num(None, 1)])


def min_n_big(p, pw) -> int:
    """Same as min_n for huge n: closed form at 50 digits, then the two defining inequalities checked."""
    with mp.workdps(50):
        pp, ww = M(p), M(pw)
        n = int(mp.ceil(mp.log(1 - ww) / mp.log(1 - pp)))
        assert 1 - (1 - pp) ** n >= ww and 1 - (1 - pp) ** (n - 1) < ww
    return n


add("binomialminn", "binomialminn(10^(-12),0.9)", "Randfall sehr kleines p, n ≈ 2.3·10^12", [num(None, min_n_big(F(1, 10 ** 12), 0.9))])
err("binomialminn", "binomialminn(10^(-13),0.9)", "Fehlerfall p unter der Rechengenauigkeit",
    "Fehler: p ist zu klein für die Rechengenauigkeit (p muss mindestens 10^-12 sein)")
err("binomialminn", "binomialminn(0,0.9)", "Fehlerfall p = 0",
    "Fehler: p muss größer als 0 und höchstens 1 sein (z. B. 0.3 oder 30%)")
err("binomialminn", "binomialminn(0.3,1)", "Fehlerfall Pmin = 1",
    "Fehler: Pmin muss größer als 0 und kleiner als 1 sein (z. B. 0.95 oder 95%)")

# ======================================================= normal distribution
CDF_CASES = [(100, 15, 115), (100, 15, 130), (50, 5, 42.5), (0, 1, 0), (3.2, 0.4, 3.5)]
for mu, sig, x1 in CDF_CASES:
    m, s = mp.mpf(fr(mu).numerator) / fr(mu).denominator, mp.mpf(fr(sig).numerator) / fr(sig).denominator
    xx = mp.mpf(fr(x1).numerator) / fr(x1).denominator
    le, ge = norm_cdf(xx, m, s), norm_sf(xx, m, s)
    assert abs(le + ge - 1) < mp.mpf(10) ** -30
    assert abs(mp.quad(lambda t: norm_pdf(t, m, s), [-mp.inf, xx]) - le) < mp.mpf(10) ** -20      # F is the integral of the density f
    add("normalbis", f"normalbis({mu},{sig},{x1})", tb("P(X ≤ x1)"), [num(None, le)])
    add("normalab", f"normalab({mu},{sig},{x1})", tb("P(X ≥ x1) = 1 - F(x1)"), [num(None, ge)])
    add("normalinfo", f"normalinfo({mu},{sig},{x1})", tb(),
        [num("z = (x1-μ)/σ", (fr(x1) - fr(mu)) / fr(sig)), num("P(X≤x1)", le), num("P(X≥x1)", ge),
         num("Dichte f(x1)", norm_pdf(xx, m, s))])
    add("zwert", f"zwert({x1},{mu},{sig})", tb("z = (x-μ)/σ"), [num(None, (fr(x1) - fr(mu)) / fr(sig))])
add("normalbis", "normalbis(100,15,40)", "Lehrbuch: Normalverteilung: kleine Wahrscheinlichkeit (z = -4)", [num(None, norm_cdf(40, 100, 15))])
add("normalab", "normalab(100,15,190)", "Lehrbuch: Normalverteilung: kleine Wahrscheinlichkeit (z = 6)", [num(None, norm_sf(190, 100, 15))])
err("normalbis", "normalbis(100,0,115)", "Fehlerfall σ = 0", E_SIG)
err("normalab", "normalab(100,-15,115)", "Fehlerfall σ negativ", E_SIG)
err("normalinfo", "normalinfo(100,0,115)", "Fehlerfall σ = 0", E_SIG)
err("zwert", "zwert(115,100,0)", "Fehlerfall σ = 0", E_SIG)

for mu, sig, a, b in [(100, 15, 85, 115), (100, 15, 90, 120), (50, 5, 45, 52), (100, 15, 70, 130)]:
    add("normalvert", f"normalvert({mu},{sig},{a},{b})", tb("P(a ≤ X ≤ b) = F(b) - F(a)"),
        [num(None, norm_cdf(b, mu, sig) - norm_cdf(a, mu, sig))])
add("normalvert", "normalvert(100,15,115,115)", "Randfall a = b: Wahrscheinlichkeit 0", [num(None, 0)])
err("normalvert", "normalvert(100,15,115,85)", "Fehlerfall a > b",
    "Fehler: a darf nicht größer als b sein (zuerst untere, dann obere Grenze)")
err("normalvert", "normalvert(100,-15,85,115)", "Fehlerfall σ negativ", E_SIG)

for mu, sig, p in [(100, 15, 0.9), (50, 5, 0.025)]:
    add("normalquantil", f"normalquantil({mu},{sig},{p})", tb("x = μ + z·σ"), [num(None, mu + z_of(p) * sig)])
add("normalquantil", "normalquantil(100,15,0.5)", "Randfall p = 0.5: x = μ", [num(None, 100)])
add("normalquantil", "normalquantil(0,1,0.95)", "Lehrbuch: Tabelle: z ≈ 1.645 (gerundet gedruckt)",
    [{"value": 1.645, "tol": "abs 0.0005"}])
err("normalquantil", "normalquantil(100,15,1)", "Fehlerfall p = 1", E_P01)
err("normalquantil", "normalquantil(100,15,0)", "Fehlerfall p = 0", E_P01)
err("normalquantil", "normalquantil(100,0,0.9)", "Fehlerfall σ = 0", E_SIG)

for P, printed in [(0.9, 1.645), (0.95, 1.960), (0.99, 2.576)]:
    z = z_of((1 + fr(P)) / 2)
    assert abs(2 * Phi(z) - 1 - mp.mpf(fr(P).numerator) / fr(P).denominator) < mp.mpf(10) ** -30
    add("normalsymm", f"normalsymm(0,1,{P})", tb(f"P(-z ≤ Z ≤ z) = {P}"),
        [num("z", z), num("untere Grenze", -z), num("obere Grenze", z)])
    add("normalsymm", f"normalsymm(0,1,{P})", f"Lehrbuch: Tabelle gedruckt: z ≈ {printed:.3f}",
        [{"label": "z", "value": printed, "tol": "abs 0.0005"}])
z = z_of(F(975, 1000))
add("normalsymm", "normalsymm(100,15,0.95)", "Lehrbuch: symmetrischer Bereich um μ",
    [num("z", z), num("untere Grenze", 100 - z * 15), num("obere Grenze", 100 + z * 15)])
add("normalsymm", "normalsymm(100,15,0.6826894921370859)", tb("1σ-Umgebung rückwärts"),
    [{"label": "untere Grenze", "value": 85.0, "tol": "abs 1e-7"}, {"label": "obere Grenze", "value": 115.0, "tol": "abs 1e-7"}])
err("normalsymm", "normalsymm(100,15,1)", "Fehlerfall P = 1",
    "Fehler: P muss zwischen 0 und 1 liegen (0 und 1 selbst sind nicht erlaubt)")
err("normalsymm", "normalsymm(100,0,0.9)", "Fehlerfall σ = 0", E_SIG)


def ngl_checks(mu, sig, x1, p) -> list[dict]:
    mu, sig, x1, p = (mp.mpf(fr(v).numerator) / fr(v).denominator if not isinstance(v, mp.mpf) else v
                      for v in (mu, sig, x1, p))
    assert abs(norm_cdf(x1, mu, sig) - p) < mp.mpf(10) ** -25
    return [num("μ", mu), num("σ", sig), num("x1", x1), num("p = P(X≤x1)", p), num("z = (x1-μ)/σ", (x1 - mu) / sig)]


add("normalgl", "normalgl(100,x,110,0.9)", tb("σ = (x1-μ)/z"),
    ngl_checks(100, (110 - 100) / z_of(0.9), 110, 0.9))
add("normalgl", "normalgl(x,15,110,0.9)", "Lehrbuch: Normalverteilung: μ gesucht, μ = x1 - z·σ",
    ngl_checks(110 - z_of(0.9) * 15, 15, 110, 0.9))
add("normalgl", "normalgl(100,15,x,0.9)", tb("x1 gesucht"),
    ngl_checks(100, 15, 100 + z_of(0.9) * 15, 0.9))
add("normalgl", "normalgl(100,15,115,x)", tb("p gesucht"),
    ngl_checks(100, 15, 115, norm_cdf(115, 100, 15)))
add("normalgl", "normalgl(50,x,40,0.025)", tb("σ gesucht, p < 0.5"),
    ngl_checks(50, (40 - 50) / z_of(0.025), 40, 0.025))
err("normalgl", "normalgl(x,x,110,0.9)", "Fehlerfall zwei Unbekannte", E_X)
err("normalgl", "normalgl(100,x,100,0.5)", "Fehlerfall p = 0.5, σ nicht bestimmt",
    "Fehler: bei p = 0.5 ist x1 = μ, σ ist dadurch nicht bestimmt")
err("normalgl", "normalgl(100,x,90,0.9)", "Fehlerfall x1 auf der falschen Seite von μ",
    "Fehler: kein σ > 0 möglich (für p > 0.5 muss x1 > μ sein, für p < 0.5 muss x1 < μ sein)")
err("normalgl", "normalgl(100,-15,110,x)", "Fehlerfall σ negativ", E_SIG)
err("normalgl", "normalgl(100,15,x,1)", "Fehlerfall p = 1", E_P01)

for z in [0, 1, 1.96, 1.5, -1.5, 2.576]:
    add("phi", f"phi({z})", tb("Φ(z) = P(Z ≤ z)"), [num(None, Phi(fr(z).numerator / mp.mpf(fr(z).denominator)))])
add("phi", "1-phi(1.5)", tb("Φ(-z) = 1 - Φ(z)"), [num(None, Phi(mp.mpf(-1.5)))])
add("phi", "2*phi(1)-1", tb("P(-z ≤ Z ≤ z) = 2·Φ(z) - 1"), [num(None, 2 * Phi(1) - 1)])
add("phi", "phi(-6)", "Randfall sehr kleine Wahrscheinlichkeit", [num(None, Phi(-6))])

for p, printed in [(0.95, 1.645), (0.975, 1.960), (0.995, 2.576)]:
    add("phiinvers", f"phiinvers({p})", tb("z = z(1-α/2)"), [num(None, z_of(p))])
    add("phiinvers", f"phiinvers({p})", f"Lehrbuch: Tabelle gedruckt: z ≈ {printed:.3f}", [{"value": printed, "tol": "abs 0.0005"}])
add("phiinvers", "phiinvers(0.5)", "Randfall p = 0.5: z = 0", [num(None, 0)])
add("phiinvers", "phiinvers(0.1)", "Lehrbuch: Standardnormalverteilung, p < 0.5: z negativ", [num(None, z_of(0.1))])
err("phiinvers", "phiinvers(0)", "Fehlerfall p = 0", E_P01)
err("phiinvers", "phiinvers(1.2)", "Fehlerfall p > 1", E_P01)
add("zwert", "zwert(85,100,15)", "Lehrbuch: z = (x-μ)/σ: x unter μ", [num(None, -1)])


def sigma_checks(mu, sig) -> list[dict]:
    out = []
    for k, lab in [(1, "P(μ-σ≤X≤μ+σ)"), (2, "P(μ-2σ≤X≤μ+2σ)"), (3, "P(μ-3σ≤X≤μ+3σ)")]:
        s = "σ" if k == 1 else f"{k}σ"
        out += [num(f"μ-{s}", fr(mu) - k * fr(sig)), num(f"μ+{s}", fr(mu) + k * fr(sig)),
                num(lab, norm_cdf(mu + k * sig, mu, sig) - norm_cdf(mu - k * sig, mu, sig))]
    return out


add("sigmaumgebung", "sigmaumgebung(100,15)", tb(), sigma_checks(100, 15))
add("sigmaumgebung", "sigmaumgebung(0,1)", "Lehrbuch: gedruckt: 0,683 / 0,954 / 0,997",
    [{"label": "P(μ-σ≤X≤μ+σ)", "value": 0.683, "tol": "abs 0.0005"},
     {"label": "P(μ-2σ≤X≤μ+2σ)", "value": 0.954, "tol": "abs 0.0005"},
     {"label": "P(μ-3σ≤X≤μ+3σ)", "value": 0.997, "tol": "abs 0.0005"}])
add("sigmaumgebung", "sigmaumgebung(3.2,0.4)", "Lehrbuch: σ-Umgebungen, Dezimalzahlen", sigma_checks(3.2, 0.4))
err("sigmaumgebung", "sigmaumgebung(100,0)", "Fehlerfall σ = 0", E_SIG)


# ======================================================= scatter range, confidence interval
def interval_checks(centre, sd, n, ga, t_df=None) -> list[dict]:
    al = alpha_of(ga)
    q = t_of(1 - al / 2, t_df) if t_df else z_of(1 - al / 2)
    h = q * M(sd) / mp.sqrt(n) if n else q * M(sd)
    c = M(centre)
    out = [num("γ = 1-α", 1 - al), num("α", al)]
    if t_df:
        out += [num("f = n-1", t_df), num("t(1-α/2)", q)]
    else:
        out += [num("z(1-α/2)", q)]
    return out + [num("untere Grenze", c - h), num("obere Grenze", c + h), num("halbe Breite", h)]


for mu, sig, al in [(100, 15, 0.05), (500, 8, 0.01), (20, 0.5, 0.1)]:
    ga = 1 - fr(al)
    add("streubereich", f"streubereich({mu},{sig},{float(ga)})", tb("μ ± z·σ"),
        interval_checks(mu, sig, 0, ga))
add("streubereich", "streubereich(100,15,0.05)", tb("α statt γ eingegeben"),
    interval_checks(100, 15, 0, 0.05))
add("streubereich", "streubereich(100,15,95%)", tb("γ mit % eingegeben"),
    interval_checks(100, 15, 0, 0.95))
add("streubereich", "streubereich(100,15,0.95)", tb("Handrechnung mit Tabellenwert z ≈ 1.96"),
    [{"label": "untere Grenze", "value": 70.6, "tol": "abs 0.001"}, {"label": "obere Grenze", "value": 129.4, "tol": "abs 0.001"}])
err("streubereich", "streubereich(100,15,1)", "Fehlerfall γ = 1", E_GAMMA)
err("streubereich", "streubereich(100,15,0)", "Fehlerfall γ = 0", E_GAMMA)
err("streubereich", "streubereich(100,0,0.95)", "Fehlerfall σ = 0", E_SIG)

for mu, sig, n, al in [(100, 15, 25, 0.05), (500, 8, 10, 0.01)]:
    add("streubereichmw", f"streubereichmw({mu},{sig},{n},{float(1 - fr(al))})", tb("μ ± z·σ/√n"),
        interval_checks(mu, sig, n, 1 - fr(al)))
add("streubereichmw", "streubereichmw(100,15,1,0.95)", "Randfall n = 1: wie Einzelwert", interval_checks(100, 15, 1, 0.95))
add("streubereichmw", "streubereichmw(100,15,25,0.05)", tb("α statt γ eingegeben"),
    interval_checks(100, 15, 25, 0.05))
err("streubereichmw", "streubereichmw(100,15,0,0.95)", "Fehlerfall n = 0",
    "Fehler: n (Stichprobenumfang) muss eine natürliche Zahl ≥ 1 sein")
err("streubereichmw", "streubereichmw(100,15,2.5,0.95)", "Fehlerfall n keine ganze Zahl",
    "Fehler: n (Stichprobenumfang) muss eine natürliche Zahl ≥ 1 sein")
err("streubereichmw", "streubereichmw(100,15,25,1.5)", "Fehlerfall γ > 1", E_GAMMA)

for xq, sig, n, al in [(50.3, 2, 16, 0.05), (50.3, 2, 16, 0.01), (1012, 25, 40, 0.1)]:
    add("konfintervall", f"konfintervall({xq},{sig},{n},{float(1 - fr(al))})", tb("xquer ± z·σ/√n"),
        interval_checks(xq, sig, n, 1 - fr(al)))
add("konfintervall", "konfintervall(50.3,2,16,0.05)", tb("α statt γ eingegeben"),
    interval_checks(50.3, 2, 16, 0.05))
err("konfintervall", "konfintervall(50.3,0,16,0.95)", "Fehlerfall σ = 0", E_SIG)
err("konfintervall", "konfintervall(50.3,2,0,0.95)", "Fehlerfall n = 0",
    "Fehler: n (Stichprobenumfang) muss eine natürliche Zahl ≥ 1 sein")
err("konfintervall", "konfintervall(50.3,2,16,-0.95)", "Fehlerfall γ negativ", E_GAMMA)

for xq, s, n, al in [(50.3, 2, 16, 0.05), (50.3, 2, 16, 0.01), (7.42, 0.35, 5, 0.05)]:
    add("konfintervallt", f"konfintervallt({xq},{s},{n},{float(1 - fr(al))})", tb("xquer ± t·s/√n"),
        interval_checks(xq, s, n, 1 - fr(al), n - 1))
add("konfintervallt", "konfintervallt(10,1,2,0.95)", "Randfall n = 2 (f = 1)", interval_checks(10, 1, 2, 0.95, 1))
err("konfintervallt", "konfintervallt(50.3,2,1,0.95)", "Fehlerfall n = 1 (f = 0)",
    "Fehler: n (Stichprobenumfang) muss eine natürliche Zahl ≥ 2 sein")
err("konfintervallt", "konfintervallt(50.3,0,16,0.95)", "Fehlerfall s = 0", "Fehler: s muss größer als 0 sein")
err("konfintervallt", "konfintervallt(50.3,2,16,1)", "Fehlerfall γ = 1", E_GAMMA)


def liste_checks(data, ga) -> list[dict]:
    d = [fr(v) for v in data]
    n = len(d)
    xq = sum(d) / n
    s2 = sum((v - xq) ** 2 for v in d) / (n - 1)
    s = mp.sqrt(mp.mpf(s2.numerator) / s2.denominator)
    al = alpha_of(ga)
    t = t_of(1 - al / 2, n - 1)
    h = t * s / mp.sqrt(n)
    c = mp.mpf(xq.numerator) / xq.denominator
    return [num("n", n), num("Mittelwert", xq), num("Std.abw. s(n-1)", s), num("γ = 1-α", 1 - al), num("α", al),
            num("f = n-1", n - 1), num("t(1-α/2)", t), num("untere Grenze", c - h), num("obere Grenze", c + h),
            num("halbe Breite", h)]


L1 = [10.2, 9.8, 10.5, 10.1, 9.9, 10.4, 10.0, 10.3]
LS = "{" + ",".join(str(v) for v in L1) + "}"
add("konfintliste", f"konfintliste({LS},0.95)", tb(), liste_checks(L1, 0.95))
add("konfintliste", f"konfintliste({LS},0.05)", tb("α statt γ eingegeben"), liste_checks(L1, 0.05))
add("konfintliste", "konfintliste({7,9},0.9)", "Randfall n = 2", liste_checks([7, 9], 0.9))
add("konfintliste", "konfintliste({7.1,7.6,7.3,7.9,7.2},0.99)", "Lehrbuch: Konfidenzintervall 99 %", liste_checks([7.1, 7.6, 7.3, 7.9, 7.2], 0.99))
err("konfintliste", "konfintliste({5},0.95)", "Fehlerfall nur ein Wert", "Fehler: mindestens 2 Werte nötig")
err("konfintliste", "konfintliste({3,3,3},0.95)", "Fehlerfall alle Werte gleich",
    "Fehler: alle Werte sind gleich (s = 0), kein Konfidenzintervall möglich")
err("konfintliste", "konfintliste(5,0.95)", "Fehlerfall keine Liste", "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}")
err("konfintliste", f"konfintliste({LS},1)", "Fehlerfall γ = 1", E_GAMMA)


def n_needed(sig, b, ga) -> int:
    al = alpha_of(ga)
    z = z_of(1 - al / 2)
    r = (z * M(sig) / M(b)) ** 2
    n = int(mp.ceil(r))
    # brute-force check: n is the smallest sample size whose half width z·σ/√n is ≤ b
    assert z * M(sig) / mp.sqrt(n) <= M(b)
    assert n == 1 or M(b) < z * M(sig) / mp.sqrt(n - 1)
    return n


assert n_needed(2, 0.5, 0.95) == 62
add("stichprobenumf", "stichprobenumf(2,0.5,0.95)", tb("n ≥ 61.46 → 62"), [num(None, 62)])
add("stichprobenumf", "stichprobenumf(2,0.5,0.05)", tb("α statt γ eingegeben"), [num(None, 62)])
add("stichprobenumf", "stichprobenumf(15,2,0.99)", "Lehrbuch: Konfidenzintervall 99 %", [num(None, n_needed(15, 2, 0.99))])
add("stichprobenumf", "stichprobenumf(1,10,0.9)", "Randfall n = 1 genügt", [num(None, n_needed(1, 10, 0.9))])
err("stichprobenumf", "stichprobenumf(2,0,0.95)", "Fehlerfall Breite 0", "Fehler: die halbe Breite b muss größer als 0 sein")
err("stichprobenumf", "stichprobenumf(0,0.5,0.95)", "Fehlerfall σ = 0", E_SIG)
err("stichprobenumf", "stichprobenumf(2,0.5,1)", "Fehlerfall γ = 1", E_GAMMA)

for f, p in [(7, 0.975), (15, 0.975), (9, 0.95), (24, 0.995), (4, 0.975), (29, 0.975)]:
    add("tquantil", f"tquantil({p},{f})", tb("t(f;1-α/2)"), [num(None, t_of(p, f))])
add("tquantil", "tquantil(0.025,11)", "Rechner-Anzeige invt(0.025,11) = -2.20099",
    [num(None, t_of(0.025, 11))])
add("tquantil", "tquantil(0.5,3)", "Randfall p = 0.5: t = 0", [num(None, 0)])
add("tquantil", "tquantil(0.975,1)", "Randfall f = 1", [num(None, t_of(0.975, 1))])
err("tquantil", "tquantil(1,15)", "Fehlerfall p = 1", E_P01)
err("tquantil", "tquantil(0.975,0)", "Fehlerfall f = 0", "Fehler: f (Freiheitsgrade) muss eine natürliche Zahl ≥ 1 sein")
err("tquantil", "tquantil(0.975,2.5)", "Fehlerfall f keine ganze Zahl",
    "Fehler: f (Freiheitsgrade) muss eine natürliche Zahl ≥ 1 sein")


def main() -> None:
    out = Path(__file__).with_name("p11_wahrscheinlichkeit.json")
    lines = ["  " + json.dumps(v, ensure_ascii=False) for v in VECTORS]
    out.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors written to {out}")
    for fn, c in sorted(counts.items()):
        print(f"  {fn}: {c}")
    assert all(math.isfinite(c["value"]) for v in VECTORS for c in v["checks"] if "value" in c)
    assert len(counts) == 30 and min(counts.values()) >= 4


if __name__ == "__main__":
    main()
