#!/usr/bin/env python3
"""Independent expected values for package p10_statistik (descriptive statistics, regression).

Run this script to (re)write ``p10_statistik.json`` next to it:

    .venv/bin/python tests/vectors/p10_statistik_expected.py

Nothing here calls the Basic emulator.  Every expected number is computed from the
usual textbook formulas with exact fractions, mpmath (40 digits), the Python
``statistics`` module, numpy and scipy, and wherever possible by a route that
differs from the one the Basic code takes:

* quartiles: the school definition (at least 25 % of the values are <= q1 and at
  the same time at least 75 % are >= q1; likewise for q3) is applied by brute
  force - every value between the data points is tested by counting - and the
  midpoint of the admissible interval is taken (the Basic code uses index formulas);
  the "halves" quartiles use statistics.median of the halves;
* frequency tables: the table is expanded into the raw list and the raw-list
  routine is used (the Basic code works with cumulative frequencies);
* geometric mean: exp(mean(ln x)) with mpmath (the Basic code multiplies
  n-th roots); cross-checked with scipy.stats.gmean;
* linear regression: exact fractions with the solution of the normal equations,
  k = (n*Z - X*Y)/(n*Q - X^2), d = (Q*Y - X*Z)/(n*Q - X^2) with X = sum x,
  Y = sum y, Q = sum x^2, Z = sum x*y (the Basic code uses the deviation form
  k = s_xy/s_xx, d = ybar - k*xbar); cross-checked with scipy.stats.linregress
  and the deviation form;
* exponential / power regression: least-squares line on (x, ln y) resp.
  (log10 x, log10 y) in 40-digit mpmath arithmetic via the normal equations,
  cross-checked with numpy.polyfit in double precision;
* Fehlerquadratsumme: exact fractions; symbolic F(k,d) with sympy.expand.

Cases: standard textbook data sets and exercises (growth and decay data,
interest factors, sterilisation stages) plus own edge and error cases.
"""
from __future__ import annotations

import json
import math
import statistics
from fractions import Fraction as F
from pathlib import Path

import mpmath as mp
import numpy as np
import scipy.stats as st
import sympy as sp

mp.mp.dps = 40

REL = "rel 1e-9"
ABS = "abs 1e-9"

VECTORS: list[dict] = []

S_GEO = "nur wenn alle Werte > 0"
S_RY = "nicht definiert (alle y gleich)"


# ----------------------------------------------------------------- helpers
def fr(v) -> F:
    """Exact fraction of an int, a Fraction or a decimal text/float as typed (e.g. 2.1 -> 21/10)."""
    if isinstance(v, F):
        return v
    return F(str(v))


def ctext(v) -> str:
    """Number as the user types it (decimal text kept as typed)."""
    if isinstance(v, F):
        return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"
    if isinstance(v, float):
        s = repr(v)
        return s[:-2] if s.endswith(".0") else s
    return str(v)


def calc_list(values) -> str:
    return "{" + ",".join(ctext(v) for v in values) + "}"


def num(label: str | None, value, tol: str | None = None) -> dict:
    v = float(value)
    chk = {"value": v, "tol": tol or (ABS if abs(v) < 1e-6 else REL)}
    if label is not None:
        chk = {"label": label, **chk}
    return chk


def text(label: str, s: str) -> dict:
    return {"label": label, "string": s}


def add(fn: str, call: str, source: str, checks: list[dict]) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": checks})


def err(fn: str, call: str, source: str = "Fehlerfall", message: str | None = None) -> None:
    add(fn, call, source, [{"string": message} if message else {"startswith": "Fehler: "}])


def msqrt(q: F):
    return mp.sqrt(mp.mpf(q.numerator) / q.denominator)


def mpf(q: F):
    return mp.mpf(q.numerator) / q.denominator


# ------------------------------------------------- raw-list statistics
def school_quartile_interval(data: list[F], p: F) -> tuple[F, F]:
    """All q with  #(x <= q) >= p*n  and  #(x >= q) >= (1-p)*n  (school definition), found by brute force over the
    data values and the midpoints between them; returns the closed interval [lo, hi] of admissible q."""
    n = len(data)
    xs = sorted(set(data))
    cands = list(xs) + [(a + b) / 2 for a, b in zip(xs, xs[1:])]
    ok = [q for q in cands
          if sum(1 for x in data if x <= q) >= p * n and sum(1 for x in data if x >= q) >= (1 - p) * n]
    assert ok, "the school definition always admits at least one value"
    lo, hi = min(ok), max(ok)
    # the admissible set is an interval: every candidate between lo and hi must be admissible
    assert all(q in ok for q in cands if lo <= q <= hi)
    return lo, hi


def school_quartiles(data: list[F]) -> dict:
    q1lo, q1hi = school_quartile_interval(data, F(1, 4))
    q3lo, q3hi = school_quartile_interval(data, F(3, 4))
    return {"q1": (q1lo + q1hi) / 2, "q3": (q3lo + q3hi) / 2, "q1lo": q1lo, "q1hi": q1hi, "q3lo": q3lo, "q3hi": q3hi}


