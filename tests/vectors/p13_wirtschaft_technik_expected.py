#!/usr/bin/env python3
"""Independent expected values for package p13_wirtschaft_technik (cost theory, physics, motion).

Run this script to (re)write ``p13_wirtschaft_technik.json`` next to it:

    .venv/bin/python tests/vectors/p13_wirtschaft_technik_expected.py

Nothing here calls the Basic emulator.  Every expected value is computed from the usual
textbook formulas of cost and price theory and of elementary mechanics (density, force,
work, power, uniform and accelerated motion) by a route that differs from the Basic code:

* cost theory: exact sympy expressions (K(0), K - F, K', K/x, (K - F)/x); the
  Betriebsoptimum / Betriebsminimum are found by numeric minimisation of the
  (variable) unit costs with scipy.optimize.minimize_scalar (the Basic code solves
  K̄'(x) = 0) and refined / cross-checked with the exact root of the derivative
  (sympy.real_roots on the numerator); the consistency facts K'(x_opt) = K̄(x_opt),
  K'(x_min) = K̄v(x_min) are asserted;
* profit: Gewinngrenzen = real roots of G (numpy.roots and sympy.real_roots), profit
  maximum by scipy minimisation of -G and cross-checked with G'(x) = 0 and with
  E'(x) = K'(x) (Cournot);
* Kostenkehre / Sättigungsmenge / Marktgleichgewicht: sympy.real_roots, cross-checked
  with scipy.optimize.brentq;
* physics: the formula (rho = m/V, F = m·a, W = F·s, P = W/t, v = s/t, v = a·t + v0),
  solved by hand for every position, evaluated with fractions.Fraction (exact) and
  cross-checked by substituting back;
* motion: v = s', a = s'' with sympy.diff; s = s0 + ∫_0^t v and v = v0 + ∫_0^t a with
  sympy.integrate as definite integrals (the Basic code uses an antiderivative minus its
  value at 0), cross-checked by differentiating back and with mpmath.quad / mpmath.diff.

Known textbook results (``KNOWN`` below) are asserted against the values computed here.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction as Fr
from pathlib import Path

import mpmath as mp
import numpy as np
import sympy as sp
from scipy import optimize

mp.mp.dps = 40

HERE = Path(__file__).resolve().parent
REL = "rel 1e-9"
ABS = "abs 1e-9"

x, t = sp.symbols("x t", real=True)
VECTORS: list[dict] = []


# ------------------------------------------------------------------ helpers
def ctext(e) -> str:
    """sympy expression -> calculator text as a user types it (prefix minus allowed in vectors)."""
    txt = sp.sstr(sp.sympify(e))
    txt = txt.replace("**", "^").replace(" ", "")
    txt = re.sub(r"\blog\(", "ln(", txt)
    txt = re.sub(r"\bE\b", "exp(1)", txt)
    return txt


def fl(e) -> float:
    return float(sp.N(sp.sympify(e), 30))


def tol_for(v: float) -> str:
    return ABS if abs(v) < 1e-9 else REL


def num(value, label: str | None = None, tol: str | None = None) -> dict:
    v = fl(value)
    chk = {"value": v, "tol": tol or tol_for(v)}
    if label is not None:
        chk = {"label": label, **chk}
    return chk


def eq(expr, at: dict, label: str | None = None) -> dict:
    chk = {"equals": expr if isinstance(expr, str) else ctext(expr), "at": at}
    if label is not None:
        chk = {"label": label, **chk}
    return chk


def lst(values, tol: str = REL) -> dict:
    return {"list": [fl(v) for v in values], "tol": tol}


def starts(prefix: str, label: str | None = None) -> dict:
    chk = {"startswith": prefix}
    if label is not None:
        chk = {"label": label, **chk}
    return chk


def text(sv: str, label: str | None = None) -> dict:
    chk = {"string": sv}
    if label is not None:
        chk = {"label": label, **chk}
    return chk


def V(fn: str, call: str, source: str, *checks: dict) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": list(checks)})


def close(a_, b_, rel=1e-9) -> bool:
    a_, b_ = float(a_), float(b_)
    return abs(a_ - b_) <= rel * max(1.0, abs(b_))


# known textbook results of the cost-theory examples (cross-checks only)
KNOWN = {
    "kosten_1": {"betriebsoptimum_x_opt": 7.0, "langfristige_preisuntergrenze": 39.0, "betriebsminimum_x_min": 6.0,
        "kurzfristige_preisuntergrenze": 24.0, "kostenkehre": 4.0, "untere_gewinngrenze_x_u": 1.4701563151096668,
        "obere_gewinngrenze_x_o": 10.737787311233538, "gewinnmaximale_menge": 6.898979485566356,
        "maximaler_gewinn": 273.15101530718505, "cournot_preis_p_C": 78.60612308660187,
        "cournot_menge_x_C": 6.898979485566356, "marktgleichgewicht_menge": 10.0, "marktgleichgewicht_preis": 60.0,
        "hoechstpreis": 120, "saettigungsmenge": 20.0, "gewinnfunktion": "-x^3 + 6*x^2 + 60*x - 98"},
    "kosten_2": {"untere_gewinngrenze_x_u": 2.5199682430872574, "obere_gewinngrenze_x_o": 12.573095062206356,
        "gewinnmaximale_menge": 8.58257569495584, "maximaler_gewinn": 282.4681791881452},
    "kosten_3": {"betriebsoptimum_x_opt": 30.0, "langfristige_preisuntergrenze": 50.0,
        "kurzfristige_preisuntergrenze": 20.0, "untere_gewinngrenze_x_u": 13.542486889354095,
        "obere_gewinngrenze_x_o": 66.4575131106459, "gewinnmaximale_menge": 40.0, "maximaler_gewinn": 350.0},
    "kosten_4": {"betriebsoptimum_x_opt": 63.56311671834232, "langfristige_preisuntergrenze": 46.794484115472095,
        "betriebsminimum_x_min": 45.0, "kurzfristige_preisuntergrenze": 19.75, "kostenkehre": 30.0,
        "untere_gewinngrenze_x_u": 13.211303631779984, "obere_gewinngrenze_x_o": 120.7876541435472,
        "gewinnmaximale_menge": 75.33691745912758, "maximaler_gewinn": 4781.460764635142,
        "cournot_preis_p_C": 112.33154127043622, "cournot_menge_x_C": 75.33691745912758,
        "marktgleichgewicht_menge": 160.0, "marktgleichgewicht_preis": 70.0, "hoechstpreis": 150,
        "saettigungsmenge": 300.0},
    "kostenwerte": {"K": 223, "K_v": 125, "grenzkosten": 15, "stueckkosten": 44.6, "variable_stueckkosten": 25,
        "K_zweite_ableitung": 6},
    "erloes_gewinn": {"E": 450, "grenzerloes": 60, "G": 227, "grenzgewinn": 45},
    "break_even": {"erloes_bei_x_u": 7500, "untere_gewinngrenze_x_u": 375},
}


def P(text_: str) -> sp.Expr:
    """Parse a calculator expression (as typed in the call) into sympy with exact rationals."""
    return sp.nsimplify(sp.sympify(text_.replace("^", "**"), locals={"x": x, "t": t}), rational=True)


# ------------------------------------------------------------------ cost theory (independent)
def real_roots_num(expr, lo=None, strict=False) -> list[float]:
    """Real roots of the numerator of expr (rational function in x), sorted, filtered by lo."""
    num_, _den = sp.fraction(sp.together(expr))
    poly = sp.Poly(sp.expand(num_), x)
    roots = sorted({fl(r) for r in sp.real_roots(poly)})
    # cross-check with numpy
    nproots = sorted(float(r.real) for r in np.roots([float(c) for c in poly.all_coeffs()])
                     if abs(r.imag) < 1e-7 * max(1.0, abs(r)))
    assert len(nproots) == len(roots) and all(close(a_, b_, 1e-6) for a_, b_ in zip(nproots, roots)), (roots, nproots)
    if lo is not None:
        roots = [r for r in roots if (r > lo if strict else r >= lo)]
    return roots


def minimise(expr, a, b) -> tuple[float, float]:
    """Numeric minimum of expr on [a, b] with scipy (bounded Brent), refined by the exact root of expr'."""
    f = sp.lambdify(x, expr, "mpmath")
    res = optimize.minimize_scalar(lambda z: float(f(z)), bounds=(a, b), method="bounded",
                                   options={"xatol": 1e-10})
    xs = res.x
    # refine: the root of the derivative closest to the numeric minimum
    cands = real_roots_num(sp.diff(expr, x), lo=0, strict=True)
    xr = min(cands, key=lambda r: abs(r - xs))
    assert abs(xr - xs) < 1e-4 * max(1, abs(xr)), (xr, xs)
    return xr, float(f(mp.mpf(xr)))


