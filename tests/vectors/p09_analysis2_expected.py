#!/usr/bin/env python3
"""Independent expected values for package p09_analysis2 (functions of two variables,
first-order differential equations, checker istdgllsg).

Run this script to (re)write ``p09_analysis2.json`` next to it:

    python tests/vectors/p09_analysis2_expected.py

Nothing here calls the Basic emulator.  Every expected value is computed from the usual textbook
formulas with sympy (exact) and mpmath, by routes that differ from the Basic code wherever
possible:

* function tables: simultaneous sympy substitution of (x, y); "undef" where the value is not a
  finite real number (outside the domain, 0/0, pole);
* partial derivatives / gradient / Hesse matrix: sympy.diff; values at points by simultaneous
  substitution; tangent planes z = g(x0,y0) + gx(x0,y0)·(x-x0) + gy(x0,y0)·(y-y0);
* critical points: sympy.solve of the gradient system (polynomials), type by the D-criterion
  (D = gxx·gyy - gxy² > 0: extremum, D < 0 saddle, D = 0 undecided);
* level curves: sympy.solve(g - c, y), branches ordered by their value at a point where they
  are real;
* ODE Typ A (y' = f(x)) / Typ B (y' = mu*(y+K)) / linear / separable: closed textbook formulas,
  each solution cross-checked (asserts) by inserting it into the ODE with sympy, by sympy.dsolve
  and by a numerical integration with mpmath.odefun; known results of the worked examples are
  asserted as well;
* checker istdgllsg: own residual y' - r(x, kandidat) with sympy simplify (+ numeric test points).

German texts of the library (error strings, verdict words) are design decisions and are checked
only by their prefix ("Fehler", "RICHTIG", "FALSCH", "Keine", ...).  String cells that contain
CAS output (implicit solution, general solution) cannot be compared textually (term order differs
between the emulator and the handheld); they are only checked to be strings.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import mpmath as mp
import sympy as sp

mp.mp.dps = 30

REL = "rel 1e-10"
ABS = "abs 1e-10"
MABS = "abs 1e-9"

x, y, t, u, s = sp.symbols("x y t u s", real=True)
c, r, a, l, k, v, b0, e0 = sp.symbols("c r a l k v b0 e0", real=True)

VECTORS: list[dict] = []


# ------------------------------------------------------------------------------------ helpers
def ctext(e) -> str:
    """sympy expression -> calculator entry-line text (as a user would type it)."""
    txt = sp.sstr(sp.sympify(e))
    txt = txt.replace("**", "^").replace(" ", "")
    txt = re.sub(r"\bAbs\(", "abs(", txt)
    txt = re.sub(r"\blog\(", "ln(", txt)
    txt = re.sub(r"\batan\(", "arctan(", txt)
    txt = re.sub(r"(?<![A-Za-z0-9_.])E(?![A-Za-z0-9_])", "exp(1)", txt)
    assert "I" not in re.findall(r"[A-Za-z_]+", txt), txt
    return txt


def num(e) -> float:
    return float(sp.N(e, 30))


def val(v, label: str | None = None, tol: str | None = None) -> dict:
    f = num(v)
    c_: dict = {}
    if label is not None:
        c_["label"] = label
    c_["value"] = f
    c_["tol"] = tol or (ABS if f == 0 else REL)
    return c_


def eqc(expr, at: dict, label: str | None = None) -> dict:
    c_: dict = {}
    if label is not None:
        c_["label"] = label
    c_["equals"] = expr if isinstance(expr, str) else ctext(expr)
    c_["at"] = at
    return c_


def add(fn: str, call: str, source: str, checks: list[dict]) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": checks})


def finite_real(e) -> bool:
    e = sp.nsimplify(e) if isinstance(e, float) else e
    if e.has(sp.nan, sp.zoo, sp.oo, -sp.oo):
        return False
    z = complex(sp.N(e, 30))
    return math.isfinite(z.real) and abs(z.imag) < 1e-25


def subst(expr, point: dict):
    """Simultaneous substitution (no sequential cancellation such as 0*y/(y^2) -> 0)."""
    return sp.simplify(expr.subs(point, simultaneous=True))


def is_zero_identity(e, var_samples: list[dict]) -> bool:
    if sp.simplify(e) == 0:
        return True
    for pt in var_samples:
        z = complex(sp.N(e.subs(pt), 30))
        if abs(z) > 1e-20:
            return False
    return True


# ========================================================================= wertetabelle2
def wtab(g, xs, ys, vx=x, vy=y) -> list[list]:
    rows: list[list] = [["undef"] + [num(xv) for xv in xs]]
    for yv in ys:
        row: list = [num(yv)]
        for xv in xs:
            e = subst(g, {vx: sp.nsimplify(xv), vy: sp.nsimplify(yv)})
            row.append(num(e) if finite_real(e) else "undef")
        rows.append(row)
    return rows


G0 = -x**2 - 2*y**2 + 5                                   # running example
tab = wtab(G0, range(-3, 4), range(-2, 3))
known = [[-12, -7, -4, -3, -4, -7, -12], [-6, -1, 2, 3, 2, -1, -6], [-4, 1, 4, 5, 4, 1, -4],
       [-6, -1, 2, 3, 2, -1, -6], [-12, -7, -4, -3, -4, -7, -12]]
assert [row[1:] for row in tab[1:]] == known              # known function table
add("wertetabelle2", "wertetabelle2(-x^2-2*y^2+5,x,y,{-3,-2,-1,0,1,2,3},{-2,-1,0,1,2})",
    "Lehrbuch: Funktionstabelle für g(x,y)=-x²-2y²+5",
    [{"matrix": tab, "tol": MABS}])
G1 = x**2*y**3 + 3*x - y
tab = wtab(G1, [0, 1, 2], [-1, 0, 1])
assert [row[1:] for row in tab[1:]] == [[1, 3, 3], [0, 3, 6], [-1, 3, 9]]
add("wertetabelle2", "wertetabelle2(x^2*y^3+3*x-y,x,y,{0,1,2},{-1,0,1})",
    "Lehrbuch: Funktionstabelle", [{"matrix": tab, "tol": MABS}])
add("wertetabelle2", "wertetabelle2(x*y/(x^2+y^2),x,y,{-1,0,1},{0,1})",
    "Lehrbuch: Randfall: 0/0 im Ursprung muss undef sein (nicht 0)",
    [{"matrix": wtab(x*y/(x**2 + y**2), [-1, 0, 1], [0, 1]), "tol": MABS}])
add("wertetabelle2", "wertetabelle2(sqrt(x-y)+ln(x),x,y,{-1,0,1,4},{0,1})",
    "Lehrbuch: Randfall: Punkte außerhalb des Definitionsbereichs -> undef",
    [{"matrix": wtab(sp.sqrt(x - y) + sp.log(x), [-1, 0, 1, 4], [0, 1]), "tol": MABS}])
add("wertetabelle2", "wertetabelle2(sin(x*y),x,y,{1,2},{1,0.5})",
    "Lehrbuch: Winkelfunktion im Bogenmaß (unabhängig vom Dokument-Winkelmodus)",
    [{"matrix": wtab(sp.sin(x*y), [1, 2], [1, sp.Rational(1, 2)]), "tol": MABS}])
add("wertetabelle2", "wertetabelle2(u+2*v,u,v,{0,1},{3})", "Lehrbuch: andere Variablennamen",
    [{"matrix": wtab(u + 2*v, [0, 1], [3], u, v), "tol": MABS}])
add("wertetabelle2", "wertetabelle2(x+y,x,y,5,{1})", "Fehlerfall: xliste ist keine Liste", [{"startswith": "Fehler"}])
add("wertetabelle2", "wertetabelle2(x+a*y,x,y,{1,2},{1})", "Fehlerfall: weitere Variable a in g",
    [{"startswith": "Fehler"}])
add("wertetabelle2", "wertetabelle2(x+y,x,x,{1,2},{1})", "Fehlerfall: zweimal dieselbe Variable",
    [{"startswith": "Fehler"}])
add("wertetabelle2", "wertetabelle2(x+y,x,y,{1,b},{1})", "Fehlerfall: Liste enthält ein Symbol",
    [{"startswith": "Fehler"}])

# ========================================================================= partiell / gradient
LGX, LGY = "gx (1. Variable)", "gy (2. Variable)"
G2 = y*sp.cos(x + y) - 2*x                                 # g(x,y) = y·cos(x+y) - 2x
gx2, gy2 = sp.diff(G2, x), sp.diff(G2, y)
assert sp.simplify(gx2 - (-y*sp.sin(x + y) - 2)) == 0 and sp.simplify(gy2 - (sp.cos(x + y) - y*sp.sin(x + y))) == 0
add("partiell", "partiell(y*cos(x+y)-2*x,x,y)", "Lehrbuch",
    [eqc(gx2, {"x": 1, "y": 2}, LGX), eqc(gy2, {"x": 1, "y": 2}, LGY),
     eqc(gx2, {"x": 0.3, "y": -0.7}, LGX), eqc(gy2, {"x": 0.3, "y": -0.7}, LGY)])
add("partiell", "partiell(-x^2-2*y^2+5,x,y)", "Lehrbuch: Tangentialebene: gx=-2x, gy=-4y",
    [eqc(sp.diff(G0, x), {"x": -2, "y": -1}, LGX), eqc(sp.diff(G0, y), {"x": -2, "y": -1}, LGY)])
add("partiell", "partiell(x^2*y^3+3*x-y,x,y)", "Lehrbuch: partielle Ableitungen",
    [eqc(sp.diff(G1, x), {"x": 2, "y": 1}, LGX), eqc(sp.diff(G1, y), {"x": 1.3, "y": -0.6}, LGY)])
U_, V_ = sp.symbols("u v", real=True)
add("partiell", "partiell(u^2*v+exp(u*v),u,v)", "Lehrbuch: andere Variablennamen (u, v)",
    [eqc(sp.diff(U_**2*V_ + sp.exp(U_*V_), U_), {"u": 0.7, "v": 1.2}, LGX),
     eqc(sp.diff(U_**2*V_ + sp.exp(U_*V_), V_), {"u": 0.7, "v": 1.2}, LGY)])
add("partiell", "partiell(x^2,x,x)", "Fehlerfall: zweimal dieselbe Variable", [{"startswith": "Fehler"}])
add("partiell", "x:=5:partiell(x^2*y,x,y)", "Fehlerfall: x hat einen gespeicherten Wert", [{"startswith": "Fehler"}])

add("gradient", "gradient(y*cos(x+y)-2*x,x,y)", "Lehrbuch: grad(g)",
    [eqc("{" + ctext(gx2) + "," + ctext(gy2) + "}", {"x": 1, "y": 2})])
add("gradient", "gradient(x^2*y^3+3*x-y,x,y)", "Lehrbuch: Gradient",
    [eqc("{" + ctext(sp.diff(G1, x)) + "," + ctext(sp.diff(G1, y)) + "}", {"x": 2, "y": 1})])
G3 = sp.exp(x*y) + y*sp.sin(x)
add("gradient", "gradient(exp(x*y)+y*sin(x),x,y)", "Lehrbuch: Gradient",
    [eqc("{" + ctext(sp.diff(G3, x)) + "," + ctext(sp.diff(G3, y)) + "}", {"x": 0.5, "y": 2})])
add("gradient", "gradient(-x^2-2*y^2+5,x,y)", "Lehrbuch: grad(g) = (-2x, -4y)",
    [eqc("{-2*x,-4*y}", {"x": 0.4, "y": -1.1})])
add("gradient", "gradient(x*y,y,y)", "Fehlerfall: zweimal dieselbe Variable", [{"startswith": "Fehler"}])

# ========================================================================= gradientan
def grad_at(g, x0, y0):
    pt = {x: sp.nsimplify(x0), y: sp.nsimplify(y0)}
    return [subst(sp.diff(g, x), pt), subst(sp.diff(g, y), pt)]


gv = grad_at(G1, 2, 1)
assert gv == [7, 11]
add("gradientan", "gradientan(x^2*y^3+3*x-y,x,y,2,1)", "Lehrbuch: grad g(2,1) = (7,11)",
    [{"list": [num(q) for q in gv], "tol": REL}])
gv = grad_at(G2, 1, 2)
assert abs(num(gv[0]) - (-2.2822400161197343)) < 1e-14 and abs(num(gv[1]) - (-1.27223251272018)) < 1e-14
add("gradientan", "gradientan(y*cos(x+y)-2*x,x,y,1,2)", "Lehrbuch: Prüfpunkt (1|2), Bogenmaß",
    [{"list": [num(q) for q in gv], "tol": REL}])
gv = grad_at(G3, sp.Rational(1, 2), 2)
assert abs(num(gv[0]) - 7.191728780698836) < 1e-13 and abs(num(gv[1]) - 1.8385664528337256) < 1e-13
add("gradientan", "gradientan(exp(x*y)+y*sin(x),x,y,0.5,2)", "Lehrbuch: Gradient im Punkt",
    [{"list": [num(q) for q in gv], "tol": "rel 1e-9"}])
gv = grad_at(G0, -2, -1)
assert gv == [4, 4]
add("gradientan", "gradientan(-x^2-2*y^2+5,x,y,-2,-1)", "Lehrbuch: gx(-2,-1)=4, gy(-2,-1)=4",
    [{"list": [4, 4], "tol": REL}])
gv = grad_at(G2, 0, 0)
add("gradientan", "gradientan(y*cos(x+y)-2*x,x,y,0,0)", "Lehrbuch: grad im Ursprung = (-2, 1)",
    [{"list": [num(q) for q in gv], "tol": REL}])
add("gradientan", "gradientan(sqrt(x^2+y^2),x,y,0,0)",
    "Fehlerfall: Kegelspitze, gx = x/√(x²+y²) im Ursprung nicht definiert", [{"startswith": "Fehler"}])
add("gradientan", "gradientan(x*y,x,x,1,2)", "Fehlerfall: zweimal dieselbe Variable", [{"startswith": "Fehler"}])

# ========================================================================= tangentialebene
LZ0, LGX0, LGY0, LEB = "z0 = g(x0|y0)", "gx(x0|y0)", "gy(x0|y0)", "Ebene z ="


def plane(g, x0, y0):
    pt = {x: sp.nsimplify(x0), y: sp.nsimplify(y0)}
    z0 = subst(g, pt)
    p, q = subst(sp.diff(g, x), pt), subst(sp.diff(g, y), pt)
    return z0, p, q, sp.expand(z0 + p*(x - pt[x]) + q*(y - pt[y]))


z0, p, q, E = plane(G0, -2, -1)
assert (z0, p, q) == (-1, 4, 4) and sp.expand(E - (4*x + 4*y + 11)) == 0      # known: 4x+4y-z=-11
add("tangentialebene", "tangentialebene(-x^2-2*y^2+5,x,y,-2,-1)",
    "Lehrbuch: Tangentialebene an g in (-2|-1|-1): 4x+4y-z=-11",
    [val(z0, LZ0), val(p, LGX0), val(q, LGY0), eqc(E, {"x": 0.7, "y": -1.3}, LEB)])
z0, p, q, E = plane(G2, 0, 0)
assert sp.expand(E - (-2*x + y)) == 0
add("tangentialebene", "tangentialebene(y*cos(x+y)-2*x,x,y,0,0)",
    "Lehrbuch: Tangentialebene in P(0|0|z): z=-2x+y",
    [val(z0, LZ0), val(p, LGX0), val(q, LGY0), eqc(E, {"x": 0.7, "y": -1.3}, LEB)])
z0, p, q, E = plane(G1, 2, 1)
assert sp.expand(E - (7*x + 11*y - 16)) == 0
add("tangentialebene", "tangentialebene(x^2*y^3+3*x-y,x,y,2,1)", "Lehrbuch: Tangentialebene z = g + gx·(x-x0) + gy·(y-y0)",
    [val(z0, LZ0), val(p, LGX0), val(q, LGY0), eqc(E, {"x": 1.1, "y": 0.4}, LEB)])
z0, p, q, E = plane(sp.sqrt(x**2 + y**2), 3, 4)
assert sp.expand(E - (sp.Rational(3, 5)*x + sp.Rational(4, 5)*y)) == 0
add("tangentialebene", "tangentialebene(sqrt(x^2+y^2),x,y,3,4)", "Lehrbuch: Tangentialebene z = g + gx·(x-x0) + gy·(y-y0)",
    [val(z0, LZ0), val(p, LGX0), val(q, LGY0), eqc(E, {"x": 1.1, "y": 0.4}, LEB)])
z0, p, q, E = plane(G0, 0, 0)
assert E == 5
add("tangentialebene", "tangentialebene(-x^2-2*y^2+5,x,y,0,0)",
    "Lehrbuch: Tangentialebene im Maximum (0|0|5) ist waagrecht: z = 5",
    [val(z0, LZ0), val(p, LGX0), val(q, LGY0), eqc(E, {"x": 0.7, "y": -1.3}, LEB)])
z0, p, q, E = plane(G2, 1, 2)
zf, pf, qf = num(z0), num(p), num(q)
Edec = f"{pf!r}*(x-1)+{qf!r}*(y-2)+{zf!r}"
add("tangentialebene", "tangentialebene(y*cos(x+y)-2*x,x,y,1,2)",
    "Lehrbuch: im Punkt (1|2): Werte mit Winkelfunktionen als Dezimalzahl (Bogenmaß)",
    [val(z0, LZ0, "rel 1e-9"), val(p, LGX0, "rel 1e-9"), val(q, LGY0, "rel 1e-9"),
     {"label": LEB, "equals": Edec, "at": {"x": 0.7, "y": -1.3}, "tol": "rel 1e-9"}])
B_ = sp.Symbol("b", real=True)
_g = x**2 + y**2
plane_sym = (_g.subs({x: a, y: B_}), 2*a, 2*B_, sp.expand(_g.subs({x: a, y: B_}) + 2*a*(x - a) + 2*B_*(y - B_)))
assert sp.expand(plane_sym[3] - (2*a*x + 2*B_*y - a**2 - B_**2)) == 0
add("tangentialebene", "tangentialebene(x^2+y^2,x,y,a,b)", "Lehrbuch: allgemeiner Punkt (a|b) symbolisch",
    [eqc(plane_sym[0], {"a": 0.6, "b": -1.4}, LZ0),
     eqc(plane_sym[3], {"a": 0.6, "b": -1.4, "x": 1.1, "y": 0.3}, LEB)])
add("tangentialebene", "tangentialebene(sqrt(x^2+y^2),x,y,0,0)", "Fehlerfall: Kegelspitze nicht differenzierbar",
    [{"startswith": "Fehler"}])
add("tangentialebene", "tangentialebene(x*y/(x^2+y^2),x,y,0,0)", "Fehlerfall: g im Punkt nicht definiert (0/0)",
    [{"startswith": "Fehler"}])

# ========================================================================= hesse
def hesse_m(g):
    return [[sp.diff(g, x, 2), sp.diff(g, x, y)], [sp.diff(g, y, x), sp.diff(g, y, 2)]]


G4 = x**2*y + sp.sin(x*y)
H = hesse_m(G4)
assert sp.simplify(H[0][1] - H[1][0]) == 0                # Satz von Schwarz
assert abs(num(H[0][1].subs({x: 1, y: 2})) - (-0.23474169019850577)) < 1e-14
Htxt = "[" + ctext(H[0][0]) + "," + ctext(H[0][1]) + ";" + ctext(H[1][0]) + "," + ctext(H[1][1]) + "]"
add("hesse", "hesse(x^2*y+sin(x*y),x,y)", "Lehrbuch: Satz von Schwarz gxy=gyx",
    [eqc(Htxt, {"x": 1, "y": 2}), eqc(Htxt, {"x": -0.4, "y": 0.9})])
add("hesse", "hesse(-x^2-2*y^2+5,x,y)", "Lehrbuch: Extremstelle von g: gxx=-2, gyy=-4, gxy=0",
    [{"matrix": [[num(q) for q in row] for row in hesse_m(G0)], "tol": ABS}])
add("hesse", "hesse(x^2+x*y+y^2-3*x,x,y)", "Lehrbuch: gxx=2, gyy=2, gxy=1",
    [{"matrix": [[num(q) for q in row] for row in hesse_m(x**2 + x*y + y**2 - 3*x)], "tol": ABS}])
H = hesse_m(x**3 - 3*x + y**3 - 3*y)
add("hesse", "hesse(x^3-3*x+y^3-3*y,x,y)", "Lehrbuch: Hesse-Matrix [6x,0;0,6y]",
    [eqc("[" + ctext(H[0][0]) + "," + ctext(H[0][1]) + ";" + ctext(H[1][0]) + "," + ctext(H[1][1]) + "]", {"x": -1, "y": 1})])
add("hesse", "hesse(x*y,x,x)", "Fehlerfall: zweimal dieselbe Variable", [{"startswith": "Fehler"}])


# ========================================================================= extrema2
def crit_table(g) -> list[list[float]]:
    gx_, gy_ = sp.diff(g, x), sp.diff(g, y)
    sols = sp.solve([gx_, gy_], [x, y], dict=True)
    rows = []
    for sol in sols:
        if not (sol[x].is_real and sol[y].is_real):
            continue
        pt = {x: sol[x], y: sol[y]}
        gxx, gyy, gxy = (subst(sp.diff(g, *d), pt) for d in ((x, 2), (y, 2), (x, y)))
        D = sp.simplify(gxx*gyy - gxy**2)
        if D > 0:
            art = 1 if gxx < 0 else -1
        elif D < 0:
            art = 0
        else:
            art = 2
        rows.append([sol[x], sol[y], subst(g, pt), D, art])
    rows.sort(key=lambda rw: (num(rw[0]), num(rw[1])))
    return [[num(q) for q in rw] for rw in rows]


tabx = crit_table(G0)
assert tabx == [[0, 0, 5, 8, 1]]                          # known: maximum at (0,0), value 5
add("extrema2", "extrema2(-x^2-2*y^2+5,x,y)", "Lehrbuch: Extremstelle von g: Maximum (0|0|5)",
    [{"matrix": tabx, "tol": ABS}])
tabx = crit_table(x**3 - 3*x + y**3 - 3*y)
assert [rw[4] for rw in tabx] == [1, 0, 0, -1]
add("extrema2", "extrema2(x^3-3*x+y^3-3*y,x,y)",
    "Lehrbuch: vier kritische Punkte: Max, 2 Sattel, Min", [{"matrix": tabx, "tol": ABS}])
tabx = crit_table(x**2 + x*y + y**2 - 3*x)
assert tabx == [[2, -1, -3, 3, -1]]
add("extrema2", "extrema2(x^2+x*y+y^2-3*x,x,y)", "Lehrbuch: Minimum (2|-1|-3), D=3",
    [{"matrix": tabx, "tol": ABS}])
tabx = crit_table(x**2 - y**2)
add("extrema2", "extrema2(x^2-y^2,x,y)", "Lehrbuch: Sattelpunkt, D=-4",
    [{"matrix": tabx, "tol": ABS}])
tabx = crit_table(x**4 + y**4)
assert tabx == [[0, 0, 0, 0, 2]]
add("extrema2", "extrema2(x^4+y^4,x,y)", "Lehrbuch: Randfall D = 0: keine Entscheidung (Art 2)",
    [{"matrix": tabx, "tol": ABS}])
tabx = crit_table(x**3 - 3*x*y + y**3)
add("extrema2", "extrema2(x^3-3*x*y+y^3,x,y)", "Lehrbuch: Sattel (0|0) und Minimum (1|1|-1)",
    [{"matrix": tabx, "tol": ABS}])
add("extrema2", "extrema2(exp(x)+y^2,x,y)", "Randfall: gx = e^x wird nie 0 -> keine kritischen Punkte",
    [{"startswith": "Keine kritischen Punkte"}])
add("extrema2", "extrema2(5,x,y)", "Randfall: konstante Funktion", [{"startswith": "Jeder Punkt"}])
add("extrema2", "extrema2(x^2+y^2+a*x,x,y)", "Fehlerfall: weitere Variable a in g", [{"startswith": "Fehler"}])
add("extrema2", "extrema2(x^2,x,x)", "Fehlerfall: zweimal dieselbe Variable", [{"startswith": "Fehler"}])


# ========================================================================= hoehenlinie
def contour(g, cval, point: dict):
    sols = sp.solve(sp.Eq(g, cval), y)
    vals = []
    for so in sols:
        z = complex(sp.N(so.subs(point), 30))
        assert abs(z.imag) < 1e-25
        vals.append((z.real, so))
    vals.sort(key=lambda p_: p_[0])
    return [so for _, so in vals]


for cval, xs_, src in ((2, 1, "g=2, x=1 -> y=±1"),
                       (0, 1, "g=0, x=1 -> y=±√2"),
                       (4, 0, "c=4: Halbachse in y √2/2"),
                       (-2, 0, "c=-2: Halbachse in y √14/2")):
    br = contour(G0, cval, {x: xs_})
    vals_at = [num(so.subs(x, xs_)) for so in br]
    if cval == 2:
        assert vals_at == [-1.0, 1.0]
    if cval == 0:
        assert abs(vals_at[1] - math.sqrt(2)) < 1e-15
    if cval == 4:
        assert abs(vals_at[1] - math.sqrt(2) / 2) < 1e-15
    if cval == -2:
        assert abs(vals_at[1] - math.sqrt(14) / 2) < 1e-15
    lst = "{" + ",".join(ctext(so) for so in br) + "}"
    add("hoehenlinie", f"hoehenlinie(-x^2-2*y^2+5,x,y,{cval})", f"Lehrbuch: Höhenschichtlinien {src}",
        [eqc(lst, {"x": xs_}), eqc(lst, {"x": 0.4})])
br = contour(x**2 + y**2, r**2, {x: sp.Rational(1, 2), r: 2})
add("hoehenlinie", "hoehenlinie(x^2+y^2,x,y,r^2)", "Lehrbuch: Kreis x²+y²=r² (Parameter r): Äste sortiert",
    [eqc("{" + ",".join(ctext(so) for so in br) + "}", {"x": 0.5, "r": 2})])
add("hoehenlinie", "hoehenlinie(x*y,x,y,1)", "Lehrbuch: Hyperbel x·y = 1: ein Ast y = 1/x",
    [eqc("{1/x}", {"x": 0.7})])
br = contour(x**2 - y**2, 0, {x: 1})
add("hoehenlinie", "hoehenlinie(x^2-y^2,x,y,0)", "Lehrbuch: Sattelfläche, c = 0: zwei Geraden y = ±x",
    [eqc("{" + ",".join(ctext(so) for so in br) + "}", {"x": 1.3})])
add("hoehenlinie", "hoehenlinie(x^2+y^2,x,y,-1)", "Randfall: g = c hat keine reelle Lösung", [{"startswith": "Keine"}])
add("hoehenlinie", "hoehenlinie(x^2,x,y,1)", "Fehlerfall: g hängt nicht von y ab", [{"startswith": "Fehler"}])
add("hoehenlinie", "hoehenlinie(x+y,y,y,1)", "Fehlerfall: zweimal dieselbe Variable", [{"startswith": "Fehler"}])


# ========================================================================= ODE helpers (cross-checks)
def check_ode(sol, rhs, var, y0_at: tuple, ysym=y, dx=sp.Rational(7, 10)) -> None:
    """sol solves y' = rhs(var, ysym) and passes through y0_at = (x0, y0); numeric check with mpmath.odefun
    (integration from x0 to x0 + dx, which must stay inside the interval of existence)."""
    res = sp.diff(sol, var) - rhs.subs(ysym, sol)
    assert sp.simplify(res) == 0 or all(abs(complex(sp.N(res.subs(var, q), 30))) < 1e-20
                                        for q in (0.31, 0.77, 1.43)), res
    x0_, y0_ = y0_at
    assert abs(complex(sp.N(sol.subs(var, x0_) - y0_, 30))) < 1e-20
    fr = sp.lambdify((var, ysym), rhs, "mpmath")
    ode = mp.odefun(lambda tt, yy: fr(tt, yy), mp.mpf(sp.N(x0_, 30)), mp.mpf(sp.N(y0_, 30)))
    x1 = sp.N(x0_, 30) + dx
    assert abs(ode(mp.mpf(x1)) - mp.mpf(sp.N(sol.subs(var, x1), 30))) < mp.mpf("1e-15")


# ========================================================================= dgltypa (Typ A: y' = f(x))
def typa(f, var, x0, y0):
    F = sp.integrate(f, var)
    sol = sp.simplify(F - F.subs(var, x0) + y0)
    check_ode(sol, f, var, (x0, y0))
    return sol


sol = typa(2*x**2 - x + 1, x, 0, -3)
assert sp.expand(sol - (sp.Rational(2, 3)*x**3 - x**2/2 + x - 3)) == 0
add("dgltypa", "dgltypa(2*x^2-x+1,x,0,-3)", "Lehrbuch: y=(2/3)x³-x²/2+x-3",
    [eqc(sol, {"x": 1}), eqc(sol, {"x": 2})])
add("dgltypa", "limit(dgltypa(2*x^2-x+1,x,0,-3),x,2)", "Lehrbuch: y(2)=7/3",
    [val(sol.subs(x, 2))])
sol = typa(3*sp.exp(-t), t, 0, 1)
assert sp.simplify(sol - (4 - 3*sp.exp(-t))) == 0
add("dgltypa", "dgltypa(3*exp(-t),t,0,1)", "Lehrbuch: X(t)=4-3e^(-t)",
    [eqc(sol, {"t": 2}), eqc(sol, {"t": 0.3})])
sol = typa(sp.Rational(1, 2) + sp.Rational(15, 2)*t, t, 0, 0)
assert sp.expand(sol - (t/2 + sp.Rational(15, 4)*t**2)) == 0 and sol.subs(t, 2) == 16
add("dgltypa", "dgltypa(0.5+7.5*t,t,0,0)", "Lehrbuch: Fed batch: V(t)=0.5t+3.75t², V(2)=16",
    [eqc(sol, {"t": 2}), eqc(sol, {"t": 0.7})])
sol = typa(sp.Rational(1, 2)*sp.sin(sp.Rational(2, 5)*sp.pi*t), t, 0, 0)
assert abs(num(sol.subs(t, sp.Rational(5, 2))) - 0.7957747154594766) < 1e-15        # 5/(2π)
add("dgltypa", "dgltypa(0.5*sin(0.4*pi*t),t,0,0)",
    "Lehrbuch: Atemluft: V(t)=5/(4π)·(1-cos(0.4πt)), V(2.5)=5/(2π) (Bogenmaß)",
    [{"equals": ctext(sol), "at": {"t": 2.5}, "tol": "rel 1e-9"}, {"equals": ctext(sol), "at": {"t": 1.1}, "tol": "rel 1e-9"}])
sol = typa(6*x**2, x, 1, 5)
assert sp.expand(sol - (2*x**3 + 3)) == 0 and sol.subs(x, 2) == 19
add("dgltypa", "dgltypa(6*x^2,x,1,5)", "Lehrbuch: Typ A, y(1)=5: y=2x³+3", [eqc(sol, {"x": 2})])
add("dgltypa", "limit(dgltypa(6*x^2,x,1,5),x,2)", "Lehrbuch: Typ A: y(2)=19", [val(19)])
sol = typa(sp.cos(2*x), x, 0, 1)
assert abs(num(sol.subs(x, 1)) - 1.4546487134128407) < 1e-15
add("dgltypa", "dgltypa(cos(2*x),x,0,1)", "Lehrbuch: Typ A: y=sin(2x)/2+1",
    [eqc(sol, {"x": 1}), eqc(sol, {"x": -0.4})])
sol = typa(1/x, x, 1, 2)                                 # sympy: log(x) + 2 (x > 0)
assert sp.simplify(sol - (sp.log(x) + 2)) == 0
sol = sp.log(sp.Abs(x)) + 2                               # Tabelle 2.2: Stammfunktion ln|x|
check_ode(sol, 1/x, x, (1, 2))
add("dgltypa", "dgltypa(1/x,x,1,2)", "Lehrbuch: Typ A mit x0 ≠ 0: y'=1/x, y(1)=2 -> y=ln|x|+2 (Tabelle)",
    [eqc(sol, {"x": 2}), eqc(sol, {"x": 0.5})])
add("dgltypa", "dgltypa(1/x,x,0,1)", "Fehlerfall: Stammfunktion ln|x| bei x0 = 0 nicht definiert", [{"startswith": "Fehler"}])
add("dgltypa", "dgltypa(exp(-x^2),x,0,1)", "Fehlerfall: keine geschlossene Stammfunktion", [{"startswith": "Fehler"}])
add("dgltypa", "x:=2:dgltypa(x^2,x,0,1)", "Fehlerfall: x hat einen gespeicherten Wert", [{"startswith": "Fehler"}])

# ========================================================================= dgltypb (Typ B: y' = mu*(y+K))
LA, LC, LL, LG = "y allgemein", "C", "Lösung y", "Grenzwert x→∞"


def typb(mu, K, var, x0, y0):
    """y' = mu*(y+K): C = (y0+K)·e^(-mu·x0), y = C·e^(mu·x) - K - checked by dsolve."""
    C = sp.simplify((y0 + K)*sp.exp(-mu*x0))
    sol = C*sp.exp(mu*var) - K
    check_ode(sol, mu*(y + K), var, (x0, y0))
    fy = sp.Function("f")
    ds = sp.dsolve(sp.Eq(fy(var).diff(var), mu*(fy(var) + K)), fy(var), ics={fy(x0): y0}).rhs
    assert sp.simplify(ds - sol) == 0
    return C, sol


