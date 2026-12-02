#!/usr/bin/env python3
"""Independent expected values for package p08_analysis1 (differential and integral calculus of one variable).

Run this script to (re)write ``p08_analysis1.json`` next to it:

    .venv/bin/python tests/vectors/p08_analysis1_expected.py

Nothing here calls the Basic emulator.  Every expected value is computed from the usual
textbook rules (difference quotient, derivative rules and table, antiderivatives, definite
integrals, areas, volumes of revolution, arc length, tangent and normal, curve sketching)
with sympy (exact) and cross-checked with mpmath (numeric quadrature, numeric
differentiation, root finding) by a route that differs from the Basic code:

* derivatives: sympy.diff, cross-checked with mpmath.diff at a point;
* f'(x0): sympy.diff + subs, cross-checked with the limit of the difference quotient;
* antiderivatives: checked by differentiating (sympy), definite integrals with
  sympy.integrate and mpmath.quad;
* areas: the interval is split at the zeros of f (sympy.solveset on the interval)
  and the absolute values of the piece integrals are added (the Basic code integrates
  abs(f) directly); cross-check mpmath.quad(|f|);
* arc length: mpmath.quad(sqrt(1+f'^2)) (the Basic code uses arcLen);
* stationary / inflection points: sympy.solve of f' = 0 / f'' = 0, classification by the
  sign of f' left and right of the point (first-derivative test; the Basic code uses
  the higher-derivative test), y = f(x0);
* mean value theorem: sympy.solveset on the open interval;
* limits: sympy.limit, one-sided limits for the "no limit" message.

String cells of label tables that contain lists are compared with the ``equals`` check
against ``string({...})`` so that the comparison is the same in Auto and Approximate mode.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import mpmath as mp
import sympy as sp

mp.mp.dps = 40

HERE = Path(__file__).resolve().parent
REL = "rel 1e-10"
ABS = "abs 1e-10"

x, t, h, r, y, a, b, c, s, u = sp.symbols("x t h r y a b c s u", real=True)
VECTORS: list[dict] = []


# ------------------------------------------------------------------ helpers
def ctext(e) -> str:
    """sympy expression -> calculator text as a user types it (prefix minus allowed in vectors)."""
    txt = sp.sstr(sp.sympify(e))
    txt = txt.replace("**", "^").replace(" ", "")
    txt = re.sub(r"\blog\(", "ln(", txt)
    txt = re.sub(r"\bAbs\(", "abs(", txt)
    txt = re.sub(r"\bE\b", "exp(1)", txt)
    return txt


def fl(e) -> float:
    return float(sp.N(sp.sympify(e), 30))


def tol_for(v: float, rel: str = REL, ab: str = ABS) -> str:
    return ab if abs(v) < 1e-12 else rel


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


def mat(rows, tol: str = ABS) -> dict:
    return {"matrix": [[fl(v) for v in row] for row in rows], "tol": tol}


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


def fnum(f, var, x0) -> mp.mpf:
    """numeric value of a sympy expression at a point (mpmath)."""
    g = sp.lambdify(var, f, "mpmath")
    return g(mp.mpf(x0) if not isinstance(x0, mp.mpf) else x0)


def check_derivative(f, var, d, pts=(0.37, 1.21, 2.3)) -> None:
    """d must be the derivative of f: compare with mpmath numeric differentiation."""
    g = sp.lambdify(var, f, "mpmath")
    gd = sp.lambdify(var, d, "mpmath")
    for p in pts:
        assert abs(mp.diff(g, mp.mpf(p)) - gd(mp.mpf(p))) < mp.mpf(10) ** -20, (f, d, p)


def quad(f, var, lo, hi) -> mp.mpf:
    g = sp.lambdify(var, f, "mpmath")
    return mp.quad(g, [fl(lo), fl(hi)] if lo != -sp.oo and hi != sp.oo else [lo, hi])


def area(f, var, lo, hi):
    """Exact area: split at the zeros of f inside (lo,hi), add the absolute piece integrals."""
    if fl(lo) > fl(hi):
        lo, hi = hi, lo
    zs = sp.solveset(sp.Eq(f, 0), var, sp.Interval.open(lo, hi))
    pts = [lo] + sorted(zs, key=fl) + [hi]
    total = 0
    for p, q in zip(pts, pts[1:]):
        total += sp.Abs(sp.integrate(f, (var, p, q)))
    total = sp.nsimplify(sp.simplify(total)) if not total.has(sp.Float) else total
    g = sp.lambdify(var, sp.Abs(f), "mpmath")
    numeric = mp.quad(g, [fl(p) for p in pts] if hi != sp.oo else [fl(p) for p in pts[:-1]] + [mp.inf])
    assert abs(numeric - mp.mpf(fl(total))) < mp.mpf(10) ** -12, (f, total, numeric)
    return total


def first_derivative_test(f, var, x0):
    """1 = maximum, -1 = minimum, 0 = no extremum, by the sign of f' left and right of x0."""
    d = sp.diff(f, var)
    eps = mp.mpf(10) ** -6
    left = fnum(d, var, mp.mpf(fl(x0)) - eps)
    right = fnum(d, var, mp.mpf(fl(x0)) + eps)
    if left > 0 > right:
        return 1
    if left < 0 < right:
        return -1
    return 0


def changes_sign(g, var, x0) -> bool:
    eps = mp.mpf(10) ** -6
    return fnum(g, var, mp.mpf(fl(x0)) - eps) * fnum(g, var, mp.mpf(fl(x0)) + eps) < 0


def real_roots(g, var):
    """Real zeros of g (sympy.solveset over the reals; the expression must have finitely many)."""
    sol = sp.solveset(sp.Eq(sp.factor(g), 0), var, sp.S.Reals)
    if sol == sp.S.EmptySet:
        return []
    assert isinstance(sol, sp.FiniteSet), (g, sol)
    return sorted(sol, key=fl)


def extrema(f, var):
    rows = []
    for x0 in real_roots(sp.diff(f, var), var):
        rows.append([x0, sp.simplify(f.subs(var, x0)), first_derivative_test(f, var, x0)])
    return rows


def inflections(f, var):
    f2 = sp.diff(f, var, 2)
    return [[x0, sp.simplify(f.subs(var, x0))] for x0 in real_roots(f2, var) if changes_sign(f2, var, x0)]


def msg(head: str, value: str, tail: str) -> dict:
    """full message check; the number in the middle is formatted by string() in the document mode."""
    return {"equals": f'"{head}"&string({value})&"{tail}"', "at": {}}


def strlist(values) -> str:
    return "string({" + ",".join(ctext(v) for v in values) + "})"


VAR_ERR = "Fehler"

# ======================================================================== derivatives
def vectors_ableitung() -> None:
    cases = [
        ("x^2*sin(x)", x**2 * sp.sin(x), "Lehrbuch: Produktregel", {"x": 1.3}),
        ("(x^2+1)/(x-3)", (x**2 + 1) / (x - 3), "Lehrbuch: Quotientenregel", {"x": 1.3}),
        ("sin(x^2)", sp.sin(x**2), "Lehrbuch: Kettenregel", {"x": 1.3}),
        ("ln(x)/ln(10)", sp.log(x) / sp.log(10), "Lehrbuch: Tabelle log_a(x), a=10", {"x": 1.3}),
        ("tan(x)", sp.tan(x), "Lehrbuch: Tabelle tan(x): 1+tan²(x) = 1/cos²(x)", {"x": 0.7}),
        ("2^x", 2**x, "Lehrbuch: Tabelle a^x: ln(a)·a^x", {"x": 1.3}),
        ("1/tan(x)", 1 / sp.tan(x), "Lehrbuch: cot(t): -1-cot²(t)", {"x": 0.7}),
        ("sqrt(4*x+1)", sp.sqrt(4 * x + 1), "Lehrbuch: Kettenregel", {"x": 2}),
    ]
    for txt, f, src, at in cases:
        d = sp.diff(f, x)
        check_derivative(f, x, d, pts=(0.37, 0.61, 1.21))
        V("ableitung", f"ableitung({txt},x)", src, eq(d, at))
    # derivative table rule check: cot' = -1-cot^2
    assert sp.simplify(sp.diff(1 / sp.tan(t), t) - (-1 - 1 / sp.tan(t) ** 2)) == 0
    # chain rule with variable t
    f = sp.exp(-t**2 / 2)
    V("ableitung", "ableitung(exp(-t^2/2),t)", "Lehrbuch: Kettenregel (e^(-t²/2))'", eq(sp.diff(f, t), {"t": 0.7}))
    V("ableitung", "ableitung(x^2,3)", "edge: Zahl statt Variable", starts(VAR_ERR))