def costs(K_txt: str) -> dict:
    K = P(K_txt)
    F = sp.limit(K, x, 0)
    Kv = sp.expand(K - F)
    K1 = sp.diff(K, x)
    K2 = sp.diff(K, x, 2)
    Kq = sp.expand(K / x)
    Kvq = sp.expand(Kv / x)
    return {"K": K, "F": F, "Kv": Kv, "K1": K1, "K2": K2, "Kq": Kq, "Kvq": Kvq}


def betriebsoptimum(c) -> tuple[float, float]:
    xo, yo = minimise(c["Kq"], 1e-6, 1e4)
    assert close(fl(c["K1"].subs(x, xo)), yo, 1e-8)          # K'(x_opt) = K̄(x_opt)
    return xo, yo


def betriebsminimum(c) -> tuple[float, float]:
    xm, ym = minimise(c["Kvq"], 1e-6, 1e4)
    assert close(fl(c["K1"].subs(x, xm)), ym, 1e-8)          # K'(x_min) = K̄v(x_min)
    return xm, ym


def gewinn_analyse(K, p) -> dict:
    G = sp.expand(p * x - K)
    zs = real_roots_num(G, lo=0)
    G1 = sp.diff(G, x)
    f = sp.lambdify(x, -G, "mpmath")
    hi = (zs[-1] if zs else 1e3) * 1.5 + 1
    res = optimize.minimize_scalar(lambda z: float(f(z)), bounds=(1e-9, hi), method="bounded",
                                   options={"xatol": 1e-10})
    cands = real_roots_num(G1, lo=0, strict=True) if sp.diff(G1, x) != 0 else []
    if not cands:                      # G linear: no stationary point, no maximum
        assert sp.diff(G1, x) == 0
        return {"G": G, "G1": G1, "zeros": zs, "xm": None, "gm": None, "pc": None}
    xm = min(cands, key=lambda r: abs(r - res.x))
    assert abs(xm - res.x) < 1e-4 * max(1, xm)
    # Cournot / profit maximum: E'(x) = K'(x)
    assert abs(fl(sp.diff(p * x, x).subs(x, xm) - sp.diff(K, x).subs(x, xm))) < 1e-8
    gm = fl(G.subs(x, xm))
    return {"G": G, "G1": G1, "zeros": zs, "xm": xm, "gm": gm, "pc": fl(p.subs(x, xm))}


def brent_root(expr, a, b) -> float:
    f = sp.lambdify(x, expr, "mpmath")
    return optimize.brentq(lambda z: float(f(z)), a, b, xtol=1e-14, rtol=1e-15)


AT = {"x": 1.7}

# ================================================================== cost and price theory
K1T, K3T, K4T, KLT = "x^3-12*x^2+60*x+98", "x^2/2+20*x+450", "0.01*x^3-0.9*x^2+40*x+1500", "12*x+3000"
c1, c3, c4, cl = costs(K1T), costs(K3T), costs(K4T), costs(KLT)
i1, i2, i3, i4 = KNOWN["kosten_1"], KNOWN["kosten_2"], KNOWN["kosten_3"], KNOWN["kosten_4"]
iw, ieg, ibe = KNOWN["kostenwerte"], KNOWN["erloes_gewinn"], KNOWN["break_even"]

bo1, bm1 = betriebsoptimum(c1), betriebsminimum(c1)
bo3 = betriebsoptimum(c3)
bo4, bm4 = betriebsoptimum(c4), betriebsminimum(c4)
assert close(bo1[0], i1["betriebsoptimum_x_opt"]) and close(bo1[1], i1["langfristige_preisuntergrenze"])
assert close(bm1[0], i1["betriebsminimum_x_min"]) and close(bm1[1], i1["kurzfristige_preisuntergrenze"])
assert close(bo3[0], i3["betriebsoptimum_x_opt"]) and close(bo3[1], i3["langfristige_preisuntergrenze"])
assert close(bo4[0], i4["betriebsoptimum_x_opt"]) and close(bo4[1], i4["langfristige_preisuntergrenze"])
assert close(bm4[0], i4["betriebsminimum_x_min"]) and close(bm4[1], i4["kurzfristige_preisuntergrenze"])
assert c1["F"] == 98 and c3["F"] == 450 and c4["F"] == 1500
# quadratic K: K̄v = x/2 + 20 is increasing, no stationary point; infimum for x -> 0+ is 20
assert sp.diff(c3["Kvq"], x) == sp.Rational(1, 2) and sp.limit(c3["Kvq"], x, 0, "+") == 20
assert i3["kurzfristige_preisuntergrenze"] == 20.0
kk1 = real_roots_num(c1["K2"], lo=0)
kk4 = real_roots_num(c4["K2"], lo=0)
assert kk1 == [4.0] and close(kk4[0], 30.0) and len(kk4) == 1
assert close(kk1[0], i1["kostenkehre"]) and close(kk4[0], i4["kostenkehre"])