C, sol = typb(sp.Rational(-1, 20), 0, t, 0, sp.Rational(3, 2))
assert abs(num(sol.subs(t, 15)) - 0.7085498291115221) < 1e-15             # known: about 0.709 kg
add("dgltypb", "dgltypb(-0.05,0,t,0,1.5)", "Lehrbuch: Salzlösung: S(t)=1,5·e^(-0,05t), S(15)≈0,709 kg",
    [{"label": LA, "startswith": ""}, val(C, LC), eqc(sol, {"t": 15}, LL), val(0, LG)])
C, sol = typb(sp.Rational(1, 5), 0, t, 0, 1)
assert abs(num(sol.subs(t, 5)) - math.e) < 1e-15
add("dgltypb", "dgltypb(0.2,0,t,0,1)", "Lehrbuch: y=e^(0,2t), y(5)=e",
    [val(C, LC), eqc(sol, {"t": 5}, LL), {"label": LG, "startswith": "+∞"}])
C, sol = typb(sp.Rational(-1, 2), 100, x, 0, -200)
assert C == -100 and abs(num(sol.subs(x, 2)) - (-136.78794411714424)) < 1e-12
add("dgltypb", "dgltypb(-1/2,100,x,0,-200)", "Lehrbuch: A=-100e^(-x/2)-100, Grenzwert -100",
    [val(C, LC), eqc(sol, {"x": 2}, LL), val(-100, LG)])