def vectors_ableitung2() -> None:
    f = x**3 - 6 * x**2 + 9 * x + 2
    d2 = sp.diff(f, x, 2)
    assert sp.expand(d2 - (6 * x - 12)) == 0
    V("ableitung2", "ableitung2(x^3-6*x^2+9*x+2,x)", "Lehrbuch: zweite Ableitung", eq(d2, {"x": 1.3}))
    f = sp.exp(x**3 - 3 * x + 2)
    d2 = sp.diff(f, x, 2)
    assert close(d2.subs(x, -1), -6 * sp.exp(4))      # h''(-1) = -6e^4
    V("ableitung2", "ableitung2(exp(x^3-3*x+2),x)", "Lehrbuch: h'' für die Art der Extremstellen",
      eq(d2, {"x": 0.4}))
    V("ableitung2", "limit(ableitung2(exp(x^3-3*x+2),x),x,-1)", "Lehrbuch: h''(-1) = -6·e^4 < 0 (Maximum)",
      num(-6 * sp.exp(4)))
    V("ableitung2", "ableitung2(sin(x),x)", "Lehrbuch: Tabelle sin/cos (Bogenmaß)", eq(-sp.sin(x), {"x": 0.7}))
    V("ableitung2", "ableitung2(x^2,2)", "edge: Zahl statt Variable", starts(VAR_ERR))


def vectors_ableitungn() -> None:
    f = x**5 - 2 * x**3
    V("ableitungn", "ableitungn(x^5-2*x^3,x,3)", "Lehrbuch: höhere Ableitung", eq(sp.diff(f, x, 3), {"x": 1.3}))
    V("ableitungn", "ableitungn(x^4,x,4)", "Lehrbuch: x^4: f''''(0) = 24 > 0 (Minimum)",
      num(sp.diff(x**4, x, 4)))
    V("ableitungn", "ableitungn(exp(2*x),x,5)", "Lehrbuch: Tabelle e^x mit g(x)=f(k·x)", eq(32 * sp.exp(2 * x), {"x": 0.3}))
    V("ableitungn", "ableitungn(sin(x),x,0)", "edge: n = 0 liefert f", eq(sp.sin(x), {"x": 0.7}))
    V("ableitungn", "ableitungn(sin(x),x,4)", "Lehrbuch: Tabelle sin (Bogenmaß): 4. Ableitung = sin", eq(sp.sin(x), {"x": 0.7}))
    V("ableitungn", "ableitungn(x^5,x,-1)", "edge: negative Ordnung", starts(VAR_ERR))
    V("ableitungn", "ableitungn(x^5,x,1.5)", "edge: keine ganze Zahl", starts(VAR_ERR))
    V("ableitungn", "ableitungn(x^5,2,2)", "edge: Zahl statt Variable", starts(VAR_ERR))


def diffquot_limit(f, var, x0):
    """Difference quotient: f'(x0) = lim_{dx->0} (f(x0+dx)-f(x0))/dx (independent of sympy.diff)."""
    return sp.limit((f.subs(var, x0 + h) - f.subs(var, x0)) / h, h, 0)


def vectors_ableitungan() -> None:
    cases = [
        ("x^2+1", x**2 + 1, 2, "2", "Lehrbuch: Differenzialquotient"),
        ("x^3", x**3, 2, "2", "Lehrbuch: Differenzialquotient"),
        ("sin(x)", sp.sin(x), sp.pi / 3, "pi/3", "Lehrbuch: Differenzialquotient (Bogenmaß)"),
        ("100*1.05^x", 100 * sp.Rational(105, 100) ** x, 10, "10", "Lehrbuch: Differenzialquotient"),
    ]
    for txt, f, x0, x0txt, src in cases:
        val = sp.diff(f, x).subs(x, x0)
        assert close(val, diffquot_limit(f, x, x0))
        V("ableitungan", f"ableitungan({txt},x,{x0txt})", src, num(val))
    f = x**2 - x - 1
    assert diffquot_limit(f, x, 2) == 3
    V("ableitungan", "ableitungan(x^2-x-1,x,2)", "Lehrbuch: momentane Änderung", num(3))
    f = sp.exp(-x / 2) * sp.sin(x)
    val = sp.diff(f, x).subs(x, 1)
    V("ableitungan", "ableitungan(exp(-x/2)*sin(x),x,1)", "Lehrbuch", num(val))
    V("ableitungan", "ableitungan(5*t^2,t,2)", "Lehrbuch: Momentangeschwindigkeit x(t)=5t², ẋ(2)",
      num(diffquot_limit(5 * t**2, t, 2)))
    for txt, f, x0, x0txt in [
        ("t^2.5", t ** sp.Rational(5, 2), 2, "2"),
        ("1/tan(t)", 1 / sp.tan(t), sp.Rational(7, 10), "0.7"),
        ("ln(t)/ln(10)", sp.log(t) / sp.log(10), 2, "2"),
        ("3^t", 3**t, 2, "2"),
    ]:
        val = sp.diff(f, t).subs(t, x0)
        assert close(val, diffquot_limit(f, t, x0))
        V("ableitungan", f"ableitungan({txt},t,{x0txt})", "Lehrbuch", num(val))
    for ftxt, f, x0, x0txt in [("tan(x)", sp.tan(x), sp.pi / 4, "pi/4"),
                               ("exp(-x/2)", sp.exp(-x / 2), 2, "2"),
                               ("ln(x)/ln(10)", sp.log(x) / sp.log(10), 5, "5")]:
        val = sp.diff(f, x).subs(x, x0)
        assert close(val, diffquot_limit(f, x, x0))
        V("ableitungan", f"ableitungan({ftxt},x,{x0txt})", "Lehrbuch: Tabelle", num(val))
    V("ableitungan", "ableitungan(x^3,x,a)", "symbolische Stelle: f'(a) = 3a²", eq(3 * a**2, {"a": 1.7}))
    V("ableitungan", "ableitungan(abs(x),x,0)", "edge: Knick, nicht differenzierbar (Lehrbuch Anmerkung)",
      msg("Fehler: f ist an der Stelle x0 = ", "0", " nicht differenzierbar (z. B. Knick)"))
    V("ableitungan", "ableitungan(1/x,x,0)", "edge: Polstelle, f nicht definiert",
      msg("Fehler: f ist an der Stelle x0 = ", "0", " nicht definiert (Polstelle oder Sprung)"))
    V("ableitungan", "ableitungan(sin(x),x,1)", "Bogenmaß: cos(1) als Dezimalzahl (auch in einem Dokument in Grad)",
      num(sp.cos(1)))
    V("ableitungan", "ableitungan(x^(1/3),x,0)", "edge: senkrechte Tangente", starts("Fehler: f'(x0) existiert nicht"))
    V("ableitungan", "ableitungan(x^2,5,1)", "edge: Zahl statt Variable", starts(VAR_ERR))