# Kostenwerte at x = 5
w = iw
assert c1["K"].subs(x, 5) == w["K"] and c1["Kv"].subs(x, 5) == w["K_v"] and c1["K1"].subs(x, 5) == w["grenzkosten"]
assert close(fl(c1["Kq"].subs(x, 5)), w["stueckkosten"]) and c1["Kvq"].subs(x, 5) == w["variable_stueckkosten"]
assert c1["K2"].subs(x, 5) == w["K_zweite_ableitung"]

# ---------------------------------------------------------------- kostenanalyse
V("kostenanalyse", f"kostenanalyse({K1T},x)", "Lehrbuch: Gesamtbeispiel (exakt: xopt=7, xmin=6, Kostenkehre 4)",
  num(c1["F"], "Fixkosten F"), eq(c1["Kv"], AT, "var. Kosten Kv"), eq(c1["K1"], AT, "Grenzkosten K'"),
  eq(c1["Kq"], AT, "Stückkosten K/x"), eq(c1["Kvq"], AT, "var. Stückkosten"),
  num(bo1[0], "Betriebsoptimum"), num(bo1[1], "PUG langfristig"),
  num(bm1[0], "Betriebsminimum"), num(bm1[1], "PUG kurzfristig"), num(kk1[0], "Kostenkehre"))
V("kostenanalyse", f"kostenanalyse({K3T},x)", "Lehrbuch: quadratisches K, kein inneres Betriebsminimum, keine Kostenkehre",
  num(c3["F"], "Fixkosten F"), eq(c3["Kv"], AT, "var. Kosten Kv"), eq(c3["K1"], AT, "Grenzkosten K'"),
  eq(c3["Kq"], AT, "Stückkosten K/x"), eq(c3["Kvq"], AT, "var. Stückkosten"),
  num(bo3[0], "Betriebsoptimum"), num(bo3[1], "PUG langfristig"),
  text("keines: Kv/x steigt", "Betriebsminimum"), num(20, "PUG kurzfristig"),
  text("keine (K'' ≠ 0)", "Kostenkehre"))
V("kostenanalyse", f"kostenanalyse({K4T},x)", "Lehrbuch: Dezimalkoeffizienten",
  num(c4["F"], "Fixkosten F"), eq(c4["Kv"], AT, "var. Kosten Kv"), eq(c4["K1"], AT, "Grenzkosten K'"),
  eq(c4["Kq"], AT, "Stückkosten K/x"), eq(c4["Kvq"], AT, "var. Stückkosten"),
  num(bo4[0], "Betriebsoptimum"), num(bo4[1], "PUG langfristig"),
  num(bm4[0], "Betriebsminimum"), num(bm4[1], "PUG kurzfristig"), num(kk4[0], "Kostenkehre"))
# linear K: K̄ = 12 + 3000/x falls, K̄v = 12 constant, K'' = 0
assert sp.diff(cl["Kq"], x).subs(x, 1) < 0 and cl["Kvq"] == 12 and cl["K2"] == 0
V("kostenanalyse", f"kostenanalyse({KLT},x)", "Lehrbuch: lineare Kostenfunktion: kein Betriebsoptimum",
  num(3000, "Fixkosten F"), eq(cl["Kv"], AT, "var. Kosten Kv"), eq(cl["Kq"], AT, "Stückkosten K/x"),
  text("keines: K/x fällt", "Betriebsoptimum"), text("keine", "PUG langfristig"),
  text("keines: Kv/x konstant", "Betriebsminimum"), num(12, "PUG kurzfristig"),
  text("keine (K linear)", "Kostenkehre"))
V("kostenanalyse", f"kostenanalyse({K1T},5)", "edge: Zahl statt Variable", starts("Fehler"))
V("kostenanalyse", "kostenanalyse(100+20*ln(x),x)", "edge: K(0) nicht definiert", starts("Fehler"))

# ---------------------------------------------------------------- betriebsoptimum
V("betriebsoptimum", f"betriebsoptimum({K1T},x)", "Lehrbuch: xopt = 7, langfr. PUG 39",
  num(bo1[0], "Betriebsoptimum"), num(bo1[1], "PUG langfristig"))
V("betriebsoptimum", f"betriebsoptimum({K3T},x)", "Lehrbuch: xopt = 30, langfr. PUG 50",
  num(bo3[0], "Betriebsoptimum"), num(bo3[1], "PUG langfristig"))
V("betriebsoptimum", f"betriebsoptimum({K4T},x)", "Lehrbuch: Dezimalkoeffizienten",
  num(bo4[0], "Betriebsoptimum"), num(bo4[1], "PUG langfristig"))
V("betriebsoptimum", f"betriebsoptimum({KLT},x)", "edge: lineare Kosten, K/x fällt -> kein Optimum",
  text("keines: K/x fällt", "Betriebsoptimum"), text("keine", "PUG langfristig"))
V("betriebsoptimum", "betriebsoptimum(5*x,x)", "edge: K/x konstant",
  text("keines: K/x konstant", "Betriebsoptimum"), num(5, "PUG langfristig"))
assert sp.limit(sp.expand((x**2 / 2 + 20 * x) / x), x, 0, "+") == 20
V("betriebsoptimum", "betriebsoptimum(x^2/2+20*x,x)", "edge: ohne Fixkosten steigt K/x -> Randwert x->0",
  text("keines: K/x steigt", "Betriebsoptimum"), num(20, "PUG langfristig"))
V("betriebsoptimum", f"betriebsoptimum({K1T},7)", "edge: Zahl statt Variable", starts("Fehler"))
V("betriebsoptimum", "betriebsoptimum(a*x^2+100,x)", "edge: weitere Variable a im Term", starts("Fehler"))

# ---------------------------------------------------------------- betriebsminimum
V("betriebsminimum", f"betriebsminimum({K1T},x)", "Lehrbuch: xmin = 6, kurzfr. PUG 24",
  num(bm1[0], "Betriebsminimum"), num(bm1[1], "PUG kurzfristig"))
V("betriebsminimum", f"betriebsminimum({K4T},x)", "Lehrbuch: xmin = 45, kurzfr. PUG 19.75",
  num(bm4[0], "Betriebsminimum"), num(bm4[1], "PUG kurzfristig"))
V("betriebsminimum", f"betriebsminimum({K3T},x)", "Lehrbuch: kein inneres Minimum, Randwert x->0 = 20",
  text("keines: Kv/x steigt", "Betriebsminimum"), num(20, "PUG kurzfristig"))
V("betriebsminimum", f"betriebsminimum({KLT},x)", "Lehrbuch: lineare Kosten: Kv/x = 12 konstant",
  text("keines: Kv/x konstant", "Betriebsminimum"), num(12, "PUG kurzfristig"))