C, sol = typb(-sp.Rational(1, 2), -100, u, 0, 20)
assert C == -80 and abs(num(sol.subs(u, 2)) - 70.56964470628462) < 1e-12
add("dgltypb", "dgltypb(-0.5,-100,u,0,20)", "Lehrbuch: Mitscherlich (λ=0,5, A=100, C=-80): E(2)=100-80/e",
    [val(C, LC), eqc(sol, {"u": 2}, LL), val(100, LG)])
Esym = a + (e0 - a)*sp.exp(-l*u)
check_ode(Esym.subs({a: 100, e0: 20, l: sp.Rational(1, 2)}), sp.Rational(1, 2)*(100 - y), u, (0, 20))
add("dgltypb", "dgltypb(-l,-a,u,0,e0)", "Lehrbuch: allgemein: μ=-λ, K=-A -> E=(E0-A)·e^(-λu)+A",
    [eqc(e0 - a, {"a": 100, "e0": 20}, LC), eqc(Esym, {"a": 100, "e0": 20, "l": 0.5, "u": 2}, LL),
     {"label": LG, "startswith": ""}])
C, sol = typb(sp.Rational(-1, 50), -200, t, 0, 0)
assert C == -200 and abs(num(sol.subs(t, 60)) - 139.76115761755958) < 1e-12
add("dgltypb", "dgltypb(-0.02,-200,t,0,0)",
    "Lehrbuch: S(t)=200(1-e^(-0,02t)), S(60)=139,76 kg, langfristig 200 kg",
    [val(C, LC), eqc(sol, {"t": 60}, LL), eqc(sol, {"t": 50*math.log(2)}, LL), val(200, LG)])