# ================================================================== checkers (group 30)
def vectors_istableitung() -> None:
    ok_cases = [
        ("x^2*sin(x)", "2*x*sin(x)+x^2*cos(x)", x**2 * sp.sin(x), 2 * x * sp.sin(x) + x**2 * sp.cos(x),
         "Lehrbuch: Produktregel"),
        ("(x^2+1)/(x-3)", "(2*x*(x-3)-(x^2+1)*1)/(x-3)^2", (x**2 + 1) / (x - 3),
         (2 * x * (x - 3) - (x**2 + 1)) / (x - 3) ** 2, "Lehrbuch: Quotientenregel"),
        ("sin(x^2)", "cos(x^2)*2*x", sp.sin(x**2), sp.cos(x**2) * 2 * x, "Lehrbuch: Kettenregel"),
        ("ln(x^2+1)", "1/(x^2+1)*2*x", sp.log(x**2 + 1), 2 * x / (x**2 + 1), "Lehrbuch: Kettenregel"),
        ("tan(x)", "1/cos(x)^2", sp.tan(x), 1 / sp.cos(x) ** 2, "Lehrbuch: Tabelle tan: 1+tan² = 1/cos²"),
        ("sin(x)^2", "sin(2*x)", sp.sin(x) ** 2, sp.sin(2 * x), "Lehrbuch: Kettenregel, Ergebnis in anderer Form"),
        ("3*sin(t)+2*t^2", "3*cos(t)+4*t", 3 * sp.sin(t) + 2 * t**2, 3 * sp.cos(t) + 4 * t,
         "Lehrbuch: Linearität"),
        ("a*x^2", "2*a*x", a * x**2, 2 * a * x, "Parameter a: exakter Vergleich"),
    ]
    for ftxt, mtxt, f, m, src in ok_cases:
        x_ = t if f.has(t) else x
        assert sp.simplify(sp.diff(f, x_) - m) == 0
        V("istableitung", f"istableitung({ftxt},{'t' if x_ == t else 'x'},{mtxt})", src, starts("RICHTIG"))
    bad_cases = [
        ("x^2*sin(x)", "2*x*cos(x)", x**2 * sp.sin(x), 2 * x * sp.cos(x), "typischer Fehler: (f·g)' = f'·g'"),
        ("sqrt(4*x+1)", "1/(2*sqrt(4*x+1))", sp.sqrt(4 * x + 1), 1 / (2 * sp.sqrt(4 * x + 1)),
         "typischer Fehler: innere Ableitung vergessen (Lehrbuch Kettenregel)"),
        ("exp(-x^2)", "exp(-x^2)", sp.exp(-x**2), sp.exp(-x**2), "typischer Fehler: e^(…)' ohne innere Ableitung"),
    ]
    for ftxt, mtxt, f, m, src in bad_cases:
        assert sp.simplify(sp.diff(f, x) - m) != 0
        V("istableitung", f"istableitung({ftxt},x,{mtxt})", src, starts("FALSCH: richtig ist f' = "))
    V("istableitung", "istableitung(a*x^2,x,2*x)", "Parameter: Zahlenprobe nicht möglich", starts("UNKLAR"))
    V("istableitung", "istableitung(x^2,2,2*x)", "edge: Zahl statt Variable", starts(VAR_ERR))


def vectors_iststammfkt() -> None:
    ok_cases = [
        ("2*sin(3*x)+exp(-x)", "-2/3*cos(3*x)-exp(-x)", 2 * sp.sin(3 * x) + sp.exp(-x),
         -sp.Rational(2, 3) * sp.cos(3 * x) - sp.exp(-x), "x", "Lehrbuch: Probe durch Differenzieren"),
        ("-x^4+2*x^3-x^2-3*x+2", "-x^5/5+x^4/2-x^3/3-3*x^2/2+2*x", -x**4 + 2 * x**3 - x**2 - 3 * x + 2,
         -x**5 / 5 + x**4 / 2 - x**3 / 3 - 3 * x**2 / 2 + 2 * x, "x", "Lehrbuch"),
        ("3*exp(-t/2)", "-6*exp(-t/2)", 3 * sp.exp(-t / 2), -6 * sp.exp(-t / 2), "t", "Lehrbuch"),
        ("2*sin(3*x)+exp(-x)", "-2/3*cos(3*x)-exp(-x)+7", 2 * sp.sin(3 * x) + sp.exp(-x),
         -sp.Rational(2, 3) * sp.cos(3 * x) - sp.exp(-x) + 7, "x", "Lehrbuch: F(x)+C: Konstante erlaubt"),
        ("1/x", "ln(abs(x))", 1 / x, sp.log(sp.Abs(x)), "x", "Lehrbuch: Tabelle x^q, q=-1: ln|x|"),
        ("tan(x)", "-ln(abs(cos(x)))", sp.tan(x), -sp.log(sp.Abs(sp.cos(x))), "x", "Lehrbuch: Tabelle tan(x)"),
        ("ln(x)", "x*ln(x)-x", sp.log(x), x * sp.log(x) - x, "x", "Lehrbuch: Tabelle ln(x)"),
        ("(2*x+3)^4", "(2*x+3)^5/10", (2 * x + 3) ** 4, (2 * x + 3) ** 5 / 10, "x",
         "Lehrbuch: lineare Substitution F(a·x+b)/a"),
        ("0.5+7.5*t", "0.5*t+3.75*t^2", sp.Rational(1, 2) + sp.Rational(15, 2) * t, t / 2 + sp.Rational(15, 4) * t**2,
         "t", "Lehrbuch: Fed batch V(t)"),
    ]
    for ftxt, mtxt, f, m, v, src in ok_cases:
        var = t if v == "t" else x
        dm = sp.diff(m, var)
        for p in (0.37, 1.21, 2.3):
            assert abs(fl(dm.subs(var, p)) - fl(f.subs(var, p))) < 1e-12
        V("iststammfkt", f"iststammfkt({ftxt},{v},{mtxt})", src, starts("RICHTIG"))
    bad = [("x^2", "x^3", "typischer Fehler: Exponent nicht erhöht/geteilt"),
           ("sin(3*x)", "-cos(3*x)", "typischer Fehler: Faktor 1/3 vergessen (Lehrbuch g(x)=f(k·x))"),
           ("exp(-x)", "exp(-x)", "typischer Fehler: Vorzeichen bei e^(-x)")]
    for ftxt, mtxt, src in bad:
        V("iststammfkt", f"iststammfkt({ftxt},x,{mtxt})", src, starts("FALSCH: F' = "))
    V("iststammfkt", "iststammfkt(x^2,3,x^3/3)", "edge: Zahl statt Variable", starts(VAR_ERR))


# ====================================================================== integrals
def vectors_stammfunktion() -> None:
    f = 2 * sp.sin(3 * x) + sp.exp(-x)
    F = -sp.Rational(2, 3) * sp.cos(3 * x) - sp.exp(-x)
    assert sp.simplify(sp.diff(F, x) - f) == 0
    V("stammfunktion", "stammfunktion(2*sin(3*x)+exp(-x),x)", "Lehrbuch", eq(F, {"x": 0.7}))
    p = -x**4 + 2 * x**3 - x**2 - 3 * x + 2
    P = -x**5 / 5 + x**4 / 2 - x**3 / 3 - 3 * x**2 / 2 + 2 * x
    assert sp.expand(sp.diff(P, x) - p) == 0
    V("stammfunktion", "stammfunktion(-x^4+2*x^3-x^2-3*x+2,x)", "Lehrbuch", eq(P, {"x": 0.7}))
    V("stammfunktion", "stammfunktion(3*exp(-t/2),t)", "Lehrbuch", eq(-6 * sp.exp(-t / 2), {"t": 0.7}))
    V("stammfunktion", "stammfunktion(3*x^2-4*x+5,x)", "Lehrbuch: Unbestimmtes Integral",
      eq(x**3 - 2 * x**2 + 5 * x, {"x": 0.7}))
    # linear substitution: compare F(1)-F(0), the constant of integration may differ
    F = (2 * x + 3) ** 5 / 10
    val = F.subs(x, 1) - F.subs(x, 0)
    V("stammfunktion", "limit(stammfunktion((2*x+3)^4,x),x,1)-limit(stammfunktion((2*x+3)^4,x),x,0)",
      "Lehrbuch: lineare Substitution, F(1)-F(0)", num(val))
    # 1/x -> ln|x| : derivative of the result must be 1/x also for negative x
    V("stammfunktion", "derivative(stammfunktion(1/x,x),x)", "Lehrbuch: Tabelle q = -1: F = ln(|x|)",
      eq(1 / x, {"x": -1.7}))
    V("stammfunktion", "limit(stammfunktion(1/x,x),x,-1)-limit(stammfunktion(1/x,x),x,-3)",
      "Lehrbuch: Tabelle q = -1, negatives Intervall", num(-sp.log(3)))
    V("stammfunktion", "stammfunktion(x^2,4)", "edge: Zahl statt Variable", starts(VAR_ERR))