assert sp.diff(sp.expand((50 * sp.sqrt(x)) / x), x).subs(x, 1) < 0
V("betriebsminimum", "betriebsminimum(100+50*sqrt(x),x)", "edge: Kv/x fällt überall",
  text("keines: Kv/x fällt", "Betriebsminimum"), text("keine", "PUG kurzfristig"))
V("betriebsminimum", f"betriebsminimum({K1T},3)", "edge: Zahl statt Variable", starts("Fehler"))
V("betriebsminimum", "betriebsminimum(100+ln(x),x)", "edge: K(0) nicht definiert", starts("Fehler"))

# ---------------------------------------------------------------- kostenkehre
V("kostenkehre", f"kostenkehre({K1T},x)", "Lehrbuch: Kostenkehre bei x = 4", lst(kk1))
V("kostenkehre", f"kostenkehre({K4T},x)", "Lehrbuch: Kostenkehre bei x = 30", lst(kk4))
K5 = P("x^4/12-3*x^3/2+10*x^2+100")
kk5 = real_roots_num(sp.diff(K5, x, 2), lo=0)
assert kk5 == [4.0, 5.0]
V("kostenkehre", "kostenkehre(x^4/12-3*x^3/2+10*x^2+100,x)", "edge: zwei Stellen, aufsteigend sortiert", lst(kk5))
V("kostenkehre", f"kostenkehre({K3T},x)", "Lehrbuch: quadratisches K, keine Kostenkehre (progressiv)",
  text("Keine Kostenkehre: K''(x) = 0 hat keine Lösung x ≥ 0 (K'' > 0: progressiver Kostenverlauf)"))
assert real_roots_num(sp.diff(P("x^3+3*x^2+10*x+50"), x, 2), lo=0) == []
V("kostenkehre", "kostenkehre(x^3+3*x^2+10*x+50,x)", "edge: K''=0 nur bei x=-1 (nicht im Bereich x ≥ 0)",
  starts("Keine Kostenkehre"))
V("kostenkehre", f"kostenkehre({KLT},x)", "edge: lineares K", starts("Keine Kostenkehre: K''(x) = 0 für alle x"))
V("kostenkehre", f"kostenkehre({K1T},2)", "edge: Zahl statt Variable", starts("Fehler"))

# ---------------------------------------------------------------- stueckkosten / grenzkosten
assert fl(c1["Kq"].subs(x, 5)) == 44.6
V("stueckkosten", f"stueckkosten({K1T},x)", "Lehrbuch: K/x bei x=5: 44.6",
  eq(c1["Kq"], {"x": 5}), eq(c1["Kq"], AT))
V("stueckkosten", f"stueckkosten({K3T},x)", "Lehrbuch", eq(c3["Kq"], AT))
V("stueckkosten", f"stueckkosten({K4T},x)", "Lehrbuch", eq(c4["Kq"], AT))
assert c1["Kvq"].subs(x, 5) == 25
V("stueckkosten", "stueckkosten(x^3-12*x^2+60*x,x)", "Lehrbuch: variable Stückkosten Kv/x bei x=5: 25",
  eq(c1["Kvq"], {"x": 5}))
V("stueckkosten", f"stueckkosten({K1T},5)", "edge: Zahl statt Variable", starts("Fehler"))

V("grenzkosten", f"grenzkosten({K1T},x)", "Lehrbuch: K'(5) = 15",
  eq(c1["K1"], {"x": 5}), eq(c1["K1"], AT))
assert c1["K1"].subs(x, 5) == 15 and c1["K1"].subs(x, 7) == 39       # K'(xopt) = K̄(xopt)
V("grenzkosten", f"grenzkosten({K3T},x)", "Lehrbuch", eq(c3["K1"], AT))
V("grenzkosten", f"grenzkosten({K4T},x)", "Lehrbuch", eq(c4["K1"], AT))
V("grenzkosten", f"grenzkosten({KLT},x)", "Lehrbuch: lineare Kosten: K' = 12", eq(cl["K1"], AT))
V("grenzkosten", f"grenzkosten({K1T},2)", "edge: Zahl statt Variable", starts("Fehler"))

# ---------------------------------------------------------------- erloes
pN1, pN4 = P("120-6*x"), P("150-0.5*x")
E1 = sp.expand(pN1 * x)
eg = ieg
assert E1.subs(x, 5) == eg["E"] and sp.diff(E1, x).subs(x, 5) == eg["grenzerloes"]
V("erloes", "erloes(120-6*x,x)", "Lehrbuch: E(5)=450, E'(5)=60",
  eq(E1, {"x": 5}, "Erlös E(x)"), eq(sp.diff(E1, x), {"x": 5}, "Grenzerlös E'(x)"), eq(E1, AT, "Erlös E(x)"))
V("erloes", "erloes(75,x)", "Lehrbuch: fester Preis", eq(75 * x, AT, "Erlös E(x)"),
  eq(sp.Integer(75), AT, "Grenzerlös E'(x)"))
E4 = sp.expand(pN4 * x)
V("erloes", "erloes(150-0.5*x,x)", "Lehrbuch", eq(E4, AT, "Erlös E(x)"), eq(sp.diff(E4, x), AT, "Grenzerlös E'(x)"))
assert 20 * 375 == ibe["erloes_bei_x_u"]
V("erloes", "erloes(20,x)", "Lehrbuch: E(375) = 7500", eq(20 * x, {"x": 375}, "Erlös E(x)"))
V("erloes", "erloes(120-6*x,4)", "edge: Zahl statt Variable", starts("Fehler"))

# ---------------------------------------------------------------- gewinn / gewinnanalyse
ga1 = gewinn_analyse(c1["K"], pN1)
ga2 = gewinn_analyse(c1["K"], sp.Integer(75))
ga3 = gewinn_analyse(c3["K"], sp.Integer(60))
ga4 = gewinn_analyse(c4["K"], pN4)
gal = gewinn_analyse(cl["K"], sp.Integer(20))
for g_, item in ((ga1, i1), (ga2, i2), (ga3, i3), (ga4, i4)):
    e = item
    assert len(g_["zeros"]) == 2
    assert close(g_["zeros"][0], e["untere_gewinngrenze_x_u"]) and close(g_["zeros"][1], e["obere_gewinngrenze_x_o"])
    assert close(g_["xm"], e["gewinnmaximale_menge"]) and close(g_["gm"], e["maximaler_gewinn"])
for g_, item in ((ga1, i1), (ga4, i4)):
    assert close(g_["pc"], item["cournot_preis_p_C"]) and close(g_["xm"], item["cournot_menge_x_C"])