mu11 = -sp.Rational(104, 1000) / sp.Rational(72, 10)
C, sol = typb(mu11, 0, x, 0, 1500)
xk = 7.2 / 0.104 * math.log(1.5)
assert abs(num(sol.subs(x, sp.nsimplify(xk))) - 1000) < 1e-9 and abs(xk - 28.070661330565226) < 1e-12
add("dgltypb", "dgltypb(-0.104/7.2,0,x,0,1500)",
    "Lehrbuch: Fluss: β(x)=1500·e^(-k·x/v), β=1000 bei x≈28,07 km",
    [val(C, LC), {"label": LL, "equals": ctext(sol), "at": {"x": xk}, "tol": "rel 1e-9"}, val(0, LG)])
C, sol = typb(sp.Rational(1, 2), 4, x, 0, 2)
assert C == 6 and abs(num(sol.subs(x, 2)) - 12.309690970754271) < 1e-12
add("dgltypb", "dgltypb(0.5,4,x,0,2)", "Lehrbuch: Typ B: C=6, y(2)=6e-4",
    [val(C, LC), eqc(sol, {"x": 2}, LL), {"label": LG, "startswith": "+∞"}])
C, sol = typb(sp.Rational(-1, 10), -20, x, 0, 90)
assert C == 70 and abs(num(sol.subs(x, 10)) - 45.751560882000966) < 1e-12
add("dgltypb", "dgltypb(-0.1,-20,x,0,90)", "Lehrbuch: Typ B: y=70e^(-0,1x)+20, Grenzwert 20",
    [val(C, LC), eqc(sol, {"x": 10}, LL), val(20, LG)])