def vectors_bestintegral() -> None:
    p = -x**4 + 2 * x**3 - x**2 - 3 * x + 2
    val = sp.integrate(p, (x, -1, 1))
    assert val == sp.Rational(44, 15)
    V("bestintegral", "bestintegral(-x^4+2*x^3-x^2-3*x+2,x,-1,1)", "Lehrbuch", num(val))
    val = sp.integrate(3 * sp.exp(-t / 2), (t, 0, 3))
    V("bestintegral", "bestintegral(3*exp(-t/2),t,0,3)", "Lehrbuch", num(val))
    V("bestintegral", "bestintegral(1.4,t,0,5)", "Lehrbuch: Klimagerät 1,4 L/s, 5 s", num(sp.Rational(7)))
    val = sp.integrate(sp.Rational(1, 2) * sp.sin(sp.Rational(2, 5) * sp.pi * t), (t, 0, sp.Rational(5, 2)))
    assert close(val, 5 / (2 * sp.pi))
    V("bestintegral", "bestintegral(0.5*sin(0.4*pi*t),t,0,2.5)", "Lehrbuch: Atemluft (Bogenmaß!)", num(val))
    V("bestintegral", "bestintegral(0.5+7.5*t,t,0,2)", "Lehrbuch: Fed batch V(2)",
      num(sp.integrate(sp.Rational(1, 2) + sp.Rational(15, 2) * t, (t, 0, 2))))
    V("bestintegral", "bestintegral(0.5+7.5*s,s,0,t)", "Lehrbuch: V(t) = 0,5·t+3,75·t²",
      eq(t / 2 + sp.Rational(15, 4) * t**2, {"t": 2.3}))
    V("bestintegral", "bestintegral(3*x^2-4*x+5,x,1,3)", "Lehrbuch: Bestimmtes Integral",
      num(sp.integrate(3 * x**2 - 4 * x + 5, (x, 1, 3))))
    V("bestintegral", "bestintegral(x^2-4,x,0,3)", "Lehrbuch: orientiertes Integral",
      num(sp.integrate(x**2 - 4, (x, 0, 3))))
    V("bestintegral", "bestintegral(x^2-x-1,x,0,2)", "Lehrbuch: vorzeichenbehaftete Fläche",
      num(sp.integrate(x**2 - x - 1, (x, 0, 2))))
    V("bestintegral", "bestintegral(sin(x),x,0,2*pi)", "Lehrbuch: Integral 0, Fläche 4",
      num(0, tol=ABS))
    V("bestintegral", "bestintegral(12*exp(-t/4),t,0,4)", "Lehrbuch: Massestrom",
      num(sp.integrate(12 * sp.exp(-t / 4), (t, 0, 4))))
    V("bestintegral", "bestintegral(3*t^2+2,t,1,3)", "Lehrbuch: Weg aus Geschwindigkeit",
      num(sp.integrate(3 * t**2 + 2, (t, 1, 3))))
    val = sp.integrate(2 * sp.sin(3 * x) + sp.exp(-x), (x, 0, 1))
    assert abs(mp.quad(lambda z: 2 * mp.sin(3 * z) + mp.exp(-z), [0, 1]) - mp.mpf(fl(val))) < 1e-14
    V("bestintegral", "bestintegral(2*sin(3*x)+exp(-x),x,0,1)", "Lehrbuch: F(1)-F(0)", num(val))
    V("bestintegral", "bestintegral(1/x,x,-3,-1)", "Lehrbuch: Tabelle ln|x|",
      num(-sp.log(3)))
    # linear substitution and table rows: definite integrals F(b)-F(a)
    for ftxt, f, lo, hi, lotxt, hitxt in [
        ("cos(3*x-1)", sp.cos(3 * x - 1), 0, 2, "0", "2"),
        ("exp(-x/2+1)", sp.exp(-x / 2 + 1), 0, 2, "0", "2"),
        ("1/(2*x+1)", 1 / (2 * x + 1), 0, 4, "0", "4"),
        ("sqrt(5-2*x)", sp.sqrt(5 - 2 * x), 0, 2, "0", "2"),
        ("tan(x)", sp.tan(x), 0, sp.pi / 4, "0", "pi/4"),
        ("exp(-x/2)", sp.exp(-x / 2), 0, 2, "0", "2"),
        ("ln(x)/ln(10)", sp.log(x) / sp.log(10), 1, 10, "1", "10"),
        ("ln(x)", sp.log(x), 1, sp.E, "1", "exp(1)"),
    ]:
        val = sp.integrate(f, (x, lo, hi))
        assert abs(quad(f, x, lo, hi) - mp.mpf(fl(val))) < 1e-14
        V("bestintegral", f"bestintegral({ftxt},x,{lotxt},{hitxt})", "Lehrbuch: F(b)-F(a)", num(val))
    # initial value problem: y(x) = y(0) + integral of y' from 0 to x
    Y = -3 + sp.integrate(2 * s**2 - s + 1, (s, 0, x))
    V("bestintegral", "bestintegral(2*s^2-s+1,s,0,x)-3", "Lehrbuch: y = 2x³/3 - x²/2 + x - 3",
      eq(Y, {"x": 1.3}))
    X = 1 + sp.integrate(3 * sp.exp(-s), (s, 0, t))
    V("bestintegral", "bestintegral(3*exp(-s),s,0,t)+1", "Lehrbuch: X(t) = 4 - 3e^(-t)", eq(X, {"t": 1.3}))
    V("bestintegral", "bestintegral(cos(x),x,0,1)", "Bogenmaß: sin(1) als Dezimalzahl", num(sp.sin(1)))
    V("bestintegral", "bestintegral(x^2,x,a,b)", "Lehrbuch: F(b)-F(a) mit Parametern", eq(b**3 / 3 - a**3 / 3, {"a": 0.4, "b": 1.7}))
    V("bestintegral", "bestintegral(1/x,x,-1,1)", "edge: Polstelle im Intervall", starts("Fehler: das Integral existiert nicht"))
    V("bestintegral", "bestintegral(1/x^2,x,-1,1)", "edge: divergentes Integral", starts("Fehler: das Integral divergiert"))
    V("bestintegral", "bestintegral(x,1,0,1)", "edge: Zahl statt Variable", starts(VAR_ERR))


def vectors_flaeche() -> None:
    A = area(x**2 - 4, x, 0, 3)
    V("flaeche", "flaeche(x^2-4,x,0,3)", "Lehrbuch: Integral -3, Fläche 23/3", num(A))
    V("flaeche", "flaeche(x^2-4,x,3,0)", "edge: Grenzen vertauscht", num(A))
    A = area(sp.sin(x), x, 0, 2 * sp.pi)
    assert close(A, 4)
    V("flaeche", "flaeche(sin(x),x,0,2*pi)", "Lehrbuch: geometrische Fläche 4", num(A))
    V("flaeche", "flaeche(x^2-x-1,x,0,2)", "Lehrbuch: Fläche statt orientiertem Integral",
      num(area(x**2 - x - 1, x, 0, 2)))
    V("flaeche", "flaeche(x^3-x,x,-1,1)", "Lehrbuch: Fläche mit Vorzeichenwechsel", num(area(x**3 - x, x, -1, 1)))
    V("flaeche", "flaeche(exp(-x),x,0,infinity)", "unbeschränktes Intervall", num(1))
    V("flaeche", "flaeche(3*x^2-4*x+5,x,1,3)", "Lehrbuch: ohne Vorzeichenwechsel: Fläche = Integral",
      num(area(3 * x**2 - 4 * x + 5, x, 1, 3)))
    V("flaeche", "flaeche(cos(x),x,0,1)", "Bogenmaß: sin(1) als Dezimalzahl", num(sp.sin(1)))
    V("flaeche", "flaeche(x^2,x,0,c)", "edge: Grenze ist keine Zahl", starts("Fehler: die Grenzen"))
    V("flaeche", "flaeche(1/x,x,-1,1)", "edge: Polstelle, Fläche unendlich", starts("Fehler"))


def vectors_flaechezwischen() -> None:
    A = area((x + 2) - x**2, x, -1, 2)
    V("flaechezwischen", "flaechezwischen(x+2,x^2,x,-1,2)", "Lehrbuch", num(A))
    V("flaechezwischen", "flaechezwischen(x^2,x+2,x,-1,2)", "edge: f und g vertauscht", num(A))
    V("flaechezwischen", "flaechezwischen(x+2,x^2,x,2,-1)", "edge: Grenzen vertauscht", num(A))
    V("flaechezwischen", "flaechezwischen(x^3,x,x,-1,1)", "Graphen schneiden sich im Intervall (x=0)",
      num(area(x**3 - x, x, -1, 1)))
    V("flaechezwischen", "flaechezwischen(sin(x),cos(x),x,0,pi)", "Schnitt bei π/4 (Bogenmaß)",
      num(area(sp.sin(x) - sp.cos(x), x, 0, sp.pi)))
    V("flaechezwischen", "flaechezwischen(cos(x),0,x,0,1)", "Bogenmaß: sin(1) als Dezimalzahl", num(sp.sin(1)))
    V("flaechezwischen", "flaechezwischen(x,x^2,x,0,b)", "edge: Grenze ist keine Zahl", starts("Fehler: die Grenzen"))