assert close(ga1["xm"], fl(2 + 2 * sp.sqrt(6))) and close(ga2["xm"], fl(4 + sp.sqrt(21)))
assert sp.expand(ga1["G"] - P(i1["gewinnfunktion"])) == 0
assert close(ga1["G"].subs(x, 5), eg["G"]) and close(ga1["G1"].subs(x, 5), eg["grenzgewinn"])
assert gal["zeros"] == [375.0] and close(gal["zeros"][0], ibe["untere_gewinngrenze_x_u"])

V("gewinn", f"gewinn({K1T},120-6*x,x)", "Lehrbuch: G(5) = 227",
  eq(ga1["G"], {"x": 5}), eq(ga1["G"], AT))
V("gewinn", f"gewinn({K1T},75,x)", "Lehrbuch: fester Preis 75", eq(ga2["G"], AT))
V("gewinn", f"gewinn({K3T},60,x)", "Lehrbuch", eq(ga3["G"], AT))
V("gewinn", f"gewinn({K4T},150-0.5*x,x)", "Lehrbuch", eq(ga4["G"], AT))
V("gewinn", f"gewinn({KLT},20,x)", "Lehrbuch: G = 8x-3000", eq(gal["G"], AT))
V("gewinn", f"gewinn({K1T},75,9)", "edge: Zahl statt Variable", starts("Fehler"))


def ga_checks(g_, cournot: bool) -> list[dict]:
    out = [eq(g_["G"], AT, "Gewinn G(x)"), num(g_["zeros"][0], "Gewinngrenze xu"), num(g_["zeros"][1], "Gewinngrenze xo"),
           num(g_["xm"], "gewinnmax. Menge"), num(g_["gm"], "max. Gewinn"), eq(g_["G1"], AT, "Grenzgewinn G'")]
    if cournot:
        out += [num(g_["xm"], "Cournot-Menge xC"), num(g_["pc"], "Cournot-Preis pC")]
    else:
        out += [text("entfällt: p fest", "Cournot-Menge xC"), text("entfällt: p fest", "Cournot-Preis pC")]
    return out


V("gewinnanalyse", f"gewinnanalyse({K1T},120-6*x,x)", "Lehrbuch: Monopol, Cournot xC = 2+2·√6", *ga_checks(ga1, True))
V("gewinnanalyse", f"gewinnanalyse({K1T},75,x)", "Lehrbuch: fester Preis, xmax = 4+√21", *ga_checks(ga2, False))
V("gewinnanalyse", f"gewinnanalyse({K3T},60,x)", "Lehrbuch: quadratisches K", *ga_checks(ga3, False))
V("gewinnanalyse", f"gewinnanalyse({K4T},150-0.5*x,x)", "Lehrbuch: Dezimalkoeffizienten", *ga_checks(ga4, True))
V("gewinnanalyse", f"gewinnanalyse({KLT},20,x)", "Lehrbuch: nur untere Gewinngrenze 375",
  eq(gal["G"], AT, "Gewinn G(x)"), num(375, "Gewinngrenze xu"), text("keine", "Gewinngrenze xo"),
  text("keine", "gewinnmax. Menge"), text("keiner", "max. Gewinn"), text("entfällt: p fest", "Cournot-Menge xC"))
Gn = P("10*x-(x^2+100)")
assert real_roots_num(Gn, lo=0) == [] and sp.solve(sp.diff(Gn, x), x) == [5] and Gn.subs(x, 5) == -75
V("gewinnanalyse", "gewinnanalyse(x^2+100,10,x)", "edge: keine Gewinnzone (G < 0 überall), Verlustminimum bei x = 5",
  text("keine", "Gewinngrenze xu"), text("keine", "Gewinngrenze xo"), num(5, "gewinnmax. Menge"), num(-75, "max. Gewinn"))
V("gewinnanalyse", "gewinnanalyse(5*x,5,x)", "edge: G = 0 für alle x", starts("Fehler"))
V("gewinnanalyse", f"gewinnanalyse({K1T},75,2)", "edge: Zahl statt Variable", starts("Fehler"))

# ---------------------------------------------------------------- marktgleichgew
def gleichgewicht(pa_txt, pn_txt):
    pa, pn = P(pa_txt), P(pn_txt)
    rs = [r for r in real_roots_num(pa - pn, lo=0) if fl(pn.subs(x, r)) >= 0]
    return pa, pn, rs


pa1, pn1_, r1 = gleichgewicht("2*x+40", "120-6*x")
assert r1 == [10.0] and close(brent_root(pa1 - pn1_, 0, 100), 10.0)
assert close(r1[0], i1["marktgleichgewicht_menge"]) and close(fl(pn1_.subs(x, r1[0])), i1["marktgleichgewicht_preis"])
V("marktgleichgew", "marktgleichgew(2*x+40,120-6*x,x)", "Lehrbuch: Menge 10, Preis 60",
  num(r1[0], "Gleichgew.-Menge"), num(pn1_.subs(x, r1[0]), "Gleichgew.-Preis"))
pa4, pn4_, r4 = gleichgewicht("0.25*x+30", "150-0.5*x")
assert close(r4[0], i4["marktgleichgewicht_menge"]) and close(fl(pn4_.subs(x, r4[0])), i4["marktgleichgewicht_preis"])
V("marktgleichgew", "marktgleichgew(0.25*x+30,150-0.5*x,x)", "Lehrbuch: Menge 160, Preis 70",
  num(r4[0], "Gleichgew.-Menge"), num(pn4_.subs(x, r4[0]), "Gleichgew.-Preis"))
paq, pnq, rq = gleichgewicht("x^2+10", "100-x^2")
assert len(rq) == 1 and close(rq[0], fl(sp.sqrt(45))) and close(brent_root(paq - pnq, 0, 50), rq[0])
V("marktgleichgew", "marktgleichgew(x^2+10,100-x^2,x)", "quadratische Preisfunktionen: x = √45, p = 55",
  num(rq[0], "Gleichgew.-Menge"), num(pnq.subs(x, sp.sqrt(45)), "Gleichgew.-Preis"))
_, _, rn = gleichgewicht("2*x+200", "120-6*x")
assert rn == []
V("marktgleichgew", "marktgleichgew(2*x+200,120-6*x,x)", "edge: Angebotspreis immer über Nachfragepreis",
  starts("Kein Marktgleichgewicht"))
_, _, rmm = gleichgewicht("x^2-6*x+20", "20-x")
assert rmm == [0.0, 5.0]
V("marktgleichgew", "marktgleichgew(x^2-6*x+20,20-x,x)", "edge: zwei Gleichgewichte (x = 0 und x = 5)",
  starts("Mehrere Marktgleichgewichte"))
V("marktgleichgew", "marktgleichgew(2*x+40,2*x+40,x)", "edge: pA = pN", starts("Fehler"))
V("marktgleichgew", "marktgleichgew(2*x+40,120-6*x,1)", "edge: Zahl statt Variable", starts("Fehler"))