def halves(data: list[F]) -> tuple[F, F]:
    """Median of the lower / upper half; for odd n the median itself belongs to neither half."""
    s = sorted(data)
    h = len(s) // 2
    return F(statistics.median(s[:h])), F(statistics.median(s[len(s) - h:]))


def school_median(data: list[F]) -> F:
    s = sorted(data)
    n = len(s)
    return s[(n + 1) // 2 - 1] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def raw_stats(data: list[F]) -> dict:
    n = len(data)
    mean = sum(data, F(0)) / n
    ssq = sum(((x - mean) ** 2 for x in data), F(0))
    out = {"n": n, "mean": mean, "median": school_median(data), "min": min(data), "max": max(data),
           "var": ssq / n, "sd": msqrt(ssq / n), "var1": ssq / (n - 1), "sd1": msqrt(ssq / (n - 1))}
    assert out["median"] == F(statistics.median(data))
    assert abs(float(out["var1"]) - statistics.variance([float(x) for x in data])) < 1e-9 * (1 + float(out["var1"]))
    assert abs(float(out["var"]) - statistics.pvariance([float(x) for x in data])) < 1e-9 * (1 + float(out["var"]))
    out.update(school_quartiles(data))
    if min(data) > 0:
        g = mp.e ** (mp.fsum(mp.log(mpf(x)) for x in data) / n)
        assert abs(float(g) - st.gmean([float(x) for x in data])) < 1e-12 * float(g)
        out["geo"] = g
    else:
        out["geo"] = None
    return out


def stat_checks(s: dict) -> list[dict]:
    rows = [num("n", s["n"]), num("arithm. Mittel", s["mean"])]
    rows.append(text("geom. Mittel", S_GEO) if s["geo"] is None else num("geom. Mittel", s["geo"]))
    rows += [num("Median", s["median"]), num("Quartil q1", s["q1"]), num("Quartil q3", s["q3"]),
             num("Minimum", s["min"]), num("Maximum", s["max"]), num("Spannweite", s["max"] - s["min"]),
             num("Quartilsabstand", s["q3"] - s["q1"]), num("Varianz s²", s["var"]), num("Std.abw. s", s["sd"]),
             num("Varianz s²(n-1)", s["var1"]), num("Std.abw. s(n-1)", s["sd1"])]
    return rows


LIST_A = [4, 8, 15, 16, 23, 42, 7, 9, 12]           # textbook list A, n = 9
LIST_B = [2, 4, 4, 5, 7, 7, 7, 9, 10, 12]           # textbook list B, n = 10
LIST_D = [3, 5, 6, 8, 10, 13, 20]                   # textbook list D, n = 7
LIST_E = [12, 15, 11, 18, 14, 16, 19, 13]           # textbook list E, n = 8
LIST_DEC = [2.5, 3.7, 1.2, 4.4, 3.7, 2.9]           # own decimal data, n = 6
LIST_NEG = [-2, 0, 3, 5, 1]                         # own data with values <= 0, n = 5
LIST_FRAC = ["1/3", "1/2", "1/4", "2/3"]           # exact fractions, n = 4

# cross-check once against reference values computed by hand for the textbook lists
# (mean, median, q1, q3, variance, variance (n-1), halves quartiles)
_known = {
    "A": (LIST_A, 15.11111111111111, 12, 8, 16, 119.20987654320987, 134.11111111111111, (7.5, 19.5)),
    "B": (LIST_B, 6.7, 7, 4, 9, 8.41, 9.344444444444445, (4, 9)),
    "D": (LIST_D, 9.285714285714286, 8, 5, 13, 28.489795918367346, 33.23809523809524, (5, 13)),
    "E": (LIST_E, 14.75, 14.5, 12.5, 17, 6.9375, 7.928571428571429, (12.5, 17)),
}
for _k, (_l, _m, _med, _q1, _q3, _v, _v1, _h) in _known.items():
    _s = raw_stats([fr(x) for x in _l])
    assert abs(float(_s["mean"]) - _m) < 1e-12 and _s["median"] == _med and _s["q1"] == _q1 and _s["q3"] == _q3
    assert abs(float(_s["var"]) - _v) < 1e-9 and abs(float(_s["var1"]) - _v1) < 1e-9
    assert tuple(float(v) for v in halves([fr(x) for x in _l])) == tuple(float(v) for v in _h)


def frac_list(values) -> list[F]:
    return [F(v) if isinstance(v, str) else fr(v) for v in values]


for data, src in ((LIST_A, "Lehrbuch: Liste A, n = 9"), (LIST_B, "Lehrbuch: Liste B, n = 10"),
                  (LIST_D, "Lehrbuch: Liste D, n = 7"), (LIST_E, "Lehrbuch: Liste E, n = 8"),
                  (LIST_DEC, "Lehrbuch: eigene Dezimaldaten"),
                  (LIST_NEG, "Lehrbuch: Werte <= 0: geometrisches Mittel nicht definiert"),
                  (LIST_FRAC, "Lehrbuch: exakte Brüche als Eingabe"),
                  ([4, 4], "Lehrbuch: Randfall: zwei gleiche Werte (Streuung 0)")):
    s = raw_stats(frac_list(data))
    add("statistik", f"statistik({calc_list(data)})", src, stat_checks(s))
err("statistik", "statistik({5})", "Fehlerfall nur 1 Wert", "Fehler: mindestens 2 Werte nötig")
err("statistik", "statistik({})", "Fehlerfall leere Liste", "Fehler: mindestens 2 Werte nötig")
err("statistik", "statistik(5)", "Fehlerfall Zahl statt Liste",
    "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}")
err("statistik", "statistik([1,2;3,4])", "Fehlerfall Matrix statt Liste",
    "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}")
err("statistik", "statistik({1,a,3})", "Fehlerfall Buchstabe in der Liste",
    "Fehler: die Liste darf nur reelle Zahlen enthalten")


# ------------------------------------------------- frequency tables
def expand(werte, H) -> list[F]:
    out: list[F] = []
    for w, h in zip(werte, H):
        out += [fr(w)] * int(h)
    return out


for werte, H, src in (
        ([1, 2, 3, 4, 5], [3, 7, 10, 6, 4], "Lehrbuch: Häufigkeitstabelle"),
        ([42, 4, 8, 15, 16, 23, 7, 9, 12, 99], [1, 1, 1, 1, 1, 1, 1, 1, 1, 0],
         "Lehrbuch: Liste A als Häufigkeitstabelle (unsortiert, ein Wert mit H = 0)"),
        ([5, 1, 3, 1.5], [2, 1, 4, 3], "Lehrbuch: eigene Tabelle, unsortierte Werte"),
        ([10, 20, 30, 40], [1, 3, 3, 1], "Lehrbuch: eigene Tabelle, n = 8 (q1, q3 als Mitte)"),
        ([-1, 0, 2], [2, 1, 3], "Lehrbuch: Werte <= 0: geometrisches Mittel nicht definiert"),
        ([0, 2, 8], [0, 3, 1], "Lehrbuch: Wert 0 mit H = 0 zählt nicht"),
        ([5], [3], "Lehrbuch: Randfall: nur ein Wert (dreimal)")):
    s = raw_stats(expand(werte, H))
    add("statistikh", f"statistikh({calc_list(werte)},{calc_list(H)})", src, stat_checks(s))
# the raw list A and its frequency table must give the same numbers
assert raw_stats(expand([42, 4, 8, 15, 16, 23, 7, 9, 12, 99], [1] * 9 + [0])) == raw_stats([fr(x) for x in LIST_A])
err("statistikh", "statistikh({1,2,3},{1,2})", "Fehlerfall verschieden lange Listen",
    "Fehler: Werte und Häufigkeiten H müssen gleich lang sein")
err("statistikh", "statistikh({1,2,3},{1,2.5,3})", "Fehlerfall H nicht ganzzahlig",
    "Fehler: H muss aus ganzen Zahlen 0, 1, 2, ... bestehen")
err("statistikh", "statistikh({1,2,3},{1,-2,3})", "Fehlerfall H negativ",
    "Fehler: H muss aus ganzen Zahlen 0, 1, 2, ... bestehen")
err("statistikh", "statistikh({1,2},{1,0})", "Fehlerfall n = 1",
    "Fehler: die Summe der Häufigkeiten n muss mindestens 2 sein")
err("statistikh", "statistikh(3,{1,2})", "Fehlerfall Zahl statt Liste",
    "Fehler: die Werte müssen eine Liste sein, z. B. {1,2,3}")
err("statistikh", "statistikh({1,2},5)", "Fehlerfall Zahl statt Liste (H)",
    "Fehler: die Häufigkeiten H müssen eine Liste sein, z. B. {3,7,10}")

# ------------------------------------------------- relative frequencies
for H, src in (([3, 7, 10, 6, 4], "Lehrbuch: h = H/n"),
               ([1, 1, 2], "Lehrbuch: eigene Werte"),
               ([0, 5, 15], "Lehrbuch: eigene Werte mit H = 0")):
    n = sum(H)
    rel = [F(h, n) for h in H]
    assert sum(rel) == 1
    add("relhaeufigkeit", f"relhaeufigkeit({calc_list(H)})", src, [{"list": [float(r) for r in rel], "tol": REL}])
_known_h = [0.1, 0.23333333333333334, 0.3333333333333333, 0.2, 0.13333333333333333]
assert all(abs(float(F(h, 30)) - e) < 1e-15 for h, e in zip([3, 7, 10, 6, 4], _known_h))
err("relhaeufigkeit", "relhaeufigkeit({3,-1,2})", "Fehlerfall negative Häufigkeit",
    "Fehler: Häufigkeiten dürfen nicht negativ sein")
err("relhaeufigkeit", "relhaeufigkeit({0,0})", "Fehlerfall Summe 0", "Fehler: die Summe n der Häufigkeiten ist 0")
err("relhaeufigkeit", "relhaeufigkeit(7)", "Fehlerfall Zahl statt Liste", "Fehler: H muss eine Liste sein, z. B. {3,7,10}")


# ------------------------------------------------- geometric mean
def gmean(values):
    xs = [mpf(fr(v)) for v in values]
    g = mp.e ** (mp.fsum(mp.log(x) for x in xs) / len(xs))
    assert abs(float(g) - st.gmean([float(x) for x in xs])) < 1e-12 * float(g)
    return g


for data, src in (([2, 4, 8], "Lehrbuch: geometrisches Mittel"),
                  ([1.05, 1.1, 0.95, 1.2], "Lehrbuch: Wachstumsfaktoren"),
                  ([1, 2, 3, 4, 5], "Lehrbuch: geometrisches Mittel von 1 bis 5"),
                  ([1, 3, 9, 27], "Lehrbuch: Kasten geometrisches Mittel"),
                  ([1, 100], "Lehrbuch: Mitte zwischen 1 und 100 auf der log. Skala"),
                  ([2, 50], "Lehrbuch: Mitte zwischen 2 und 50 auf der log. Skala"),
                  ([7], "Lehrbuch: Randfall: nur ein Wert")):
    add("geomittel", f"geomittel({calc_list(data)})", src, [num(None, gmean(data))])
assert abs(float(gmean([2, 4, 8])) - 4) < 1e-15 and abs(float(gmean([2, 50])) - 10) < 1e-15
# average interest rate = geometric mean of the accumulation factors - 1
p422 = gmean([1.03, 1.03, 1.0325, 1.035, 1.06]) - 1
assert abs(float(p422) - 0.03743798416305277) < 1e-15
add("geomittel", "geomittel({1.03,1.03,1.0325,1.035,1.06})-1", "Lehrbuch: Klettersparbuch, mittlerer Zinssatz 3.7438 %",
    [num(None, p422, "abs 1e-10")])
pw = gmean([1.02, 1.03, 1.04]) - 1
assert abs(float(pw) - 0.029967636523575703) < 1e-15
add("geomittel", "geomittel({1.02,1.03,1.04})-1", "Lehrbuch: wechselnde Zinssätze",
    [num(None, pw, "abs 1e-10")])
err("geomittel", "geomittel({2,-4,8})", "Fehlerfall negativer Wert",
    "Fehler: alle Werte müssen größer als 0 sein")
err("geomittel", "geomittel({0,5})", "Fehlerfall Wert 0", "Fehler: alle Werte müssen größer als 0 sein")
err("geomittel", "geomittel(5)", "Fehlerfall Zahl statt Liste", "Fehler: die Daten müssen eine Liste sein, z. B. {2,8}")
err("geomittel", "geomittel({})", "Fehlerfall leere Liste", "Fehler: die Liste ist leer")

# ------------------------------------------------- quartiles and boxplot
for data, src in ((LIST_A, "Lehrbuch: Liste A, n = 9 (Hälften 7.5/19.5)"),
                  (LIST_B, "Lehrbuch: Liste B, n = 10"),
                  (LIST_D, "Lehrbuch: Liste D, n = 7"),
                  (LIST_E, "Lehrbuch: Liste E, n = 8 (q1 erlaubt 12 bis 13)"),
                  ([5, 3], "Lehrbuch: kleinste Liste n = 2"),
                  ([0.5, 1.25, 3.75, 2.5, 6.25], "Lehrbuch: eigene Dezimaldaten n = 5"),
                  ([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13], "Lehrbuch: eigene Daten n = 13 (n mod 4 = 1)"),
                  ([3, 2, 2, 1], "Lehrbuch: eigene Daten mit gleichen Werten, n = 4")):
    d = [fr(x) for x in data]
    q = school_quartiles(d)
    h1, h3 = halves(d)
    add("quartile", f"quartile({calc_list(data)})", src,
        [num("Quartil q1", q["q1"]), num("Median q2", school_median(d)), num("Quartil q3", q["q3"]),
         num("q1 (Hälften)", h1), num("q3 (Hälften)", h3),
         num("q1 erlaubt ab", q["q1lo"]), num("q1 erlaubt bis", q["q1hi"]),
         num("q3 erlaubt ab", q["q3lo"]), num("q3 erlaubt bis", q["q3hi"])])
err("quartile", "quartile({7})", "Fehlerfall nur 1 Wert", "Fehler: mindestens 2 Werte nötig")
err("quartile", "quartile(7)", "Fehlerfall Zahl statt Liste", "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}")
err("quartile", "quartile({1,2,b})", "Fehlerfall Buchstabe in der Liste", "Fehler: die Liste darf nur reelle Zahlen enthalten")

for data, src in ((LIST_E, "Lehrbuch: Liste E, n = 8"),
                  (LIST_A, "Lehrbuch: Liste A, n = 9"),
                  (LIST_D, "Lehrbuch: Liste D, n = 7"),
                  ([3.5, 1, 3.5, 2, 9, 3.5], "Lehrbuch: eigene Daten mit gleichen Werten")):
    d = [fr(x) for x in data]
    q = school_quartiles(d)
    add("boxplot", f"boxplot({calc_list(data)})", src,
        [num("Minimum", min(d)), num("Quartil q1", q["q1"]), num("Median", school_median(d)),
         num("Quartil q3", q["q3"]), num("Maximum", max(d))])
err("boxplot", "boxplot({4})", "Fehlerfall nur 1 Wert", "Fehler: mindestens 2 Werte nötig")
err("boxplot", "boxplot(4)", "Fehlerfall Zahl statt Liste", "Fehler: die Daten müssen eine Liste sein, z. B. {1,2,3}")


# ------------------------------------------------- linear regression
def linreg(xs, ys) -> dict:
    x = [fr(v) for v in xs]
    y = [fr(v) for v in ys]
    n = len(x)
    X, Y = sum(x, F(0)), sum(y, F(0))
    Q = sum((v * v for v in x), F(0))
    Z = sum((a * b for a, b in zip(x, y)), F(0))
    k = (n * Z - X * Y) / (n * Q - X * X)          # solution of the normal equations
    d = (Q * Y - X * Z) / (n * Q - X * X)
    xq, yq = X / n, Y / n
    sxy = sum(((a - xq) * (b - yq) for a, b in zip(x, y)), F(0))
    sxx = sum(((a - xq) ** 2 for a in x), F(0))
    syy = sum(((b - yq) ** 2 for b in y), F(0))
    assert k == sxy / sxx and d == yq - k * xq      # the deviation form gives the same line
    r = None if syy == 0 else mpf(sxy) / mp.sqrt(mpf(sxx) * mpf(syy))
    if r is not None and n > 2:
        lr = st.linregress([float(v) for v in x], [float(v) for v in y])
        assert abs(lr.slope - float(k)) < 1e-9 * (1 + abs(float(k)))
        assert abs(lr.intercept - float(d)) < 1e-9 * (1 + abs(float(d)))
        assert abs(lr.rvalue - float(r)) < 1e-9
    return {"n": n, "X": X, "Y": Y, "Q": Q, "Z": Z, "k": k, "d": d, "r": r, "xq": xq, "yq": yq}


REG = [  # (x, y, x0, source)
    ([1, 2, 3, 4, 5], [2.1, 3.9, 6.2, 7.8, 10.1], 6,
     "Lehrbuch: Ausgleichsgerade"),
    ([10, 20, 30, 40, 50, 60], [25, 31, 48, 51, 62, 78], 70, "Lehrbuch: Regression, positive Steigung"),
    ([1, 2, 3, 4, 5, 6], [12, 10, 9, 7, 4, 3], 7, "Lehrbuch: Regression, negative Steigung"),
    ([0, 1, 2, 3], [1, 3, 5, 7], 4, "Lehrbuch: Punkte auf einer Geraden"),
    ([2, 4, 4, 6, 9, 11, 12], [14.5, 11.0, 12.5, 9.0, 8.5, 4.0, 3.5], 14, "Lehrbuch: Regression mit gleichen x-Werten"),
    ([0, 1, 2, 4, 8, 16], [10.0, 10.3, 10.62, 11.27, 12.71, 16.16], 10,
     "Lehrbuch: mit Messwerten eines Wachstumsvorgangs"),
    ([2001, 2002, 2003, 2004, 2005], [3.1, 3.4, 3.4, 3.9, 4.2], 2006, "Lehrbuch: eigene Daten mit Jahreszahlen"),
]
_known_reg = [(1.99, 0.05, 0.9986517555689657), (1.0314285714285714, 13.066666666666666, 0.9860358209214605),
              (-1.8571428571428572, 14, -0.9906649065282939), (2, 1, 1.0),
              (-1.0409967845659165, 16.138263665594856, -0.9716178269719421)]
for (xs, ys, _, _), (ke, de, re_) in zip(REG, _known_reg):
    R = linreg(xs, ys)
    assert abs(float(R["k"]) - ke) < 1e-12 and abs(float(R["d"]) - de) < 1e-12 and abs(float(R["r"]) - re_) < 1e-12
assert linreg(REG[5][0], REG[5][1])["k"] == F(4183, 10850) and linreg(REG[5][0], REG[5][1])["d"] == F(1724, 175)

for xs, ys, x0, src in REG:
    R = linreg(xs, ys)
    add("linregression", f"linregression({calc_list(xs)},{calc_list(ys)})", src,
        [num("Steigung k", R["k"]), num("Abschnitt d", R["d"]), num("Korrelation r", R["r"]),
         num("Bestimmtheit r²", R["r"] ** 2), num("n", R["n"]), num("X = Σx", R["X"]), num("Y = Σy", R["Y"]),
         num("Q = Σx²", R["Q"]), num("Z = Σx·y", R["Z"]), num("Mittelwert x", R["xq"]),
         num("Mittelwert y", R["yq"])])
    add("regrprognose", f"regrprognose({calc_list(xs)},{calc_list(ys)},{x0})", src + f", Prognose an x0 = {x0}",
        [num(None, R["k"] * x0 + R["d"])])
    add("korrelation", f"korrelation({calc_list(xs)},{calc_list(ys)})", src, [num(None, R["r"])])

R = linreg([1, 2, 3], [4, 4, 4])
assert R["k"] == 0 and R["d"] == 4 and R["r"] is None
add("linregression", "linregression({1,2,3},{4,4,4})", "Lehrbuch: alle y gleich: r nicht definiert",
    [num("Steigung k", 0), num("Abschnitt d", 4), text("Korrelation r", S_RY), text("Bestimmtheit r²", S_RY),
     num("Q = Σx²", 14), num("Z = Σx·y", 24)])
R = linreg([1, 2, 3], [0.7] * 3)
add("regrprognose", "regrprognose({1,2,3},{0.7,0.7,0.7},10)", "Lehrbuch: alle y gleich: waagrechte Gerade",
    [num(None, R["k"] * 10 + R["d"])])
R = linreg(REG[0][0], REG[0][1])
add("regrprognose", "regrprognose({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1},x)",
    "Lehrbuch: Regressionsfunktion als Term (x0 = x)",
    [{"equals": f"{ctext(R['k'])}*x+{ctext(R['d'])}", "at": {"x": 1.3}}])
add("regrprognose", "regrprognose({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1},{0,10})", "Lehrbuch: Prognose für eine Liste x0",
    [{"list": [float(R["d"]), float(R["k"] * 10 + R["d"])], "tol": REL}])
for fn in ("linregression", "regrprognose", "korrelation"):
    extra = ",3" if fn == "regrprognose" else ""
    err(fn, f"{fn}({{1,2,3}},{{4,5}}{extra})", "Fehlerfall verschieden lange Listen",
        "Fehler: x-Liste und y-Liste müssen gleich lang sein")
    err(fn, f"{fn}({{2,2,2}},{{1,2,3}}{extra})", "Fehlerfall alle x-Werte gleich")
    err(fn, f"{fn}({{1}},{{2}}{extra})", "Fehlerfall nur 1 Wertepaar", "Fehler: mindestens 2 Wertepaare nötig")
    err(fn, f"{fn}(5,{{1,2}}{extra})", "Fehlerfall Zahl statt Liste",
        "Fehler: die x-Werte müssen eine Liste sein, z. B. {1,2,3}")
err("linregression", "linregression({1,2,3},{1,c,3})", "Fehlerfall Buchstabe in der y-Liste",
    "Fehler: die y-Werte dürfen nur reelle Zahlen enthalten")
err("korrelation", "korrelation({1,2,3},{5,5,5})", "Fehlerfall alle y-Werte gleich",
    "Fehler: alle y-Werte sind gleich, r ist nicht definiert")


# ------------------------------------------------- sum of squared errors (Fehlerquadratsumme)
def sq_sum(xs, ys, k, d) -> F:
    return sum(((fr(k) * fr(a) + fr(d) - fr(b)) ** 2 for a, b in zip(xs, ys)), F(0))


assert sq_sum([1, 2, 3, 4, 5], [2.1, 3.9, 6.2, 7.8, 10.1], 2, 0) == F(11, 100)          # textbook value 0.11
assert sq_sum([1, 2, 3, 4, 5], [2.1, 3.9, 6.2, 7.8, 10.1], 1.99, 0.05) == F(107, 1000)  # textbook F_min = 0.107
add("fehlerquadrate", "fehlerquadrate({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1},2,0)",
    "Lehrbuch: F(k,d) für die Gerade y = 2x",
    [num(None, sq_sum([1, 2, 3, 4, 5], [2.1, 3.9, 6.2, 7.8, 10.1], 2, 0))])
add("fehlerquadrate", "fehlerquadrate({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1},1.99,0.05)",
    "Lehrbuch: Minimum bei der Ausgleichsgeraden",
    [num(None, sq_sum([1, 2, 3, 4, 5], [2.1, 3.9, 6.2, 7.8, 10.1], 1.99, 0.05))])
fmin2 = sq_sum(REG[5][0], REG[5][1], F(4183, 10850), F(1724, 175))
assert abs(float(fmin2) - 0.11187004608294931) < 1e-15
add("fehlerquadrate", "fehlerquadrate({0,1,2,4,8,16},{10.0,10.3,10.62,11.27,12.71,16.16},4183/10850,1724/175)",
    "Lehrbuch: Ausgleichsgerade zu Messwerten eines Wachstumsvorgangs", [num(None, fmin2)])
add("fehlerquadrate", "fehlerquadrate({0,1,2,3},{1,3,5,7},2,1)",
    "Lehrbuch: Punkte auf der Geraden: F = 0", [num(None, 0, "abs 1e-12")])
ks, ds = sp.symbols("k d")
xs5 = [sp.Rational(v) for v in (1, 2, 3, 4, 5)]
ys5 = [sp.Rational(str(v)) for v in (2.1, 3.9, 6.2, 7.8, 10.1)]
Fkd = sp.expand(sum((ks * a + ds - b) ** 2 for a, b in zip(xs5, ys5)))
# expanded: F(k,d) = Q·k² + 2X·k·d + n·d² - 2Z·k - 2Y·d + Σy²
assert Fkd == sp.expand(55 * ks**2 + 30 * ks * ds + 5 * ds**2 - 2 * sp.Rational("110.2") * ks
                        - 2 * sp.Rational("30.1") * ds + sum(b**2 for b in ys5))
calc_F = str(Fkd).replace("**", "^")
add("fehlerquadrate", "fehlerquadrate({1,2,3,4,5},{2.1,3.9,6.2,7.8,10.1},k,d)",
    "Lehrbuch: Fehlerquadratsumme F(k,d) als Term", [{"equals": calc_F, "at": {"k": 0.7, "d": 1.3}}])
err("fehlerquadrate", "fehlerquadrate({1,2},{1,2,3},1,0)", "Fehlerfall verschieden lange Listen",
    "Fehler: x-Liste und y-Liste müssen gleich lang sein")
err("fehlerquadrate", "fehlerquadrate(1,{1,2,3},1,0)", "Fehlerfall Zahl statt Liste",
    "Fehler: die x-Werte müssen eine Liste sein, z. B. {1,2,3}")


# ------------------------------------------------- exponential and power regression
def lin_fit_mp(u, v):
    """Least-squares line v = k*u + d in mpmath (solution of the normal equations)."""
    n = len(u)
    X, Y = mp.fsum(u), mp.fsum(v)
    Q = mp.fsum(a * a for a in u)
    Z = mp.fsum(a * b for a, b in zip(u, v))
    k = (n * Z - X * Y) / (n * Q - X * X)
    d = (Q * Y - X * Z) / (n * Q - X * X)
    uq, vq = X / n, Y / n
    suu = mp.fsum((a - uq) ** 2 for a in u)
    svv = mp.fsum((b - vq) ** 2 for b in v)
    suv = mp.fsum((a - uq) * (b - vq) for a, b in zip(u, v))
    r = None if svv == 0 else suv / mp.sqrt(suu * svv)
    if n > 2 and r is not None:
        kk, dd = np.polyfit([float(a) for a in u], [float(b) for b in v], 1)
        assert abs(kk - float(k)) < 1e-9 * (1 + abs(float(k))) and abs(dd - float(d)) < 1e-9 * (1 + abs(float(d)))
    return k, d, r


def expreg(xs, ys):
    u = [mpf(fr(a)) for a in xs]
    v = [mp.log(mpf(fr(b))) for b in ys]
    mu, lna, r = lin_fit_mp(u, v)
    return mp.e ** lna, mu, r


def exp_checks(xs, ys, extra=()):
    a, mu, r = expreg(xs, ys)
    rows = [num("a = y(0)", a), num("μ", mu), num("q = e^μ", mp.e ** mu), num("r (x und ln y)", r)]
    if mu > 0:
        rows.append(num("Verdopplungszeit", mp.log(2) / mu))
    elif mu < 0:
        rows.append(num("Halbwertszeit", mp.log(2) / (-mu)))
    return rows + list(extra)


B15X, B15Y = [0, 10, 20, 24], [0.4, 1.6156, 6.5254, 11.4057]
a15, mu15, _ = expreg(B15X, B15Y)
assert abs(a15 - 0.4) < 1e-4 and abs(mu15 - 0.1396) < 1e-5
add("expregression", f"expregression({calc_list(B15X)},{calc_list(B15Y)})",
    "Lehrbuch: gedruckte Wertetabelle von y = 0.4·e^(0.1396·x), VD etwa 5",
    exp_checks(B15X, B15Y, [num("μ", 0.1396, "abs 1e-5"), num("a = y(0)", 0.4, "abs 1e-4"),
                            num("Verdopplungszeit", 4.965237683094164, "abs 1e-3")]))
# two measurements -> exactly the exponential through both points
mu411 = mp.log(mp.mpf("12.5") / mp.mpf("3.7")) / 13
x0_411 = mp.mpf("3.7") * mp.e ** (-2 * mu411)
assert abs(float(mu411) - 0.09364583266600589) < 1e-15 and abs(float(x0_411) - 3.068046851212494) < 1e-13
add("expregression", "expregression({2,15},{3.7,12.5})",
    "Lehrbuch: zwei Messwerte, (a) μ und Verdopplungsdauer, (b) Biomassedichte X0 zu Beginn",
    exp_checks([2, 15], [3.7, 12.5], [num("μ", mu411), num("a = y(0)", x0_411),
                                      num("Verdopplungszeit", mp.log(2) / mu411)]))
add("expregression", "expregression({2,10},{3,48})", "Lehrbuch: Exponentialfunktion durch 2 Punkte",
    exp_checks([2, 10], [3, 48], [num("a = y(0)", 1.5), num("μ", mp.log(16) / 8)]))
# three sterilisation stages, nodes read off the semi-log graph
for (t1, x1, t2, x2, hwz, src) in ((0, "1", 12, "0.15", 4.384, "Stufe 1"), (12, "0.15", 36, "0.0002", 2.513, "Stufe 2"),
                                   (36, "0.0002", 50, "0.00007", 9.244, "Stufe 3")):
    mu = mp.log(mpf(fr(x2)) / mpf(fr(x1))) / (t2 - t1)
    assert abs(float(mp.log(2) / -mu) - hwz) < 1e-3
    add("expregression", f"expregression({{{t1},{t2}}},{{{ctext(x1)},{ctext(x2)}}})",
        f"Lehrbuch: Sterilisation {src}: Punkte vom Graphen abgelesen, HWZ = ln2/μ",
        exp_checks([t1, t2], [x1, x2], [num("Halbwertszeit", mp.log(2) / -mu)]))
add("expregression", "expregression({0,1,2,3,4,5},{100,61,37,22,14,8})", "Lehrbuch: eigene Zerfallsdaten (Messwerte gerundet)",
    exp_checks([0, 1, 2, 3, 4, 5], [100, 61, 37, 22, 14, 8]))
add("expregression", "expregression({1,2,3},{7,7,7})", "Lehrbuch: alle y gleich: μ = 0, r nicht definiert",
    [num("a = y(0)", 7), num("μ", 0), num("q = e^μ", 1), text("r (x und ln y)", S_RY)])
err("expregression", "expregression({1,2,3},{2,0,5})", "Fehlerfall y = 0 (ln 0 nicht definiert)",
    "Fehler: alle y-Werte müssen größer als 0 sein (ln y)")
err("expregression", "expregression({1,2,3},{2,-1,5})", "Fehlerfall y negativ",
    "Fehler: alle y-Werte müssen größer als 0 sein (ln y)")
err("expregression", "expregression({1,2},{2,4,5})", "Fehlerfall verschieden lange Listen",
    "Fehler: x-Liste und y-Liste müssen gleich lang sein")
err("expregression", "expregression({3,3},{2,4})", "Fehlerfall alle x-Werte gleich",
    "Fehler: alle x-Werte sind gleich, es gibt keine Regression")


def potreg(xs, ys):
    u = [mp.log10(mpf(fr(a))) for a in xs]
    v = [mp.log10(mpf(fr(b))) for b in ys]
    b, lga, r = lin_fit_mp(u, v)
    return mp.mpf(10) ** lga, b, r


def pot_checks(xs, ys, extra=()):
    a, b, r = potreg(xs, ys)
    return [num("a", a), num("b (Exponent)", b), num("r (lg x u. lg y)", r)] + list(extra)


a2, b2, _ = potreg([2, 8], [12, 192])
assert abs(a2 - 3) < 1e-30 and abs(b2 - 2) < 1e-30
add("potregression", "potregression({2,8},{12,192})", "Lehrbuch: Potenzfunktion durch 2 Punkte",
    pot_checks([2, 8], [12, 192], [num("a", 3), num("b (Exponent)", 2)]))
add("potregression", "potregression({1,2,3,4,5},{3,12,27,48,75})",
    "Lehrbuch: Punkte auf y = 3·x²",
    pot_checks([1, 2, 3, 4, 5], [3, 12, 27, 48, 75], [num("a", 3), num("b (Exponent)", 2)]))
add("potregression", "potregression({1,2,4,8,16},{2.1,2.9,4.2,5.8,8.3})", "Lehrbuch: eigene Messwerte (etwa y = 2·x^0.5)",
    pot_checks([1, 2, 4, 8, 16], [2.1, 2.9, 4.2, 5.8, 8.3]))
add("potregression", "potregression({1,2,3},{4,4,4})", "Lehrbuch: alle y gleich: b = 0, r nicht definiert",
    [num("a", 4), num("b (Exponent)", 0), text("r (lg x u. lg y)", S_RY)])
err("potregression", "potregression({0,2,3},{1,2,3})", "Fehlerfall x = 0 (lg 0 nicht definiert)",
    "Fehler: alle x-Werte müssen größer als 0 sein (lg x)")
err("potregression", "potregression({1,2,3},{1,-2,3})", "Fehlerfall y negativ",
    "Fehler: alle y-Werte müssen größer als 0 sein (lg y)")
err("potregression", "potregression({1,2,3},{1,2})", "Fehlerfall verschieden lange Listen",
    "Fehler: x-Liste und y-Liste müssen gleich lang sein")
err("potregression", "potregression({5,5,5},{1,2,3})", "Fehlerfall alle x-Werte gleich",
    "Fehler: alle x-Werte sind gleich, es gibt keine Regression")


def main() -> None:
    out = Path(__file__).with_name("p10_statistik.json")
    lines = ["  " + json.dumps(v, ensure_ascii=False) for v in VECTORS]
    out.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors written to {out}")
    for fn, c in sorted(counts.items()):
        print(f"  {fn}: {c}")
    assert all(math.isfinite(c["value"]) for v in VECTORS for c in v["checks"] if "value" in c)


if __name__ == "__main__":
    main()