def vectors_mittelwertfkt() -> None:
    for ftxt, f, lo, hi, lotxt, hitxt in [
        ("x^2", x**2, 0, 3, "0", "3"),
        ("sin(x)", sp.sin(x), 0, sp.pi, "0", "pi"),
        ("20+5*exp(-x/10)", 20 + 5 * sp.exp(-x / 10), 0, 10, "0", "10"),
    ]:
        m = sp.integrate(f, (x, lo, hi)) / (hi - lo)
        V("mittelwertfkt", f"mittelwertfkt({ftxt},x,{lotxt},{hitxt})", "Lehrbuch: Linearer Mittelwert", num(m))
    V("mittelwertfkt", "mittelwertfkt(x^2,x,0,b)", "Lehrbuch: Mittelwert mit Parameter b", eq(b**2 / 3, {"b": 1.7}))
    V("mittelwertfkt", "mittelwertfkt(x^2,x,3,0)", "Grenzen vertauscht: gleicher Mittelwert", num(3))
    V("mittelwertfkt", "mittelwertfkt(cos(x),x,0,1)", "Bogenmaß: sin(1) als Dezimalzahl", num(sp.sin(1)))
    V("mittelwertfkt", "mittelwertfkt(x,x,2,2)", "edge: a = b (Division durch 0)", starts("Fehler"))


def vectors_rotvolumen() -> None:
    for ftxt, f, lo, hi, lotxt, hitxt in [
        ("sqrt(x)", sp.sqrt(x), 0, 4, "0", "4"),
        ("x^2", x**2, 0, 2, "0", "2"),
        ("exp(x/2)", sp.exp(x / 2), 0, 2, "0", "2"),
        ("sqrt(25-x^2)", sp.sqrt(25 - x**2), -5, 5, "-5", "5"),
    ]:
        vol = sp.pi * sp.integrate(f**2, (x, lo, hi))
        V("rotvolumenx", f"rotvolumenx({ftxt},x,{lotxt},{hitxt})", "Lehrbuch: Rotation um die x-Achse", num(vol))
    V("rotvolumenx", "rotvolumenx(sqrt(25-x^2),x,5,-5)", "edge: Grenzen vertauscht (Kugel r=5)", num(sp.Rational(500, 3) * sp.pi))
    V("rotvolumenx", "rotvolumenx(1/x,x,1,infinity)", "unbeschränktes Intervall (Gabriels Horn)", num(sp.pi))
    V("rotvolumenx", "rotvolumenx(sqrt(cos(x)),x,0,1)", "Bogenmaß: π·sin(1) als Dezimalzahl", num(sp.pi * sp.sin(1)))
    V("rotvolumenx", "rotvolumenx(1/x,x,0,1)", "edge: Volumen unendlich", starts("Fehler"))
    V("rotvolumenx", "rotvolumenx(r,x,0,h)", "Zylinder: Rotation von y = r ergibt π·r²·h (Parameter r, h)", eq(sp.pi * r**2 * h, {"r": 1.3, "h": 0.7}))
    for gtxt, g, lo, hi, lotxt, hitxt in [
        ("sqrt(y)", sp.sqrt(y), 0, 4, "0", "4"),
        ("y^2", y**2, 0, 2, "0", "2"),
        ("ln(y)", sp.log(y), 1, sp.E, "1", "exp(1)"),
        ("(y-1)/2", (y - 1) / 2, 1, 5, "1", "5"),
    ]:
        vol = sp.pi * sp.integrate(g**2, (y, lo, hi))
        V("rotvolumeny", f"rotvolumeny({gtxt},y,{lotxt},{hitxt})", "Lehrbuch: Rotation um die y-Achse", num(vol))
    V("rotvolumeny", "rotvolumeny(sqrt(y),y,4,0)", "edge: Grenzen vertauscht", num(8 * sp.pi))
    V("rotvolumeny", "rotvolumeny(sqrt(y),3,0,4)", "edge: Zahl statt Variable", starts(VAR_ERR))
    V("rotvolumeny", "rotvolumeny(sqrt(cos(y)),y,0,1)", "Bogenmaß: π·sin(1) als Dezimalzahl", num(sp.pi * sp.sin(1)))
    V("rotvolumeny", "rotvolumeny(1/y,y,0,1)", "edge: Volumen unendlich", starts("Fehler"))


def vectors_bogenlaenge() -> None:
    for ftxt, f, lo, hi, lotxt, hitxt in [
        ("x^(3/2)", x ** sp.Rational(3, 2), 0, 4, "0", "4"),
        ("x^2", x**2, 0, 1, "0", "1"),
        ("(exp(x)+exp(-x))/2", (sp.exp(x) + sp.exp(-x)) / 2, 0, 1, "0", "1"),
        ("3*x/4+1", 3 * x / 4 + 1, 0, 8, "0", "8"),
        ("sin(x)", sp.sin(x), 0, sp.pi, "0", "pi"),
    ]:
        integrand = sp.sqrt(1 + sp.diff(f, x) ** 2)
        sv = quad(integrand, x, lo, hi)
        V("bogenlaenge", f"bogenlaenge({ftxt},x,{lotxt},{hitxt})", "Lehrbuch: Bogenlänge",
          {"value": float(sv), "tol": "rel 1e-9"})
    V("bogenlaenge", "bogenlaenge(x^2,x,1,0)", "edge: Grenzen vertauscht",
      {"value": float(quad(sp.sqrt(1 + 4 * x**2), x, 0, 1)), "tol": "rel 1e-9"})
    V("bogenlaenge", "bogenlaenge(x^2,x,0,b)", "edge: Grenze ist keine Zahl", starts("Fehler: die Grenzen"))
    V("bogenlaenge", "bogenlaenge(x^2,2,0,1)", "edge: Zahl statt Variable", starts(VAR_ERR))


# ===================================================================== tangent / normal
def tangent(f, var, x0):
    y0 = f.subs(var, x0)
    k = sp.diff(f, var).subs(var, x0)
    return sp.simplify(y0), sp.simplify(k), sp.simplify(y0 - k * x0)


def vectors_tangente() -> None:
    f = x**2 - x - 1
    y0, k, d = tangent(f, x, -sp.Rational(3, 2))
    assert (y0, k, d) == (sp.Rational(11, 4), -4, -sp.Rational(13, 4))     # known tangent: y = -4x - 13/4
    V("tangente", "tangente(x^2-x-1,x,-3/2)", "Lehrbuch: Tangente an f(x)=x²-x-1 in x0=-3/2",
      num(-sp.Rational(3, 2), "x0"), num(y0, "y0 = f(x0)"), num(k, "Steigung k"), num(d, "Abschnitt d"),
      eq(k * x + d, {"x": 1.3}, "Tangente: y ="))
    f = sp.log(x) / sp.log(10)
    y0, k, d = tangent(f, x, 10)
    V("tangente", "tangente(log(x,10),x,10)", "Lehrbuch: Tangente an y = lg(x) in x = 10",
      num(y0, "y0 = f(x0)"), num(k, "Steigung k"), num(d, "Abschnitt d"), eq(k * x + d, {"x": 3.7}, "Tangente: y ="))
    for ftxt, f, x0, x0txt in [("x^3", x**3, 2, "2"),
                                    ("exp(2*x)", sp.exp(2 * x), 0, "0"),
                                    ("sqrt(x)", sp.sqrt(x), 4, "4")]:
        y0, k, d = tangent(f, x, x0)
        V("tangente", f"tangente({ftxt},x,{x0txt})", "Lehrbuch: Tangente y = f(x0) + f'(x0)·(x - x0)",
          num(k, "Steigung k"), num(d, "Abschnitt d"), eq(k * x + d, {"x": 1.3}, "Tangente: y ="))
    V("tangente", "tangente(x^2-x-1,x,1/2)", "Lehrbuch: waagrechte Tangente y = -5/4 im Tiefpunkt",
      num(0, "Steigung k"), num(-sp.Rational(5, 4), "Abschnitt d"))
    y0, k, d = tangent(sp.sin(x), x, sp.pi)
    V("tangente", "tangente(sin(x),x,pi)", "Lehrbuch: sin' = cos (Bogenmaß): k = -1", num(k, "Steigung k"), num(d, "Abschnitt d"))
    V("tangente", "tangente(x^2,x,a)", "symbolische Stelle a", eq(2 * a * x - a**2, {"x": 1.3, "a": 0.6}, "Tangente: y ="))
    V("tangente", "tangente(x^(1/3),x,0)", "edge: senkrechte Tangente x = 0",
      text("unendlich (senkrecht)", "Steigung k"), eq('"x = "&string(0)', {}, "Tangente"))
    V("tangente", "tangente(abs(x),x,0)", "edge: Knick, keine Tangente (Lehrbuch Anmerkung)",
      msg("Fehler: f ist an der Stelle x0 = ", "0", " nicht differenzierbar (z. B. Knick) – keine Tangente"))
    V("tangente", "tangente(1/x,x,0)", "edge: f nicht definiert",
      msg("Fehler: f ist an der Stelle x0 = ", "0", " nicht definiert – keine Tangente"))
    y0, k, d = tangent(sp.sin(x), x, 1)
    V("tangente", "tangente(sin(x),x,1)", "Bogenmaß: k = cos(1), d = sin(1)-cos(1) als Dezimalzahlen",
      num(y0, "y0 = f(x0)"), num(k, "Steigung k"), num(d, "Abschnitt d"),
      eq(f"{fl(k)!r}*x+{fl(d)!r}", {"x": 1.3}, "Tangente: y ="))