# ---------------------------------------------------------------- hoechstpreis
assert pN1.subs(x, 0) == i1["hoechstpreis"] and pN4.subs(x, 0) == i4["hoechstpreis"]
V("hoechstpreis", "hoechstpreis(120-6*x,x)", "Lehrbuch: pN(0) = 120", num(120))
V("hoechstpreis", "hoechstpreis(150-0.5*x,x)", "Lehrbuch: pN(0) = 150", num(150))
V("hoechstpreis", "hoechstpreis(100*exp(-0.1*x),x)", "exponentielle Preis-Absatz-Funktion: pN(0) = 100", num(100))
V("hoechstpreis", "hoechstpreis(100/x,x)", "edge: pN(0) nicht definiert", starts("Fehler"))
V("hoechstpreis", "hoechstpreis(120-6*x,3)", "edge: Zahl statt Variable", starts("Fehler"))

# ---------------------------------------------------------------- saettigung
s1 = real_roots_num(pN1, lo=0, strict=True)
s4 = real_roots_num(pN4, lo=0, strict=True)
assert close(s1[0], i1["saettigungsmenge"]) and close(s4[0], i4["saettigungsmenge"])
V("saettigung", "saettigung(120-6*x,x)", "Lehrbuch: Sättigungsmenge 20", lst(s1))
V("saettigung", "saettigung(150-0.5*x,x)", "Lehrbuch: Sättigungsmenge 300", lst(s4))
sq = real_roots_num(P("100-x^2/4"), lo=0, strict=True)
assert sq == [20.0] and close(brent_root(P("100-x^2/4"), 1, 100), 20.0)
V("saettigung", "saettigung(100-x^2/4,x)", "quadratische Preisfunktion: nur die positive Nullstelle 20", lst(sq))
s2 = real_roots_num(P("(x-30)*(x-10)/10"), lo=0, strict=True)
assert s2 == [10.0, 30.0]
V("saettigung", "saettigung((x-30)*(x-10)/10,x)", "edge: zwei Nullstellen, aufsteigend sortiert", lst(s2))
V("saettigung", "saettigung(100+x,x)", "edge: keine positive Nullstelle", starts("Keine Sättigungsmenge"))
V("saettigung", "saettigung(0,x)", "edge: pN = 0", starts("Fehler"))
V("saettigung", "saettigung(120-6*x,5)", "edge: Zahl statt Variable", starts("Fehler"))

# ================================================================== physics
def x_table(fn: str, call: str, source: str, labels: list[str], values: list) -> None:
    V(fn, call, source, *[num(v, lab) for lab, v in zip(labels, values)])


# dichte ρ = m/V
for args, src in (((None, 540, 200), "Lehrbuch: ρ = 540/200 = 2.7"),
                  ((Fr("7.85"), None, 120), "Lehrbuch: m = ρ·V = 942"),
                  ((Fr("0.8"), 1000, None), "Lehrbuch: V = m/ρ = 1250")):
    rho, m, vol = args
    if rho is None:
        rho = Fr(m) / Fr(vol)
    elif m is None:
        m = rho * vol
    else:
        vol = Fr(m) / rho
    assert Fr(m) / Fr(vol) == rho
    call = "dichte(" + ",".join("x" if a is None else str(float(a) if isinstance(a, Fr) else a) for a in args) + ")"
    x_table("dichte", call, src, ["ρ", "m", "V"], [rho, m, vol])
V("dichte", "dichte(x,x,200)", "edge: zwei Unbekannte", starts("Fehler"))
V("dichte", "dichte(x,540,0)", "edge: V = 0", starts("Fehler"))
V("dichte", "dichte(-2,x,10)", "edge: negative Dichte", starts("Fehler"))

# kraft F = m·a
kk = {"F": 735.75, "W": 8829.0, "P": 441.45}      # textbook chain m = 75, a = 9.81, s = 12, t = 20
assert Fr(1200) * Fr("2.5") == 3000 and Fr(75) * Fr("9.81") == Fr(kk["F"]).limit_denominator(1000)
x_table("kraft", "kraft(x,1200,2.5)", "Lehrbuch: F = 1200·2.5 = 3000 N", ["F", "m", "a"], [3000, 1200, 2.5])
x_table("kraft", "kraft(x,75,9.81)", "Lehrbuch: F = 75·9.81 = 735.75 N", ["F"], [Fr(75) * Fr("9.81")])
x_table("kraft", "kraft(3000,x,2.5)", "Lehrbuch: Kraft, umgeformt m = F/a", ["m", "F", "a"], [Fr(3000) / Fr("2.5"), 3000, 2.5])
x_table("kraft", "kraft(-4800,1200,x)", "Lehrbuch: Kraft, umgeformt a = F/m (Bremsen, a < 0)", ["a"], [Fr(-4800) / 1200])
V("kraft", "kraft(3000,x,0)", "edge: a = 0 bei gesuchtem m", starts("Fehler"))
V("kraft", "kraft(-3000,x,2.5)", "edge: m wäre negativ", starts("Fehler"))
V("kraft", "kraft(x,0,2)", "edge: m = 0", starts("Fehler"))

# arbeit W = F·s
x_table("arbeit", "arbeit(x,3000,40)", "Lehrbuch: W = 3000·40 = 120000 J", ["W", "F", "s"], [120000, 3000, 40])
assert Fr("735.75") * 12 == Fr(kk["W"]).limit_denominator(100)
x_table("arbeit", "arbeit(x,735.75,12)", "Lehrbuch: W = 8829 J", ["W"], [Fr("735.75") * 12])
x_table("arbeit", "arbeit(120000,x,40)", "Lehrbuch: Arbeit, umgeformt F = W/s", ["F"], [Fr(120000) / 40])
x_table("arbeit", "arbeit(120000,3000,x)", "Lehrbuch: Arbeit, umgeformt s = W/F", ["s"], [Fr(120000) / 3000])
V("arbeit", "arbeit(120000,x,0)", "edge: s = 0 bei gesuchtem F", starts("Fehler"))
V("arbeit", "arbeit(120000,0,x)", "edge: F = 0 bei gesuchtem s", starts("Fehler"))
V("arbeit", "arbeit(5,6,7)", "edge: keine Unbekannte x", starts("Fehler"))