C, sol = typb(2, 1, x, 1, 3)
assert abs(num(C) - 0.5413411329464508) < 1e-15 and abs(num(sol.subs(x, 2)) - 28.5562243957226) < 1e-12
add("dgltypb", "dgltypb(2,1,x,1,3)", "Lehrbuch: Typ B mit y(1)=3: C=4e^(-2)",
    [val(C, LC), eqc(sol, {"x": 2}, LL), eqc(sol, {"x": 0.5}, LL)])
C, sol = typb(3, 1, x, 0, -1)
add("dgltypb", "dgltypb(3,1,x,0,-1)", "Randfall: y0 = -K -> C = 0, Gleichgewichtslösung y = -K",
    [val(C, LC), eqc(sol, {"x": 0.8}, LL), val(-1, LG)])
C, sol = typb(1, 0, x, 0, -2)
add("dgltypb", "dgltypb(1,0,x,0,-2)", "Randfall: μ > 0 und C < 0 -> fällt unbeschränkt",
    [val(C, LC), {"label": LG, "startswith": "-∞"}])
add("dgltypb", "dgltypb(0,5,x,0,3)", "Randfall μ = 0: y' = 0, also y = y0 konstant",
    [val(8, LC), eqc("3", {"x": 0.4}, LL), val(3, LG)])