def vectors_normale() -> None:
    f = x**2 - x - 1
    y0, k, d = tangent(f, x, -sp.Rational(3, 2))
    kn = -1 / k
    dn = y0 - kn * (-sp.Rational(3, 2))
    # independent check: the normal passes through P and is orthogonal to the tangent direction (1, k)
    assert sp.simplify(kn * k + 1) == 0 and sp.simplify(kn * (-sp.Rational(3, 2)) + dn - y0) == 0
    V("normale", "normale(x^2-x-1,x,-3/2)", "Lehrbuch: Normale zur Tangente y = -4x - 13/4",
      num(y0, "y0 = f(x0)"), num(k, "f'(x0)"), num(kn, "Steigung k"), num(dn, "Abschnitt d"),
      eq(kn * x + dn, {"x": 1.3}, "Normale: y ="))
    y0, k, d = tangent(x**3, x, 1)
    V("normale", "normale(x^3,x,1)", "Lehrbuch: Ableitung x^q: k_T = 3, k_N = -1/3",
      num(-sp.Rational(1, 3), "Steigung k"), num(y0 + sp.Rational(1, 3), "Abschnitt d"))
    y0, k, d = tangent(sp.sin(x), x, sp.pi)
    V("normale", "normale(sin(x),x,pi)", "Bogenmaß: f'(π) = -1, Normale y = x - π",
      num(1, "Steigung k"), num(-sp.pi, "Abschnitt d"), eq(x - sp.pi, {"x": 1.3}, "Normale: y ="))
    V("normale", "normale(x^2-x-1,x,1/2)", "edge: waagrechte Tangente → senkrechte Normale x = 1/2",
      text("unendlich (senkrecht)", "Steigung k"), eq('"x = "&string(1/2)', {}, "Normale"))
    V("normale", "normale(x^(1/3),x,0)", "edge: senkrechte Tangente → waagrechte Normale y = 0",
      num(0, "Steigung k"), num(0, "Abschnitt d"))
    V("normale", "normale(abs(x),x,0)", "edge: Knick",
      msg("Fehler: f ist an der Stelle x0 = ", "0", " nicht differenzierbar (z. B. Knick) – keine Normale"))
    y0, k, d = tangent(sp.sin(x), x, 1)
    V("normale", "normale(sin(x),x,1)", "Bogenmaß: f'(1) = cos(1), Normale als Dezimalzahlen",
      num(k, "f'(x0)"), num(-1 / k, "Steigung k"), num(y0 - (-1 / k) * 1, "Abschnitt d"))


# ========================================================================= zeros
def vectors_nullstellen() -> None:
    zs = real_roots(x**2 - x - 1, x)
    assert len(zs) == 2
    V("nullstellen", "nullstellen(x^2-x-1,x)", "Lehrbuch: Nullstellen von f(x)=x²-x-1", lst(zs))
    V("nullstellen", "nullstellen(x^2-5*x+6,x)", "Lehrbuch", lst(real_roots(x**2 - 5 * x + 6, x)))
    V("nullstellen", "nullstellen(exp(x),x)", "Lehrbuch: Exponentialfunktion ohne Nullstelle",
      text("Keine reellen Nullstellen"))
    V("nullstellen", "nullstellen(x^3-3*x,x)", "Sortierung (3 Nullstellen)", lst(real_roots(x**3 - 3 * x, x)))
    V("nullstellen", "nullstellen(x^4-5*x^2+4,x)", "Sortierung (4 Nullstellen)", lst(real_roots(x**4 - 5 * x**2 + 4, x)))
    root = [z for z in sp.Poly(x**3 - 6 * x**2 + 9 * x + 2, x).nroots(n=30) if abs(sp.im(z)) < 1e-20]
    assert len(root) == 1
    V("nullstellen", "nullstellen(x^3-6*x^2+9*x+2,x)", "Lehrbuch: Testfunktion, eine reelle Nullstelle (numerisch)",
      lst([sp.re(root[0])], tol="rel 1e-9"))
    V("nullstellen", "nullstellen(ln(x),x)", "Lehrbuch: Tabelle ln(x)", lst([1]))
    assert real_roots(sp.atan(x) - 1, x) == [sp.tan(1)]
    V("nullstellen", "nullstellen(arctan(x)-1,x)", "Bogenmaß: x = tan(1) als Dezimalzahl", lst([sp.tan(1)]))
    tz = real_roots(200 * (1 - sp.exp(-sp.Rational(2, 100) * t)) - 100, t)
    assert len(tz) == 1 and close(tz[0], 50 * sp.log(2))
    V("nullstellen", "nullstellen(200*(1-exp(-0.02*t))-100,t)", "Lehrbuch: S(t) = 100 kg nach t = 50·ln 2 min",
      lst(tz, tol="rel 1e-9"))
    # 1500*exp(-0.104*x/7.2) = 1000 (x = 28.07) is NOT a vector: the emulator's zeros() does not
    # finish for exp() with a non-round decimal rate (reported as an emulator issue).
    V("nullstellen", "nullstellen(0,x)", "edge: Nullfunktion", starts("Jede Zahl"))
    V("nullstellen", "nullstellen(5,x)", "edge: konstante Funktion ≠ 0", starts("Keine Nullstellen: f ist konstant"))
    V("nullstellen", "nullstellen(x^2=4,x)", "edge: Gleichung statt Term", starts("Fehler"))
    V("nullstellen", "nullstellen(x^2-4,2)", "edge: Zahl statt Variable", starts(VAR_ERR))


def vectors_extremstellen() -> None:
    f = x**2 - x - 1
    rows = extrema(f, x)
    assert rows == [[sp.Rational(1, 2), -sp.Rational(5, 4), -1]]
    V("extremstellen", "extremstellen(x^2-x-1,x)", "Lehrbuch: Extremstelle von f(x)=x²-x-1: Minimum (1/2|-5/4)",
      mat(rows))
    rows = extrema(x**3 - 3 * x, x)
    V("extremstellen", "extremstellen(x^3-3*x,x)", "Lehrbuch: Max bei -1, Min bei 1", mat(rows))
    f = sp.exp(x**3 - 3 * x + 2)
    rows = extrema(f, x)
    assert rows[0][2] == 1 and rows[1][2] == -1 and close(rows[0][1], sp.exp(4))
    V("extremstellen", "extremstellen(exp(x^3-3*x+2),x)", "Lehrbuch: Max bei -1 mit e^4, Min bei 1 mit 1",
      mat(rows, tol="abs 1e-9"))
    V("extremstellen", "extremstellen(x^3,x)", "Lehrbuch: Achtung: Sattelstelle", mat(extrema(x**3, x)))
    V("extremstellen", "extremstellen(x^4,x)", "Lehrbuch: f''(0) = 0 → höhere Ableitungen",
      mat(extrema(x**4, x)))
    V("extremstellen", "extremstellen(x^3-6*x^2+9*x+2,x)", "Lehrbuch: Testfunktion",
      mat(extrema(x**3 - 6 * x**2 + 9 * x + 2, x)))
    V("extremstellen", "extremstellen(x+1/x,x)", "Funktion mit Polstelle", mat(extrema(x + 1 / x, x)))
    # silo: A(r) = 3πr² + 2V/r with V = 1178
    V_ = 1178
    A = 3 * sp.pi * r**2 + 2 * V_ / r
    rows = extrema(A, r)
    assert len(rows) == 1 and rows[0][2] == -1
    V("extremstellen", "extremstellen(3*pi*r^2+2356/r,r)", "Lehrbuch: Silo: A(r) = 3πr² + 2V/r, V = 1178 m³",
      mat(rows, tol="abs 1e-8"))
    rows = extrema(sp.atan(x**2 + 2), x)
    assert rows == [[0, sp.atan(2), -1]]
    V("extremstellen", "extremstellen(arctan(x^2+2),x)", "Bogenmaß: Tiefpunkt y = arctan(2) als Dezimalzahl", mat(rows))
    # x^(4/3): f'(0) = 0 but f''(0) is not finite -> the derivative test cannot decide (Art = 2)
    f = x ** sp.Rational(4, 3)
    assert sp.diff(f, x).subs(x, 0) == 0 and not sp.diff(f, x, 2).subs(x, 0).is_finite
    V("extremstellen", "extremstellen(x^(4/3),x)", "edge: f''(0) nicht definiert, Art 2 (nicht entscheidbar)",
      mat([[0, 0, 2]]))
    V("extremstellen", "extremstellen(exp(x),x)", "Lehrbuch: e^x: keine waagrechte Tangente", starts("Keine Extremstellen"))
    V("extremstellen", "extremstellen(5,x)", "edge: konstante Funktion", starts("Keine Extremstellen: f ist konstant"))
    V("extremstellen", "extremstellen(2*x+1,x)", "edge: lineare Funktion", starts("Keine Extremstellen: f' = "))
    V("extremstellen", "extremstellen(a*x^2+b*x,x)", "edge: Parameter, Art nicht bestimmbar", starts("Stellen mit f' = 0"))
    V("extremstellen", "extremstellen(x^2,2)", "edge: Zahl statt Variable", starts(VAR_ERR))