# leistung P = W/t
x_table("leistung", "leistung(x,120000,8)", "Lehrbuch: P = 120000/8 = 15000 W", ["P", "W", "t"], [15000, 120000, 8])
assert Fr(8829) / 20 == Fr(kk["P"]).limit_denominator(100)
x_table("leistung", "leistung(x,8829,20)", "Lehrbuch: P = 441.45 W", ["P"], [Fr(8829) / 20])
x_table("leistung", "leistung(15000,x,8)", "Lehrbuch: Leistung, umgeformt W = P·t", ["W"], [15000 * 8])
x_table("leistung", "leistung(15000,120000,x)", "Lehrbuch: Leistung, umgeformt t = W/P", ["t"], [Fr(120000) / 15000])
V("leistung", "leistung(x,100,0)", "edge: t = 0", starts("Fehler"))
V("leistung", "leistung(0,100,x)", "edge: P = 0 bei gesuchtem t", starts("Fehler"))
V("leistung", "leistung(-5,100,x)", "edge: t wäre negativ", starts("Fehler"))

# geschwindigkeit v = s/t
gi = {"v": 12.5, "v_in_km_h": 45}                # textbook: s = 150 m in t = 12 s
assert Fr(150) / 12 == Fr(gi["v"]).limit_denominator(10) and Fr(150) / 12 * Fr("3.6") == gi["v_in_km_h"]
x_table("geschwindigkeit", "geschwindigkeit(x,150,12)", "Lehrbuch: v = 12.5 m/s",
        ["v", "s", "t"], [Fr(150) / 12, 150, 12])
x_table("geschwindigkeit", "geschwindigkeit(12.5,x,12)", "Lehrbuch: gleichförmige Bewegung, umgeformt s = v·t", ["s"], [Fr("12.5") * 12])
ab = {"t1_h": 0.05, "t2_h": 1.2}                 # textbook: 5 km and 120 km at 100 km/h
assert Fr(5, 100) == Fr(ab["t1_h"]).limit_denominator(100) and Fr(120, 100) == Fr(ab["t2_h"]).limit_denominator(100)
x_table("geschwindigkeit", "geschwindigkeit(100,5,x)", "Lehrbuch: Beispiel Autobahn: 5 km bei 100 km/h -> t = 0.05 h = 3 min",
        ["t"], [Fr(5) / 100])
x_table("geschwindigkeit", "geschwindigkeit(100,120,x)", "Lehrbuch: Beispiel Autobahn: 120 km bei 100 km/h -> t = 1.2 h",
        ["t"], [Fr(120) / 100])
V("geschwindigkeit", "geschwindigkeit(x,150,0)", "edge: t = 0", starts("Fehler"))
V("geschwindigkeit", "geschwindigkeit(0,150,x)", "edge: v = 0 bei gesuchtem t", starts("Fehler"))
V("geschwindigkeit", "geschwindigkeit(x,x,1)", "edge: zwei Unbekannte", starts("Fehler"))

# beschleunigt v = a·t + v0
bi, bb = {"v": 25.0}, {"v": 8, "t_stillstand": 5}  # textbook: accelerating and braking
assert Fr("2.5") * 8 + 5 == bi["v"] and -4 * 3 + 20 == bb["v"] and Fr(0 - 20, -4) == bb["t_stillstand"]
x_table("beschleunigt", "beschleunigt(x,2.5,8,5)", "Lehrbuch: v = 2.5·8+5 = 25",
        ["v", "a", "t", "v0"], [25, 2.5, 8, 5])
x_table("beschleunigt", "beschleunigt(x,-4,3,20)", "Lehrbuch: v = 8", ["v"], [8])
x_table("beschleunigt", "beschleunigt(0,-4,x,20)", "Lehrbuch: Bremsen: Zeit bis Stillstand t = -v0/a = 5", ["t", "v"], [5, 0])
x_table("beschleunigt", "beschleunigt(25,x,8,5)", "Lehrbuch: umgeformt a = (v-v0)/t", ["a"], [Fr(25 - 5, 8)])
x_table("beschleunigt", "beschleunigt(25,2.5,8,x)", "Lehrbuch: umgeformt v0 = v-a·t", ["v0"], [25 - Fr("2.5") * 8])
V("beschleunigt", "beschleunigt(25,0,x,5)", "edge: a = 0 bei gesuchtem t", starts("Fehler"))
V("beschleunigt", "beschleunigt(25,x,0,5)", "edge: t = 0 bei gesuchtem a", starts("Fehler"))
V("beschleunigt", "beschleunigt(30,-4,x,20)", "edge: t wäre negativ (v wird beim Bremsen nie erreicht)", starts("Fehler"))
V("beschleunigt", "beschleunigt(x,2,-1,5)", "edge: negative Zeit", starts("Fehler"))

# ---------------------------------------------------------------- bewegung (v = s', a = s'')
# textbook cases: s(t), time t0, known s(t0), v(t0), a(t0)
WEG_ZEIT = [("t^3-6*t^2+9*t", sp.Integer(2), {"s_t": 2, "v_t": -3, "a_t": 0}),
            ("5*t^2+3*t", sp.Integer(2), {"s_t": 26, "v_t": 23, "a_t": 10}),
            ("20*t-2*t^2", sp.Integer(3), {"s_t": 42, "v_t": 8, "a_t": -4}),
            ("4*sin(2*t)", sp.pi / 6, {"s_t": 3.4641016151377544, "v_t": 4, "a_t": -13.856406460551018})]
for s_txt, t0, e in WEG_ZEIT:
    s_ = P(s_txt)
    v_, a_ = sp.diff(s_, t), sp.diff(s_, t, 2)
    assert close(fl(v_.subs(t, t0)), e["v_t"]) and close(fl(a_.subs(t, t0)), e["a_t"]) and close(fl(s_.subs(t, t0)), e["s_t"])
    fs = sp.lambdify(t, s_, "mpmath")
    tt = mp.mpf(str(sp.N(t0, 45)))
    assert abs(mp.diff(fs, tt) - mp.mpf(str(sp.N(v_.subs(t, t0), 45)))) < 1e-25
    assert abs(mp.diff(fs, tt, 2) - mp.mpf(str(sp.N(a_.subs(t, t0), 45)))) < 1e-25
    at = {"t": fl(t0)}
    V("bewegung", f"bewegung({s_txt},t)", f"Lehrbuch: v(t) = s'(t), a(t) = s''(t) bei t = {sp.sstr(t0)}",
      eq(s_, at, "s(t)"), eq(v_, at, "v(t) = s'(t)"), eq(a_, at, "a(t) = s''(t)"), eq(v_, {"t": 1.3}, "v(t) = s'(t)"))
V("bewegung", "bewegung(t^2,5)", "edge: Zahl statt Variable", starts("Fehler"))


# ---------------------------------------------------------------- bewegungausv / bewegungausa
def s_from_v(v_, s0):
    u = sp.Symbol("u", real=True)
    s_ = sp.simplify(s0 + sp.integrate(v_.subs(t, u), (u, 0, t)))
    assert sp.simplify(sp.diff(s_, t) - v_) == 0 and sp.simplify(s_.subs(t, 0) - s0) == 0
    fv = sp.lambdify(t, v_, "mpmath")
    assert abs(mp.quad(fv, [0, mp.mpf("1.3")]) + s0 - mp.mpf(str(sp.N(s_.subs(t, sp.Rational(13, 10)), 45)))) < 1e-25
    return s_