add("dgltypb", "t:=3:dgltypb(-0.05,0,t,0,1.5)", "Fehlerfall: Variable t hat einen gespeicherten Wert",
    [{"startswith": "Fehler"}])

# ========================================================================= dgllinear
LYH, LYP = "yh (homogen)", "yp (partikulär)"


def linear(aa, ss, var, x0, y0):
    """y' + a·y = s: yp = e^(-a x)·∫ s e^(a x) dx (variation of constants), C from y(x0) = y0."""
    yp = sp.simplify(sp.exp(-aa*var)*sp.integrate(ss*sp.exp(aa*var), var))
    assert sp.simplify(sp.diff(yp, var) + aa*yp - ss) == 0
    C = sp.simplify((y0 - yp.subs(var, x0))*sp.exp(aa*x0))
    sol = C*sp.exp(-aa*var) + yp
    check_ode(sol, ss - aa*y, var, (x0, y0))
    fy = sp.Function("f")
    ds = sp.dsolve(sp.Eq(fy(var).diff(var) + aa*fy(var), ss), fy(var), ics={fy(x0): y0}).rhs
    assert sp.simplify(ds - sol) == 0
    return yp, C, sol


for (aa, ss, sstxt, x0, y0, xt, ytest, src) in (
        (2, sp.Integer(4), "4", 0, 5, 1, 2.406005849709838, "y'+2y=4, y(0)=5"),
        (3, 6*x, "6*x", 0, 1, 1, 1.4163117806131065, "y'+3y=6x, y(0)=1"),
        (-1, sp.exp(2*x), "exp(2*x)", 0, 0, 1, 4.670774270471605, "y'-y=e^(2x), y(0)=0"),
        (2, sp.sin(x), "sin(x)", 0, 0, 1, 0.2555949893968532, "y'+2y=sin(x), Bogenmaß"),
        (2, sp.exp(-2*x), "exp(-2*x)", 0, 1, 1, 0.2706705664732254,
         "Resonanzfall y'+2y=e^(-2x): yp=x·e^(-2x)")):
    yp, C, sol = linear(aa, ss, x, x0, y0)
    assert abs(num(sol.subs(x, xt)) - ytest) < 1e-14
    add("dgllinear", f"dgllinear({aa},{sstxt},x,{x0},{y0})", f"Lehrbuch: lineare DGL {src}",
        [{"label": LYH, "startswith": ""}, eqc(yp, {"x": 0.6}, LYP), {"label": LA, "startswith": ""},
         val(C, LC), eqc(sol, {"x": xt}, LL), eqc(sol, {"x": 0.35}, LL)])