def vectors_wendestellen() -> None:
    f = x**3 - 6 * x**2 + 9 * x + 2
    V("wendestellen", "wendestellen(x^3-6*x^2+9*x+2,x)", "Lehrbuch: zweite Ableitung f'' = 6x-12",
      mat(inflections(f, x)))
    V("wendestellen", "wendestellen(x^4-6*x^2,x)", "Sortierung (2 Wendestellen)", mat(inflections(x**4 - 6 * x**2, x)))
    rows = inflections(x * sp.exp(-x), x)
    V("wendestellen", "wendestellen(x*exp(-x),x)", "Exponentialfunktion: Wendestelle x = 2", mat(rows))
    V("wendestellen", "wendestellen(x^3+arctan(x^3+2),x)", "Bogenmaß: Wendepunkt (0|arctan(2)), zwei weitere numerisch",
      mat(inflections_numeric(x**3 + sp.atan(x**3 + 2), x), tol="abs 1e-9"))
    V("wendestellen", "wendestellen(x^5,x)", "f'' = f''' = f'''' = 0, f^(5) ≠ 0: Wendestelle", mat(inflections(x**5, x)))
    V("wendestellen", "wendestellen(x^3,x)", "Lehrbuch: Sattelstelle von x³ ist Wendestelle", mat(inflections(x**3, x)))
    assert inflections(x**4, x) == []
    V("wendestellen", "wendestellen(x^4,x)", "Lehrbuch: x^4: f''(0) = 0 ohne Vorzeichenwechsel", starts("Keine Wendestellen"))
    f = x ** sp.Rational(7, 3)
    assert sp.diff(f, x, 2).subs(x, 0) == 0 and not sp.diff(f, x, 3).subs(x, 0).is_finite
    V("wendestellen", "wendestellen(x^(7/3),x)", "edge: 3. Ableitung bei 0 nicht definiert, nicht entscheidbar",
      starts("Keine sichere Wendestelle"))
    V("wendestellen", "wendestellen(x^2,x)", "edge: f'' ≠ 0", starts("Keine Wendestellen"))
    V("wendestellen", "wendestellen(3*x+1,x)", "edge: lineare Funktion", starts("Keine Wendestellen"))
    V("wendestellen", "wendestellen(x^3,1)", "edge: Zahl statt Variable", starts(VAR_ERR))


def inflections_numeric(f, var):
    """Inflection points of f whose f'' is a rational function: real roots of the numerator
    (mpmath polyroots via sympy nroots), sign change of f'' checked numerically."""
    f2 = sp.together(sp.diff(f, var, 2))
    num_, _ = sp.fraction(f2)
    roots = [sp.re(z) for z in sp.Poly(sp.expand(num_), var).nroots(n=40, maxsteps=200) if abs(sp.im(z)) < 1e-30]
    rows = []
    for z in sorted(set(roots), key=fl):
        z = sp.Integer(0) if abs(z) < 1e-30 else z
        if changes_sign(f2, var, z):
            rows.append([z, f.subs(var, z)])
    return rows


def kd_rows(f):
    """Independent curve sketch: f', f'', sorted zeros, extremum x, inflection x."""
    zs = real_roots(f, x)
    ex = [row[0] for row in extrema(f, x) if row[2] != 0]
    wp = [row[0] for row in inflections(f, x)]
    return sp.diff(f, x), sp.diff(f, x, 2), zs, ex, wp


def vectors_kurvendisk() -> None:
    f = x**3 - 6 * x**2 + 9 * x + 2
    d1, d2, zs, ex, wp = kd_rows(f)
    V("kurvendisk", "kurvendisk(x^3-6*x^2+9*x+2,x)", "Lehrbuch: Kurvendiskussion (Testfunktion)",
      eq(d1, {"x": 1.3}, "f'(x)"), eq(d2, {"x": 1.3}, "f''(x)"), num(f.subs(x, 0), "y-Abschnitt f(0)"),
      eq(strlist(ex), {}, "Extremstellen"), eq(strlist(wp), {}, "Wendestellen"))
    f = x**2 - x - 1
    d1, d2, zs, ex, wp = kd_rows(f)
    V("kurvendisk", "kurvendisk(x^2-x-1,x)", "Lehrbuch: laufendes Beispiel f(x)=x²-x-1",
      eq(strlist(zs), {}, "Nullstellen"), num(-1, "y-Abschnitt f(0)"), eq(strlist(ex), {}, "Extremstellen"),
      text("keine", "Wendestellen"))
    f = x**3 - 3 * x
    d1, d2, zs, ex, wp = kd_rows(f)
    V("kurvendisk", "kurvendisk(x^3-3*x,x)", "Lehrbuch",
      eq(strlist(zs), {}, "Nullstellen"), eq(strlist(ex), {}, "Extremstellen"), eq(strlist(wp), {}, "Wendestellen"))
    V("kurvendisk", "kurvendisk(ln(x),x)", "Lehrbuch: Tabelle ln(x): f(0) nicht definiert",
      eq(1 / x, {"x": 1.3}, "f'(x)"), eq(strlist([1]), {}, "Nullstellen"), text("nicht definiert", "y-Abschnitt f(0)"),
      text("keine", "Extremstellen"), text("keine", "Wendestellen"))
    V("kurvendisk", "kurvendisk(sqrt(x-1),x)", "f(0) nicht reell", text("nicht reell definiert", "y-Abschnitt f(0)"),
      eq(strlist([1]), {}, "Nullstellen"))
    d1, d2, zs, ex, wp = kd_rows(x**4)
    V("kurvendisk", "kurvendisk(x^4,x)", "Lehrbuch: x^4: Minimum, keine Wendestelle", eq(strlist(ex), {}, "Extremstellen"),
      text("keine", "Wendestellen"))
    d1, d2, zs, ex, wp = kd_rows(x * sp.exp(-x))
    V("kurvendisk", "kurvendisk(x*exp(-x),x)", "Exponentialfunktion", eq(strlist(zs), {}, "Nullstellen"),
      eq(strlist(ex), {}, "Extremstellen"), eq(strlist(wp), {}, "Wendestellen"), num(0, "y-Abschnitt f(0)"))
    d1, d2, zs, ex, wp = kd_rows(sp.atan(x + 2))
    assert zs == [-2] and ex == [] and wp == [-2]
    V("kurvendisk", "kurvendisk(arctan(x+2),x)", "Bogenmaß: f(0) = arctan(2) als Dezimalzahl",
      num(sp.atan(2), "y-Abschnitt f(0)"), eq(strlist(zs), {}, "Nullstellen"), text("keine", "Extremstellen"),
      eq(strlist(wp), {}, "Wendestellen"))
    V("kurvendisk", "kurvendisk(x^(7/3),x)", "edge: Art bei x = 0 nicht entscheidbar (3. Ableitung nicht definiert)",
      eq('"nicht entscheidbar bei "&string({0})', {}, "Extremstellen"),
      eq('"nicht entscheidbar bei "&string({0})', {}, "Wendestellen"))
    V("kurvendisk", "kurvendisk(0,x)", "edge: Nullfunktion", text("jede Zahl (f = 0)", "Nullstellen"),
      text("keine", "Extremstellen"))
    V("kurvendisk", "kurvendisk(x^2,3)", "edge: Zahl statt Variable", starts(VAR_ERR))