wi = {"s": 120}                                   # textbook: v = 2.5·t + 5, distance after 8 s
vlin = P("2.5*t+5")
slin = s_from_v(vlin, 0)
assert slin.subs(t, 8) == wi["s"]
V("bewegungausv", "bewegungausv(2.5*t+5,t,0)", "Lehrbuch: s(8) = 120",
  eq(slin, {"t": 8}, "s(t)"), eq(slin, {"t": 1.3}, "s(t)"), eq(vlin, {"t": 1.3}, "v(t)"), eq(sp.diff(vlin, t), {"t": 1.3}, "a(t) = v'(t)"))
iw2 = {"weg": 30.0}                               # textbook: distance for v = 3t² + 2 from t = 1 to 3
v2 = P("3*t^2+2")
s2_ = s_from_v(v2, 0)
assert s2_.subs(t, 3) - s2_.subs(t, 1) == 30 == iw2["weg"]
V("bewegungausv", "bewegungausv(3*t^2+2,t,0)", "Lehrbuch: Weg von t=1 bis t=3 = s(3)-s(1) = 30",
  eq(s2_, {"t": 3}, "s(t)"), eq(s2_, {"t": 1}, "s(t)"), eq(sp.diff(v2, t), {"t": 1.3}, "a(t) = v'(t)"))
v3 = P("8*cos(2*t)")
s3_ = s_from_v(v3, 0)
V("bewegungausv", "bewegungausv(8*cos(2*t),t,0)", "Lehrbuch: Weg-Zeit-Funktion umgekehrt: s = 4·sin(2t) (Bogenmaß)",
  eq(s3_, {"t": fl(sp.pi / 6)}, "s(t)"), eq(s3_, {"t": 1.3}, "s(t)"), eq(sp.diff(v3, t), {"t": 1.3}, "a(t) = v'(t)"))
v4 = P("20-4*t")
s4_ = s_from_v(v4, 10)
V("bewegungausv", "bewegungausv(20-4*t,t,10)", "Lehrbuch: Bremsen mit Startwert s0 = 10",
  eq(s4_, {"t": 3}, "s(t)"), eq(s4_, {"t": 1.3}, "s(t)"), eq(sp.Integer(-4), {"t": 1.3}, "a(t) = v'(t)"))
v5 = sp.exp(t)
s5_ = s_from_v(v5, 3)
V("bewegungausv", "bewegungausv(exp(t),t,3)", "Stammfunktion mit F(0) ≠ 0: s = e^t + 2",
  eq(s5_, {"t": 1.3}, "s(t)"), eq(s5_, {"t": 0}, "s(t)"))
v6 = sp.Rational(25, 2)
s6_ = s_from_v(v6, 0)
assert s6_.subs(t, 12) == 150
V("bewegungausv", "bewegungausv(12.5,t,0)", "Lehrbuch: gleichförmige Bewegung: s = v·t, s(12) = 150",
  eq(s6_, {"t": 12}, "s(t)"), eq(sp.Integer(0), {"t": 1.3}, "a(t) = v'(t)"))
V("bewegungausv", "bewegungausv(1/t,t,0)", "edge: Stammfunktion bei t = 0 nicht definiert", starts("Fehler"))
V("bewegungausv", "bewegungausv(2*t,5,0)", "edge: Zahl statt Variable", starts("Fehler"))


def from_a(a_, v0, s0):
    v_ = s_from_v(a_, v0)          # same integration step: v = v0 + ∫_0^t a
    s_ = s_from_v(v_, s0)
    return v_, s_


va, sa = from_a(sp.Rational(5, 2), 5, 0)
assert sa.subs(t, 8) == 120
V("bewegungausa", "bewegungausa(2.5,t,5,0)", "Lehrbuch: v = a·t+v0, s(8) = 120",
  eq(va, {"t": 1.3}, "v(t)"), eq(sa, {"t": 8}, "s(t)"), eq(sa, {"t": 1.3}, "s(t)"), eq(sp.Rational(5, 2), {"t": 1.3}, "a(t)"))
vb, sb = from_a(P("6*t-12"), 9, 0)
assert sp.expand(sb - P("t^3-6*t^2+9*t")) == 0
V("bewegungausa", "bewegungausa(6*t-12,t,9,0)", "Lehrbuch: Weg-Zeit-Funktion umgekehrt: s = t³-6t²+9t",
  eq(vb, {"t": 2}, "v(t)"), eq(sb, {"t": 2}, "s(t)"), eq(sb, {"t": 1.3}, "s(t)"))
vc, sc = from_a(P("-16*sin(2*t)"), 8, 0)
assert sp.simplify(sc - 4 * sp.sin(2 * t)) == 0
V("bewegungausa", "bewegungausa(-16*sin(2*t),t,8,0)", "Lehrbuch: Weg-Zeit-Funktion umgekehrt: s = 4·sin(2t) (Bogenmaß)",
  eq(vc, {"t": 1.3}, "v(t)"), eq(sc, {"t": 1.3}, "s(t)"), eq(sc, {"t": fl(sp.pi / 6)}, "s(t)"))
vd, sd = from_a(sp.Integer(-4), 20, 0)
V("bewegungausa", "bewegungausa(-4,t,20,0)", "Lehrbuch: v(3) = 8, Stillstand bei t = 5",
  eq(vd, {"t": 3}, "v(t)"), eq(vd, {"t": 5}, "v(t)"), eq(sd, {"t": 1.3}, "s(t)"))
ve, se = from_a(1 / (t + 1) ** 2, 0, 0)
V("bewegungausa", "bewegungausa(1/(t+1)^2,t,0,0)", "nicht konstante Beschleunigung: v = 1-1/(t+1), s = t-ln(t+1)",
  eq(ve, {"t": 1.3}, "v(t)"), eq(se, {"t": 1.3}, "s(t)"), eq(se, {"t": 0}, "s(t)"))
V("bewegungausa", "bewegungausa(1/t,t,0,0)", "edge: Stammfunktion bei t = 0 nicht definiert", starts("Fehler"))
V("bewegungausa", "bewegungausa(2,7,0,0)", "edge: Zahl statt Variable", starts("Fehler"))

# ------------------------------------------------------------------ write
out = HERE / "p13_wirtschaft_technik.json"
out.write_text(json.dumps(VECTORS, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
counts: dict[str, int] = {}
for v in VECTORS:
    counts[v["fn"]] = counts.get(v["fn"], 0) + 1
print(f"{len(VECTORS)} vectors written to {out.name}")
for k in sorted(counts):
    print(f"  {k}: {counts[k]}")