yp, C, sol = linear(sp.Rational(1, 2), sp.Integer(0), x, 0, 8)
assert abs(num(sol.subs(x, 2)) - 2.9430355293715387) < 1e-14
add("dgllinear", "dgllinear(0.5,0,x,0,8)", "Lehrbuch: homogene DGL y'+0,5y=0, y(0)=8",
    [val(0, LYP), val(C, LC), eqc(sol, {"x": 2}, LL)])
yp, C, sol = linear(sp.Rational(1, 50), sp.Integer(4), t, 0, 0)
assert abs(num(sol.subs(t, 60)) - 139.76115761755958) < 1e-12
add("dgllinear", "dgllinear(0.02,4,t,0,0)", "Lehrbuch: als lineare DGL S'+0,02S=4: S(60)=139,76 kg",
    [val(yp, LYP), val(C, LC), eqc(sol, {"t": 60}, LL)])
yp, C, sol = linear(sp.Rational(1, 2), sp.Integer(-50), x, 0, -200)
assert abs(num(sol.subs(x, 2)) - (-136.78794411714424)) < 1e-12
add("dgllinear", "dgllinear(1/2,-50,x,0,-200)", "Lehrbuch: als lineare DGL A'+A/2=-50",
    [val(yp, LYP), val(C, LC), eqc(sol, {"x": 2}, LL)])
yp, C, sol = linear(2, sp.sin(x), x, 1, 0)
add("dgllinear", "dgllinear(2,sin(x),x,1,0)",
    "Lehrbuch: Anfangswert bei x0 = 1: C mit Winkelfunktionen als Dezimalzahl (Bogenmaß, unabhängig vom Dokument)",
    [eqc(yp, {"x": 0.6}, LYP), val(C, LC, "rel 1e-9")])
yp, C, sol = linear(3, 6*x, x, 1, 2)
add("dgllinear", "dgllinear(3,6*x,x,1,2)", "Lehrbuch: y'+3y=6x mit Anfangswert bei x0 = 1: y(1) = 2",
    [eqc(yp, {"x": 0.6}, LYP), val(C, LC), eqc(sol, {"x": 1}, LL), eqc(sol, {"x": 1.7}, LL)])
yp, C, sol = linear(0, sp.cos(x), x, 0, 1)
add("dgllinear", "dgllinear(0,cos(x),x,0,1)", "Randfall a = 0: y' = s(x) (Typ A), yh = C",
    [{"label": LYH, "string": "C"}, eqc(yp, {"x": 0.6}, LYP), val(C, LC), eqc(sol, {"x": 0.6}, LL)])
add("dgllinear", "dgllinear(k,4,x,0,5)", "Fehlerfall: a ist keine Zahl", [{"startswith": "Fehler"}])
add("dgllinear", "dgllinear(0,exp(x^2),x,0,1)", "Fehlerfall: keine geschlossene Stammfunktion",
    [{"startswith": "Fehler"}])
add("dgllinear", "x:=1:dgllinear(2,4,x,0,5)", "Fehlerfall: x hat einen gespeicherten Wert", [{"startswith": "Fehler"}])


# ========================================================================= dgltrennbar
LIMP = "implizite Lösung"


def separable(f, g, var, x0, y0, expected, dx=sp.Rational(7, 10)):
    """y' = f(x)·g(y): sympy.dsolve with the initial condition, compared with the known solution."""
    check_ode(expected, f*g, var, (x0, y0), dx=dx)
    fy = sp.Function("f")
    ds = sp.dsolve(sp.Eq(fy(var).diff(var), f*g.subs(y, fy(var))), fy(var), ics={fy(x0): y0})
    cands = ds if isinstance(ds, list) else [ds]
    assert any(abs(complex(sp.N((cd.rhs - expected).subs(var, q), 30))) < 1e-20
               for cd in cands for q in (sp.Rational(3, 10), sp.Rational(11, 10))), (ds, expected)
    return expected


sol = separable(x, y, x, 0, 2, 2*sp.exp(x**2/2))
assert abs(num(sol.subs(x, 1)) - 3.2974425414002564) < 1e-15
add("dgltrennbar", "dgltrennbar(x,y,x,y,0,2)", "Lehrbuch: trennbare Variablen y'=x·y, y(0)=2",
    [{"label": LIMP, "startswith": ""}, eqc(sol, {"x": 1}, LL), eqc(sol, {"x": -0.6}, LL)])
sol = separable(-2*x, y**2, x, 0, 1, 1/(x**2 + 1))
add("dgltrennbar", "dgltrennbar(-2*x,y^2,x,y,0,1)", "Lehrbuch: y'=-2x·y², y(0)=1: y=1/(x²+1), y(2)=0,2",
    [eqc(sol, {"x": 2}, LL), eqc(sol, {"x": 0.5}, LL)])
sol = separable(1/x, y, x, 1, 3, 3*x)
add("dgltrennbar", "dgltrennbar(1/x,y,x,y,1,3)", "Lehrbuch: y'=y/x (x>0), y(1)=3: y=3x, y(2)=6",
    [eqc(sol, {"x": 2}, LL), eqc(sol, {"x": 0.8}, LL)])
sol = separable(sp.Rational(1, 5), 100 - y, x, 0, 20, 100 - 80*sp.exp(-x/5))
assert abs(num(sol.subs(x, 5)) - 70.56964470628462) < 1e-12
add("dgltrennbar", "dgltrennbar(0.2,100-y,x,y,0,20)",
    "Lehrbuch: beschränktes Wachstum y'=0,2(100-y), y(0)=20", [eqc(sol, {"x": 5}, LL)])
sol5 = 1000/(1 + 19*sp.exp(-2*x/5))
check_ode(sol5, sp.Rational(2, 5)*y*(1 - y/1000), x, (0, 50))
add("dgltrennbar", "dgltrennbar(0.4,y*(1-y/1000),x,y,0,50)",
    "Lehrbuch: logistisches Wachstum: implizite Lösung (explizit je nach CAS)",
    [{"label": LIMP, "startswith": ""}])
sol = separable(-x, 1/y, x, 0, 5, sp.sqrt(25 - x**2))
add("dgltrennbar", "dgltrennbar(-x,1/y,x,y,0,5)", "Lehrbuch: y'=-x/y, y(0)=5: y=√(25-x²), y(3)=4",
    [eqc(sol, {"x": 3}, LL), eqc(sol, {"x": -1.2}, LL)])
sol = separable(sp.Integer(1), 1 + y**2, x, 0, 0, sp.tan(x), dx=sp.Rational(3, 10))
add("dgltrennbar", "dgltrennbar(1,1+y^2,x,y,0,0)", "Lehrbuch: y'=1+y², y(0)=0: y=tan(x) (Bogenmaß)",
    [eqc(sol, {"x": 0.1}, LL), eqc(sol, {"x": -0.5}, LL)])
sol = separable(sp.Rational(-1, 20), y, t, 0, sp.Rational(3, 2), sp.Rational(3, 2)*sp.exp(-t/20))
add("dgltrennbar", "dgltrennbar(-0.05,s,t,s,0,1.5)", "Lehrbuch: als trennbare DGL S'=-0,05·S",
    [eqc(sol.subs(y, s), {"t": 15}, LL)])