# ===================================================================== table, MVT, limit
def vectors_wertetabelle() -> None:
    f = x**2 - x - 1
    xs = list(range(-3, 5))
    rows = [[v, f.subs(x, v)] for v in xs]
    V("wertetabelle", "wertetabelle(x^2-x-1,x,-3,4,1)", "Lehrbuch: Wertetabelle für f(x)=x²-x-1", mat(rows))
    f = x**3 - 2 * x
    xs = [sp.Rational(k, 2) for k in range(-4, 5)]
    V("wertetabelle", "wertetabelle(x^3-2*x,x,-2,2,0.5)", "Lehrbuch",
      mat([[v, f.subs(x, v)] for v in xs]))
    V("wertetabelle", "wertetabelle(x^2,x,2,0,-1)", "absteigende Schrittweite", mat([[2, 4], [1, 1], [0, 0]]))
    S = sp.Rational(3, 2) * sp.exp(-sp.Rational(1, 20) * t)
    V("wertetabelle", "wertetabelle(1.5*exp(-0.05*t),t,0,15,5)", "Lehrbuch: Salzlösung S(t)=1,5·e^(-0,05t), S(15) ≈ 0,709 kg",
      mat([[v, S.subs(t, v)] for v in (0, 5, 10, 15)], tol="abs 1e-12"))
    V("wertetabelle", "wertetabelle(sin(x),x,0,2,1)", "Bogenmaß: sin(1), sin(2) als Dezimalzahlen",
      mat([[v, sp.sin(v)] for v in (0, 1, 2)], tol="abs 1e-12"))
    V("wertetabelle", "wertetabelle(1/x,x,-1,1,1)", "edge: Definitionslücke → undef", {"cell": [2, 2], "value": "undef"},
      {"cell": [3, 2], "value": 1.0, "tol": ABS})
    V("wertetabelle", "wertetabelle(x,x,0,1,0)", "edge: Schrittweite 0", starts("Fehler: die Schrittweite"))
    V("wertetabelle", "wertetabelle(x,x,0,1,-1)", "edge: falsches Vorzeichen der Schrittweite", starts("Fehler"))
    V("wertetabelle", "wertetabelle(x,x,0,1000,1)", "edge: zu viele Zeilen", starts("Fehler: zu viele Zeilen"))


def mvt(f, lo, hi):
    m = (f.subs(x, hi) - f.subs(x, lo)) / (hi - lo)
    sol = sp.solveset(sp.Eq(sp.diff(f, x), m), x, sp.Interval.open(lo, hi))
    return sorted(sol, key=fl), m


def vectors_mittelwertsatz() -> None:
    for ftxt, f, lo, hi, lotxt, hitxt in [
        ("x^3", x**3, 0, 3, "0", "3"),
        ("x^2-x-1", x**2 - x - 1, -3, 4, "-3", "4"),
        ("ln(x)", sp.log(x), 1, sp.E, "1", "exp(1)"),
        ("x^3-3*x", x**3 - 3 * x, -2, 2, "-2", "2"),
    ]:
        xi, m = mvt(f, lo, hi)
        assert xi and all(close(sp.diff(f, x).subs(x, p), m) for p in xi), (f, xi)
        V("mittelwertsatz", f"mittelwertsatz({ftxt},x,{lotxt},{hitxt})",
          "Lehrbuch: Zwischenwertsatz (Mittelwertsatz)", lst(xi))
    xi, m = mvt(sp.sin(x), 0, sp.pi / 2)
    assert len(xi) == 1 and close(xi[0], sp.acos(2 / sp.pi))
    V("mittelwertsatz", "mittelwertsatz(sin(x),x,0,pi/2)", "Lehrbuch: Bogenmaß; Sekantensteigung 2/π",
      lst(xi))
    V("mittelwertsatz", "mittelwertsatz(x^3,x,3,0)", "edge: Grenzen vertauscht", lst([sp.sqrt(3)]))
    V("mittelwertsatz", "mittelwertsatz(abs(x),x,-1,2)", "edge: Knick bei 0, Voraussetzung verletzt", starts("Keine Stelle"))
    V("mittelwertsatz", "mittelwertsatz(2*x+1,x,0,5)", "edge: lineare Funktion, jede Stelle", starts("Jede Stelle"))
    V("mittelwertsatz", "mittelwertsatz(x/3,x,0,0.7)", "edge: lineare Funktion mit Dezimalgrenzen", starts("Jede Stelle"))
    V("mittelwertsatz", "mittelwertsatz(x^2,x,1,1)", "edge: a = b", starts("Fehler"))


def vectors_grenzwert() -> None:
    V("grenzwert", "grenzwert((x^2-1)/(x-1),x,1)", "Lehrbuch: Grenzwert (hebbare Lücke)", num(sp.limit((x**2 - 1) / (x - 1), x, 1)))
    V("grenzwert", "grenzwert(sin(x)/x,x,0)", "Grenzwert sin(x)/x (Bogenmaß)", num(sp.limit(sp.sin(x) / x, x, 0)))
    V("grenzwert", "grenzwert(1/x,x,infinity)", "Grenzwert für x → ∞", num(0, tol=ABS))
    V("grenzwert", "grenzwert((1+1/x)^x,x,infinity)", "Grenzwert (1+1/x)^x → e", num(sp.limit((1 + 1 / x) ** x, x, sp.oo)))
    val = sp.limit((((2 + h) ** 2 + 1) - 5) / h, h, 0)
    V("grenzwert", "grenzwert(((2+h)^2+1-5)/h,h,0)", "Lehrbuch: Differenzialquotient als Grenzwert",
      num(val))
    val = sp.limit((((2 + h) ** 2 - (2 + h) - 1) - 1) / h, h, 0)
    V("grenzwert", "grenzwert(((2+h)^2-(2+h)-1-1)/h,h,0)", "Lehrbuch: Sekante → Tangente",
      num(val))
    V("grenzwert", "grenzwert(-100*exp(-x/2)-100,x,infinity)", "Lehrbuch: A(x) → -100",
      num(sp.limit(-100 * sp.exp(-x / 2) - 100, x, sp.oo)))
    V("grenzwert", "grenzwert(2*(1-exp(-0.02*t)),t,infinity)", "Lehrbuch: c(t) → 2 kg/m³", num(2))
    left, right = sp.limit(1 / x, x, 0, "-"), sp.limit(1 / x, x, 0, "+")
    assert left == -sp.oo and right == sp.oo
    V("grenzwert", "grenzwert(sin(x+1),x,0)", "Bogenmaß: sin(1) als Dezimalzahl", num(sp.sin(1)))
    V("grenzwert", "grenzwert(1/x,x,0)", "edge: kein Grenzwert (links -∞, rechts ∞)",
      starts("Kein Grenzwert für x gegen "))
    V("grenzwert", "grenzwert(sin(x),x,infinity)", "edge: kein Grenzwert (Schwingung)", starts("Kein Grenzwert"))
    V("grenzwert", "grenzwert(x,3,0)", "edge: Zahl statt Variable", starts(VAR_ERR))


def main() -> None:
    vectors_ableitung()
    vectors_ableitung2()
    vectors_ableitungn()
    vectors_ableitungan()
    vectors_istableitung()
    vectors_iststammfkt()
    vectors_stammfunktion()
    vectors_bestintegral()
    vectors_flaeche()
    vectors_flaechezwischen()
    vectors_mittelwertfkt()
    vectors_rotvolumen()
    vectors_bogenlaenge()
    vectors_tangente()
    vectors_normale()
    vectors_nullstellen()
    vectors_extremstellen()
    vectors_wendestellen()
    vectors_kurvendisk()
    vectors_wertetabelle()
    vectors_mittelwertsatz()
    vectors_grenzwert()
    out = HERE / "p08_analysis1.json"
    out.write_text(json.dumps(VECTORS, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors written to {out}")
    print(counts)


if __name__ == "__main__":
    main()