add("dgltrennbar", "dgltrennbar(x,y,x,y,0,0)", "Randfall g(y0) = 0: konstante Lösung y = 0",
    [{"label": LL, "value": 0, "tol": ABS}])
add("dgltrennbar", "dgltrennbar(x*y,y,x,y,0,2)", "Fehlerfall: f hängt von y ab", [{"startswith": "Fehler"}])
add("dgltrennbar", "dgltrennbar(x,x*y,x,y,0,2)", "Fehlerfall: g hängt von x ab", [{"startswith": "Fehler"}])
add("dgltrennbar", "dgltrennbar(-0.05,y,t,s,0,1.5)", "Fehlerfall: g enthält das y-Symbol s nicht",
    [{"startswith": "Fehler"}])
add("dgltrennbar", "dgltrennbar(x,y,x,x,0,2)", "Fehlerfall: zweimal dieselbe Variable", [{"startswith": "Fehler"}])


# ========================================================================= istdgllsg (checker)
def verdict(rhs, var, cand, ysym=y) -> str:
    """Own decision: residual y' - r(x, y=cand) identically 0 (sympy, else numeric at several points)."""
    res = sp.diff(cand, var) - rhs.subs(ysym, cand)
    free = sorted(res.free_symbols - {var}, key=str)
    samples = []
    for i, q in enumerate(("0.6183", "1.3127", "2.4129")):
        pt = {var: sp.Rational(q)}
        for j, fs in enumerate(free):
            pt[fs] = sp.Rational(7, 10) + sp.Rational(31, 100)*j + sp.Rational(5, 100)*i
        samples.append(pt)
    return "RICHTIG" if is_zero_identity(res, samples) else "FALSCH"


CASES = [
    ("x*y", x*y, x, y, "c*exp(x^2/2)", c*sp.exp(x**2/2), "Lehrbuch: allgemeine Lösung von y'=x·y (mit Konstante c)"),
    ("x*y", x*y, x, y, "2*exp(x^2/2)", 2*sp.exp(x**2/2), "Lehrbuch: spezielle Lösung von y'=x·y"),
    ("x*y", x*y, x, y, "c*exp(x^2)", c*sp.exp(x**2), "Lehrbuch: falsche Lösung (Exponent x² statt x²/2)"),
    ("-0.05*s", -sp.Rational(1, 20)*s, t, s, "1.5*exp(-0.05*t)", sp.Rational(3, 2)*sp.exp(-t/20),
     "Lehrbuch: S(t)=1,5·e^(-0,05t) löst S'=-0,05·S"),
    ("-0.02*s+4", -sp.Rational(1, 50)*s + 4, t, s, "200*(1-exp(-0.02*t))", 200*(1 - sp.exp(-t/50)),
     "Lehrbuch: S(t)=200(1-e^(-0,02t))"),
    ("-0.5*y-50", -y/2 - 50, x, y, "-100*exp(-x/2)-100", -100*sp.exp(-x/2) - 100, "Lehrbuch: A(x)=-100e^(-x/2)-100"),
    ("l*(a-y)", l*(a - y), u, y, "c*exp(-l*u)+a", c*sp.exp(-l*u) + a, "Lehrbuch: Mitscherlich allgemeine Lösung"),
    ("-k/v*y", -k/v*y, x, y, "b0*exp(-k*x/v)", b0*sp.exp(-k*x/v), "Lehrbuch: β(x)=β0·e^(-k·x/v)"),
    ("0.4*y*(1-y/1000)", sp.Rational(2, 5)*y*(1 - y/1000), x, y, "1000/(1+19*exp(-0.4*x))", sol5,
     "Lehrbuch: logistisches Wachstum"),
    ("sin(x)-2*y", sp.sin(x) - 2*y, x, y, "(2*sin(x)-cos(x))/5+exp(-2*x)/5",
     (2*sp.sin(x) - sp.cos(x))/5 + sp.exp(-2*x)/5, "Lehrbuch: y'+2y=sin(x)"),
    ("sin(x)-2*y", sp.sin(x) - 2*y, x, y, "(2*sin(x)+cos(x))/5", (2*sp.sin(x) + sp.cos(x))/5,
     "Lehrbuch: Vorzeichenfehler im yp (falsch)"),
    ("y/x", y/x, x, y, "3*abs(x)", 3*sp.Abs(x), "Lehrbuch: y'=y/x mit Lösung 3|x|"),
    ("y/x", y/x, x, y, "3*x^2", 3*x**2, "Lehrbuch: y'=y/x, falsche Lösung 3x²"),
    ("4-2*y", 4 - 2*y, x, y, "y=2+3*exp(-2*x)", 2 + 3*sp.exp(-2*x), "Lehrbuch: Lösung als Gleichung y=… eingegeben"),
    ("-x/y", -x/y, x, y, "sqrt(25-x^2)", sp.sqrt(25 - x**2), "Lehrbuch: y'=-x/y: Halbkreis"),
]
for rtxt, rhs, var, ysym, ktxt, cand, src in CASES:
    vd = verdict(rhs, var, cand, ysym)
    add("istdgllsg", f"istdgllsg({rtxt},{var},{ysym},{ktxt})", src, [{"startswith": vd}])
assert [verdict(rh, vr, cd, ys) for _, rh, vr, ys, _, cd, _ in CASES].count("FALSCH") == 3
k1 = sp.Symbol("k1", real=True)
assert sp.simplify(sp.diff(k1*sp.exp(x**2), x) - x*k1*sp.exp(x**2)) != 0          # not identically 0 ...
assert sp.simplify(sp.diff(k1*sp.exp(x**2/2), x) - x*k1*sp.exp(x**2/2)) == 0      # ... this one is
add("istdgllsg", "istdgllsg(x*y,x,y,k1*exp(x^2))",
    "Randfall: Konstante k1 (2 Zeichen) bekommt keinen Testwert, Differenz k1·x·e^(x²) -> UNKLAR (Design)",
    [{"startswith": "UNKLAR"}])
add("istdgllsg", "istdgllsg(x*y,x,y,k1*exp(x^2/2))", "Lehrbuch: allgemeine Lösung mit Konstante k1: symbolisch 0",
    [{"startswith": "RICHTIG"}])
add("istdgllsg", "istdgllsg(x*y,x,y,x*y)", "Fehlerfall: Lösung enthält y", [{"startswith": "Fehler"}])
add("istdgllsg", "istdgllsg(x*y,x,x,exp(x))", "Fehlerfall: zweimal dieselbe Variable", [{"startswith": "Fehler"}])


# ------------------------------------------------------------------------------------ output
def main() -> None:
    out = Path(__file__).with_name("p09_analysis2.json")
    lines = [" " + json.dumps(v, ensure_ascii=False) for v in VECTORS]
    out.write_text("[\n" + ",\n".join(lines) + "\n]\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"{len(VECTORS)} vectors written to {out}")
    for fn, cnt in sorted(counts.items()):
        print(f"  {fn}: {cnt}")
    for v in VECTORS:
        for ch in v["checks"]:
            if "value" in ch:
                assert math.isfinite(ch["value"])


if __name__ == "__main__":
    main()
