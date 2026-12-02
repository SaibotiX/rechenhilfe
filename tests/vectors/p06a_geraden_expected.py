#!/usr/bin/env python3
"""Independent expected values for package p06a_geraden (straight lines in the plane and in space).

Run this script to (re)write ``p06a_geraden.json`` next to it:

    python tests/vectors/p06a_geraden_expected.py

Nothing here calls the Basic emulator.  Every expected number is computed from the
usual textbook formulas for lines (slope k = tan(alpha), y = k*x + d, general form
a*x + b*y = c with normal vector (a, b), parametric form X = P + t*g) with exact
fractions, sympy or mpmath, and by a route that differs from the one the Basic code
takes wherever that is possible:

* line tables: slope from the difference quotient, intercept from the point,
  zero from the point-slope form; the general form a*x+b*y=c is cross-checked
  with asserts (both points, the intercept and the zero satisfy it);
* intersection of parametric lines: sympy solves the linear system (the
  Basic code uses vector products); angle from arccos(|g1.g2|/(|g1||g2|)) (the
  Basic code uses arctan);
* intersection of y=k*x+d lines: angle from the two slope angles (the Basic code
  uses the tangent formula);
* distance point-line: orthogonal projection (the Basic code uses the vector
  product), in the plane additionally the Hesse normal form.

String cells of the result tables (vectors, parametric form) are compared with
the ``equals`` check against ``string({...})`` of the expected list, so that
the comparison is the same in Auto and in Approximate mode.

Sources marked ``Lehrbuch`` are numeric instances of these textbook formulas.
"""
from __future__ import annotations

import json
import math
from fractions import Fraction as F
from pathlib import Path

import mpmath as mp
import sympy as sp

mp.mp.dps = 40

REL = "rel 1e-10"
ABS = "abs 1e-10"

S_VERT_K = "senkrecht: kein k"
S_VERT_D = "senkrecht: kein d"
S_NONE = "keine (waagrecht)"
S_ALL = "alle x (y=0)"
S_IDENT = "identisch (unendlich viele gemeinsame Punkte)"
S_PAR = "parallel (kein Schnittpunkt)"
S_SKEW = "windschief (kein Schnittpunkt)"

L_K, L_D, L_W = "Steigung k", "Abschnitt d", "Winkel α (°)"
L_G, L_N = "Richtungsvektor", "Normalvektor"
L_A, L_B, L_C = "a (a·x+b·y=c)", "b (a·x+b·y=c)", "c (a·x+b·y=c)"
L_X0, L_PF = "Nullstelle", "Parameterform"

VECTORS: list[dict] = []


# ----------------------------------------------------------------- helpers
def fr(x) -> F:
    """Exact fraction of an int, a Fraction or a decimal text such as '-0.5'."""
    return x if isinstance(x, F) else F(str(x))


def deg_atan(k) -> float:
    """Slope angle in degrees, alpha = arctan(k)  (from k = tan(alpha))."""
    return float(mp.degrees(mp.atan(mp.mpf(fr(k).numerator) / fr(k).denominator)))


def num(label: str, value, tol: str | None = None) -> dict:
    v = float(value)
    return {"label": label, "value": v, "tol": tol or (ABS if v == 0 else REL)}


def text(label: str, s: str) -> dict:
    return {"label": label, "string": s}


def ctext(v) -> str:
    """Calculator entry text of an exact number (int / Fraction) or of a prepared text."""
    if isinstance(v, str):
        return v
    v = fr(v)
    return str(v.numerator) if v.denominator == 1 else f"{v.numerator}/{v.denominator}"


def calc_list(values) -> str:
    return "{" + ",".join(ctext(v) for v in values) + "}"


def vec(label: str, values) -> dict:
    """String cell holding string(list): compare with string({...}) under the same modes."""
    return {"label": label, "equals": f"string({calc_list(values)})"}


def pform(point, direction) -> dict:
    return {"label": L_PF, "equals": f'"X = "&string({calc_list(point)})&" + t·"&string({calc_list(direction)})'}


def add(fn: str, call: str, source: str, checks: list[dict]) -> None:
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": checks})


def err(fn: str, call: str, source: str = "Fehlerfall") -> None:
    add(fn, call, source, [{"startswith": "Fehler: "}])


# ------------------------------------------------- line tables (2D lines)
def explicit_rows(k: F, d: F, a: F, b: F, c: F) -> list[dict]:
    """Rows of a non-vertical line; the general form is cross-checked against y = k*x + d."""
    assert a * 0 + b * d == c, "intercept (0|d) must satisfy a*x+b*y=c"
    assert a * 1 + b * (k + d) == c, "point (1|k+d) must satisfy a*x+b*y=c"
    rows = [num(L_K, k), num(L_D, d), num(L_W, deg_atan(k)), num(L_A, a), num(L_B, b), num(L_C, c)]
    if k != 0:
        x0 = -d / k
        assert a * x0 == c, "zero (x0|0) must satisfy a*x+b*y=c"
        rows.append(num(L_X0, x0))
    else:
        rows.append(text(L_X0, S_ALL if d == 0 else S_NONE))
    return rows


def vertical_rows(x0: F, a: F, b: F, c: F) -> list[dict]:
    assert b == 0 and a * x0 == c
    return [text(L_K, S_VERT_K), text(L_D, S_VERT_D), num(L_W, 90), num(L_A, a), num(L_B, b), num(L_C, c),
            num(L_X0, x0)]


def two_points(p, q):
    """Two points: g = Q - P, n = (-g2, g1), c = n*P; k = difference quotient, d = p2 - k*p1."""
    p, q = [fr(v) for v in p], [fr(v) for v in q]
    g = [q[0] - p[0], q[1] - p[1]]
    n = [-g[1], g[0]]
    c = n[0] * p[0] + n[1] * p[1]
    assert n[0] * q[0] + n[1] * q[1] == c, "Q must satisfy the general form"
    if g[0] == 0:
        return g, n, vertical_rows(p[0], n[0], n[1], c)
    k = (q[1] - p[1]) / (q[0] - p[0])
    d = p[1] - k * p[0]
    assert q[1] == k * q[0] + d
    return g, n, explicit_rows(k, d, n[0], n[1], c)


def point_direction(p, g):
    """X = P + t*g: second point Q = P + g, then as two points."""
    p, g = [fr(v) for v in p], [fr(v) for v in g]
    return two_points(p, [p[0] + g[0], p[1] + g[1]])


def point_normal(p, n):
    """n*X = n*P: a = n1, b = n2, c = n*P; k = -a/b, d = c/b."""
    p, n = [fr(v) for v in p], [fr(v) for v in n]
    a, b = n
    c = a * p[0] + b * p[1]
    g = [-b, a]
    assert g[0] * a + g[1] * b == 0, "direction must be orthogonal to n"
    if b == 0:
        return g, n, vertical_rows(c / a, a, b, c)
    k, d = -a / b, c / b
    assert p[1] == k * p[0] + d, "P must lie on y = k*x + d"
    return g, n, explicit_rows(k, d, a, b, c)


# gerade2p ---------------------------------------------------------------
g, n, rows = two_points([1, 2], [4, 8])
assert g == [3, 6] and n == [-6, 3]
add("gerade2p", "gerade2p({1,2},{4,8})", "Lehrbuch",
    rows + [vec(L_G, g), vec(L_N, n), pform([1, 2], g)])
add("gerade2p", "gerade2p([1;2],[4;8])", "Lehrbuch: Punkte als Spaltenvektoren",
    rows + [vec(L_G, g), vec(L_N, n), pform([1, 2], g)])
add("gerade2p", "gerade2p({1,2},[4,8])", "Lehrbuch: Q als Zeilenvektor",
    rows + [vec(L_G, g), vec(L_N, n), pform([1, 2], g)])

g, n, rows = two_points([-2, 5], [4, 2])
assert g == [6, -3] and n == [3, 6]
add("gerade2p", "gerade2p({-2,5},{4,2})", "Lehrbuch",
    rows + [vec(L_G, g), vec(L_N, n), pform([-2, 5], g)])
add("gerade2p", "gerade2p([-2,5],{4,2})", "Lehrbuch: P als Zeilenvektor",
    rows + [vec(L_G, g), vec(L_N, n)])
add("gerade2p", "gerade2p([-2;5],[4;2])", "Lehrbuch: Spaltenvektoren",
    rows + [vec(L_G, g), vec(L_N, n)])

add("gerade2p", "gerade2p({1,1,0},{3,-1,4})", "Lehrbuch: Gerade im Raum",
    [vec(L_G, [3 - 1, -1 - 1, 4 - 0]), pform([1, 1, 0], [2, -2, 4])])
add("gerade2p", "gerade2p({1,-2,3},{4,0,-1})", "Lehrbuch: Gerade im Raum",
    [vec(L_G, [3, 2, -4]), pform([1, -2, 3], [3, 2, -4])])

g, n, rows = two_points(["1.5", "-2"], ["-0.5", "3.25"])  # decimals: PQ = (-2, 5.25)
assert g == [-2, F("5.25")]
add("gerade2p", "gerade2p({1.5,-2},{-0.5,3.25})", "Lehrbuch: Dezimalzahlen",
    rows + [vec(L_G, ["-2.", "5.25"]), vec(L_N, ["-5.25", "-2."]), pform(["1.5", "-2"], ["-2.", "5.25"])])

g, n, rows = two_points([1, 2], [1, 8])                   # vertical line x = 1
add("gerade2p", "gerade2p({1,2},{1,8})", "Randfall senkrechte Gerade",
    rows + [vec(L_G, g), vec(L_N, n), pform([1, 2], g)])
g, n, rows = two_points([1, 2], [4, 2])                   # horizontal line y = 2
add("gerade2p", "gerade2p({1,2},{4,2})", "Randfall waagrechte Gerade", rows + [vec(L_G, g), vec(L_N, n)])
g, n, rows = two_points([1, 0], [4, 0])                   # the x-axis
add("gerade2p", "gerade2p({1,0},{4,0})", "Randfall x-Achse", rows)
err("gerade2p", "gerade2p({1,2},{1,2})", "Fehlerfall P = Q")
err("gerade2p", "gerade2p({1,2,3},{1,2,3})", "Fehlerfall P = Q im Raum")
err("gerade2p", "gerade2p({1,2},{1,2,3})", "Fehlerfall verschiedene Dimension")
err("gerade2p", "gerade2p({1,2,3,4},{2,3,4,5})", "Fehlerfall 4 Koordinaten")

# geradekd ---------------------------------------------------------------
def kd(k, d):
    """y = k*x + d  <=>  -k*x + y = d; P = (0|d), g = (1, k), n = (-k, 1)."""
    k, d = fr(k), fr(d)
    return explicit_rows(k, d, -k, F(1), d)


add("geradekd", "geradekd(2,-3)", "Lehrbuch",
    kd(2, -3) + [vec(L_G, [1, 2]), vec(L_N, [-2, 1]), pform([0, -3], [1, 2])])
assert -fr(-3) / 2 == F(3, 2)                             # zero at x = 1.5
add("geradekd", "geradekd(-0.5,4)", "Lehrbuch",
    kd("-0.5", 4) + [vec(L_G, [1, "-0.5"]), vec(L_N, ["0.5", 1]), pform([0, 4], [1, "-0.5"])])
add("geradekd", "geradekd(4/3,2/3)", "Lehrbuch",
    kd(F(4, 3), F(2, 3)) + [vec(L_G, [1, F(4, 3)]), vec(L_N, [F(-4, 3), 1])])
add("geradekd", "geradekd(0.75,0)", "Lehrbuch", kd("0.75", 0))
add("geradekd", "geradekd(0,5)", "Randfall waagrecht, keine Nullstelle", kd(0, 5) + [vec(L_G, [1, 0])])
add("geradekd", "geradekd(0,0)", "Randfall x-Achse", kd(0, 0))
s3 = mp.sqrt(3)
add("geradekd", "geradekd(sqrt(3),1)", "Lehrbuch: k = sqrt(3) exakt",
    [num(L_K, s3), num(L_W, mp.degrees(mp.atan(s3))), num(L_A, -s3), num(L_B, 1), num(L_C, 1),
     num(L_X0, -1 / s3), {"label": L_X0, "equals": "-1/sqrt(3)", "at": {}}])
assert abs(mp.degrees(mp.atan(s3)) - 60) < mp.mpf(10) ** -30

# geradeabc --------------------------------------------------------------
def abc(a, b, c):
    """a*x + b*y = c: n = (a, b), g = (-b, a); b != 0: k = -a/b, d = c/b; b = 0: x = c/a."""
    a, b, c = fr(a), fr(b), fr(c)
    if b == 0:
        return vertical_rows(c / a, a, b, c)
    return explicit_rows(-a / b, c / b, a, b, c)


rows = abc(2, 3, 12)
assert rows[0]["value"] == -2 / 3 and rows[1]["value"] == 4 and rows[6]["value"] == 6
add("geradeabc", "geradeabc(2,3,12)", "Lehrbuch",
    rows + [vec(L_N, [2, 3]), vec(L_G, [-3, 2]), pform([0, 4], [-3, 2])])
add("geradeabc", "geradeabc(2,0,8)", "Lehrbuch: senkrechte Gerade x = 4",
    abc(2, 0, 8) + [vec(L_N, [2, 0]), vec(L_G, [0, 2]), pform([4, 0], [0, 2])])
add("geradeabc", "geradeabc(2,-1,5)", "Lehrbuch", abc(2, -1, 5) + [vec(L_N, [2, -1]), vec(L_G, [1, 2])])
add("geradeabc", "geradeabc(1,-1,1)", "Lehrbuch: zweite Gerade", abc(1, -1, 1))
add("geradeabc", "geradeabc(0.5,1,4)", "Lehrbuch: Umkehrung", abc("0.5", 1, 4))
add("geradeabc", "geradeabc(-4,3,2)", "Lehrbuch", abc(-4, 3, 2))
add("geradeabc", "geradeabc(0,2,8)", "Randfall waagrecht (a = 0)", abc(0, 2, 8) + [pform([0, 4], [-2, 0])])
add("geradeabc", "geradeabc(0,2,0)", "Randfall x-Achse", abc(0, 2, 0))
err("geradeabc", "geradeabc(0,0,8)", "Fehlerfall a = b = 0")

# geradepr ---------------------------------------------------------------
g, n, rows = point_direction([1, 2], [3, 4])
assert n == [-4, 3] and rows[5]["value"] == 2 and rows[0]["value"] == 4 / 3 and rows[1]["value"] == 2 / 3
add("geradepr", "geradepr({1,2},{3,4})", "Lehrbuch",
    rows + [vec(L_G, [3, 4]), vec(L_N, n), pform([1, 2], [3, 4])])
add("geradepr", "geradepr([1;2],[3;4])", "Lehrbuch: Spaltenvektoren",
    rows + [vec(L_G, [3, 4]), vec(L_N, n)])
add("geradepr", "geradepr([1,2],[3,4])", "Lehrbuch: Zeilenvektoren",
    rows + [vec(L_G, [3, 4]), vec(L_N, n), pform([1, 2], [3, 4])])
g, n, rows = point_direction([0, 4], [1, "-0.5"])
add("geradepr", "geradepr({0,4},{1,-0.5})", "Lehrbuch",
    rows + [vec(L_G, [1, "-0.5"]), vec(L_N, ["0.5", 1])])
g, n, rows = point_direction([1, 2], [3, 6])
add("geradepr", "geradepr({1,2},{3,6})", "Lehrbuch", rows + [vec(L_N, n)])
g, n, rows = point_direction([1, 2], [0, 5])
add("geradepr", "geradepr({1,2},{0,5})", "Randfall senkrechte Gerade",
    rows + [vec(L_G, [0, 5]), vec(L_N, n), pform([1, 2], [0, 5])])
g, n, rows = point_direction([3, -1], [-2, 0])
add("geradepr", "geradepr({3,-1},{-2,0})", "Randfall waagrechte Gerade", rows + [vec(L_N, n)])
err("geradepr", "geradepr({1,2},{0,0})", "Fehlerfall Nullvektor")
err("geradepr", "geradepr({1,2,3},{1,0,0})", "Fehlerfall 3 Koordinaten")

# geradepn ---------------------------------------------------------------
g, n, rows = point_normal([3, 1], [2, -1])
assert [r["value"] for r in rows[:2]] == [2, -5] and [r["value"] for r in rows[3:6]] == [2, -1, 5]
add("geradepn", "geradepn({3,1},{2,-1})", "Lehrbuch",
    rows + [vec(L_G, g), vec(L_N, [2, -1]), pform([3, 1], g)])
add("geradepn", "geradepn([3,1],[2,-1])", "Lehrbuch: Zeilenvektoren",
    rows + [vec(L_G, g), vec(L_N, [2, -1]), pform([3, 1], g)])
add("geradepn", "geradepn([3;1],[2;-1])", "Lehrbuch: Spaltenvektoren",
    rows + [vec(L_G, g), vec(L_N, [2, -1]), pform([3, 1], g)])
g, n, rows = point_normal([1, 2], [-4, 3])
assert rows[5]["value"] == 2
add("geradepn", "geradepn({1,2},{-4,3})", "Lehrbuch", rows + [vec(L_G, g), vec(L_N, [-4, 3])])
g, n, rows = point_normal([0, 4], [2, 3])
assert rows[5]["value"] == 12
add("geradepn", "geradepn({0,4},{2,3})", "Lehrbuch", rows + [vec(L_G, [-3, 2])])
g, n, rows = point_normal([3, 1], [2, 0])
add("geradepn", "geradepn({3,1},{2,0})", "Randfall senkrechte Gerade x = 3", rows + [vec(L_G, [0, 2])])
g, n, rows = point_normal([3, 1], [0, 2])
add("geradepn", "geradepn([3;1],[0;2])", "Randfall waagrechte Gerade, Spaltenvektoren", rows + [vec(L_G, [-2, 0])])
g, n, rows = point_normal(["1.5", "-2"], ["0.5", "0.25"])
add("geradepn", "geradepn({1.5,-2},{0.5,0.25})", "Dezimalzahlen", rows)
err("geradepn", "geradepn({3,1},{0,0})", "Fehlerfall Nullvektor")
err("geradepn", "geradepn({3,1,0},{2,-1,0})", "Fehlerfall 3 Koordinaten")

# schnittpunkt -----------------------------------------------------------
def cut_kd(k1, d1, k2, d2) -> list[dict]:
    """Solve k1*x+d1 = k2*x+d2 with sympy; angle = difference of the slope angles, folded to 0..90."""
    k1, d1, k2, d2 = (sp.Rational(str(fr(v))) for v in (k1, d1, k2, d2))
    xs = sp.Symbol("xs")
    (x0,) = sp.solve(sp.Eq(k1 * xs + d1, k2 * xs + d2), xs)
    y0 = k2 * x0 + d2
    phi = abs(mp.degrees(mp.atan(mp.mpf(k1.p) / k1.q)) - mp.degrees(mp.atan(mp.mpf(k2.p) / k2.q)))
    if phi > 90:
        phi = 180 - phi
    return [num("Schnittpunkt x", x0), num("Schnittpunkt y", y0), num("Schnittwinkel(°)", phi)]


rows = cut_kd(F(-2, 3), 4, 1, -1)
assert rows[0]["value"] == 3 and rows[1]["value"] == 2 and abs(rows[2]["value"] - 78.69006752597979) < 1e-12
add("schnittpunkt", "schnittpunkt(-2/3,4,1,-1)", "Lehrbuch", rows)
add("schnittpunkt", "schnittpunkt(4/3,2/3,-2/3,4)", "Lehrbuch: Geraden 4x-3y=-2 und 2x+3y=12",
    cut_kd(F(4, 3), F(2, 3), F(-2, 3), 4))
add("schnittpunkt", "schnittpunkt(2,1,-0.5,3)", "Randfall rechter Winkel (k1·k2 = -1)", cut_kd(2, 1, "-0.5", 3))
add("schnittpunkt", "schnittpunkt(1,0,0,2)", "Randfall 45°", cut_kd(1, 0, 0, 2))
add("schnittpunkt", "schnittpunkt(3,0,-1,4)", "Winkeldifferenz über 90° (spitzer Winkel gesucht)", cut_kd(3, 0, -1, 4))
add("schnittpunkt", "schnittpunkt(0.75,-1.5,-2.5,5)", "Dezimalzahlen", cut_kd("0.75", "-1.5", "-2.5", 5))
add("schnittpunkt", "schnittpunkt(2,1,2,3)", "Randfall parallel", [{"string": S_PAR}])
add("schnittpunkt", "schnittpunkt(2,1,2,1)", "Randfall identisch", [{"string": S_IDENT}])

# schnittpar -------------------------------------------------------------
def cut_par(p1, g1, p2, g2):
    """Solve P1 + t*g1 = P2 + s*g2 (all coordinate equations) with sympy."""
    p1, g1, p2, g2 = ([sp.Rational(str(fr(v))) for v in w] for w in (p1, g1, p2, g2))
    t, s = sp.symbols("t s")
    sol = sp.linsolve([sp.Eq(a + t * b, c + s * e) for a, b, c, e in zip(p1, g1, p2, g2)], [t, s])
    parallel = sp.Matrix([g1, g2]).rank() == 1
    if sol == sp.EmptySet:
        return S_PAR if parallel else S_SKEW
    if parallel:
        return S_IDENT
    (tv, sv), = sol
    point = [a + tv * b for a, b in zip(p1, g1)]
    assert point == [c + sv * e for c, e in zip(p2, g2)]
    dot = sum(a * b for a, b in zip(g1, g2))
    n1 = sp.sqrt(sum(a * a for a in g1))
    n2 = sp.sqrt(sum(a * a for a in g2))
    phi = mp.degrees(mp.acos(mp.mpf(str(sp.N(abs(dot) / (n1 * n2), 40)))))
    return point, tv, sv, phi


def par_checks(result, point_text=None) -> list[dict]:
    if isinstance(result, str):
        return [{"string": result}]
    point, tv, sv, phi = result
    values = point_text if point_text is not None else [F(v.p, v.q) for v in point]
    return [vec("Schnittpunkt", values), num("t (Gerade 1)", tv), num("s (Gerade 2)", sv), num("Schnittwinkel(°)", phi)]


res = cut_par([1, 0, -2], [2, -1, 3], [4, -7, -3], [1, 5, 7])
assert res[0] == [5, -2, 4] and res[1] == 2 and res[2] == 1          # S(5|-2|4) with t = 2 on g1, s = 1 on g2
add("schnittpar", "schnittpar({1,0,-2},{2,-1,3},{4,-7,-3},{1,5,7})", "Lehrbuch", par_checks(res))
add("schnittpar", "schnittpar([1;0;-2],[2;-1;3],[4,-7,-3],[1,5,7])", "Lehrbuch: Vektoren als Matrizen",
    par_checks(res))
add("schnittpar", "schnittpar([1,0,-2],[2,-1,3],[4;-7;-3],[1;5;7])", "Lehrbuch: Zeilen- und Spaltenvektoren",
    par_checks(res))
res = cut_par([1, 0, -2], [2, -1, 3], [4, -7, -2], [1, 5, 7])
assert res == S_SKEW
add("schnittpar", "schnittpar({1,0,-2},{2,-1,3},{4,-7,-2},{1,5,7})", "Lehrbuch", par_checks(res))
res = cut_par([0, 4], [-3, 2], [0, -1], [1, 1])
assert res[0] == [3, 2] and abs(res[3] - mp.mpf("78.69006752597979")) < 1e-12
add("schnittpar", "schnittpar({0,4},{-3,2},{0,-1},{1,1})", "Lehrbuch: Geraden in Parameterform",
    par_checks(res))
add("schnittpar", "schnittpar({1,2},{3,4},{0,0},{1,0})", "Ebene, Bruch als Ergebnis",
    par_checks(cut_par([1, 2], [3, 4], [0, 0], [1, 0])))
add("schnittpar", "schnittpar({0,0},{1,0},{0,0},{0,1})", "Randfall rechter Winkel, Schnitt im Ursprung",
    par_checks(cut_par([0, 0], [1, 0], [0, 0], [0, 1])))
res = cut_par(["0.5", -1, 2], [4, 2, -6], ["1.5", "-0.5", "0.5"], [1, 0, 1])
assert res[1] == sp.Rational(1, 4) and res[2] == 0                   # X = P + 0.25*g
add("schnittpar", "schnittpar({0.5,-1,2},{4,2,-6},{1.5,-0.5,0.5},{1,0,1})", "Lehrbuch: Dezimalzahlen",
    par_checks(res)[1:])
add("schnittpar", "schnittpar({1,2},{3,4},{4,6},{-6,-8})", "Randfall identisch (Ebene)",
    par_checks(cut_par([1, 2], [3, 4], [4, 6], [-6, -8])))
add("schnittpar", "schnittpar({1,2},{3,4},{4,7},{-6,-8})", "Randfall parallel (Ebene)",
    par_checks(cut_par([1, 2], [3, 4], [4, 7], [-6, -8])))
add("schnittpar", "schnittpar({1,2,3},{1,1,1},{2,3,4},{2,2,2})", "Randfall identisch (Raum)",
    par_checks(cut_par([1, 2, 3], [1, 1, 1], [2, 3, 4], [2, 2, 2])))
add("schnittpar", "schnittpar({1,2,3},{1,1,1},{2,3,5},{2,2,2})", "Randfall parallel (Raum)",
    par_checks(cut_par([1, 2, 3], [1, 1, 1], [2, 3, 5], [2, 2, 2])))
add("schnittpar", "schnittpar({1,0,0},{1/3,1/7,1},{1+2/3,2/7,2},{1,1,-1})", "Brüche (Toleranz im Approximate-Modus)",
    par_checks(cut_par([1, 0, 0], [F(1, 3), F(1, 7), 1], [F(5, 3), F(2, 7), 2], [1, 1, -1]))[1:])
err("schnittpar", "schnittpar({1,2,3},{0,0,0},{2,3,5},{2,2,2})", "Fehlerfall Nullvektor")
err("schnittpar", "schnittpar({1,2,3},{1,0,0},{2,3},{2,2})", "Fehlerfall verschiedene Dimension")
err("schnittpar", "schnittpar({1,2,3,4},{1,0,0,0},{2,3,4,5},{0,1,0,0})", "Fehlerfall 4 Koordinaten")

# punktaufgerade ---------------------------------------------------------
def on_line(x, p, g) -> bool:
    """X on P + t*g  <=>  one t solves every coordinate equation (sympy linear system)."""
    x, p, g = ([sp.Rational(str(fr(v))) for v in w] for w in (x, p, g))
    t = sp.Symbol("t")
    return sp.linsolve([sp.Eq(a + t * b, c) for a, b, c in zip(p, g, x)], [t]) != sp.EmptySet


def pt(call: str, source: str, x, p, g, expected: bool) -> None:
    assert on_line(x, p, g) is expected, call
    add("punktaufgerade", call, source, [{"bool": expected}])


pt("punktaufgerade({7,10},{1,2},{3,4})", "Lehrbuch: t = 2", [7, 10], [1, 2], [3, 4], True)
pt("punktaufgerade({-2,-2},{1,2},{3,4})", "Lehrbuch: t = -1", [-2, -2], [1, 2], [3, 4], True)
pt("punktaufgerade({7,-3,7},{1,0,-2},{2,-1,3})", "Lehrbuch: t = 3", [7, -3, 7], [1, 0, -2], [2, -1, 3], True)
pt("punktaufgerade({1.5,-0.5,0.5},{0.5,-1,2},{4,2,-6})", "Lehrbuch: t = 0.25",
   ["1.5", "-0.5", "0.5"], ["0.5", -1, 2], [4, 2, -6], True)
pt("punktaufgerade({4,7},{1,2},{3,4})", "Lehrbuch", [4, 7], [1, 2], [3, 4], False)
pt("punktaufgerade({-3,2,-8},{1,0,-2},{2,-1,3})", "Lehrbuch: t = -2", [-3, 2, -8], [1, 0, -2], [2, -1, 3], True)
pt("punktaufgerade({5,-2,5},{1,0,-2},{2,-1,3})", "Lehrbuch", [5, -2, 5], [1, 0, -2], [2, -1, 3], False)
pt("punktaufgerade({4,3},{3,1},{1,2})", "Lehrbuch: X auf g", [4, 3], [3, 1], [1, 2], True)
pt("punktaufgerade({0,0},{3,1},{1,2})", "Lehrbuch: Y nicht auf g", [0, 0], [3, 1], [1, 2], False)
pt("punktaufgerade({5,-2,4},{4,-7,-3},{1,5,7})", "Lehrbuch: Schnittpunkt auf g2",
   [5, -2, 4], [4, -7, -3], [1, 5, 7], True)
pt("punktaufgerade({1,2},{1,2},{3,1})", "Randfall X = P", [1, 2], [1, 2], [3, 1], True)
pt("punktaufgerade([7;10],[1,2],{3,4})", "Vektoren als Matrizen", [7, 10], [1, 2], [3, 4], True)
pt("punktaufgerade([7,10],[1;2],[3;4])", "Zeilen- und Spaltenvektoren", [7, 10], [1, 2], [3, 4], True)
pt("punktaufgerade({4,7},[1;2],[3,4])", "Lehrbuch: Vektoren als Matrizen", [4, 7], [1, 2], [3, 4], False)
pt("punktaufgerade([-3,2,-8],[1;0;-2],[2,-1,3])", "Lehrbuch: Vektoren als Matrizen",
   [-3, 2, -8], [1, 0, -2], [2, -1, 3], True)
pt("punktaufgerade([5;-2;5],[1,0,-2],[2;-1;3])", "Lehrbuch: Vektoren als Matrizen",
   [5, -2, 5], [1, 0, -2], [2, -1, 3], False)
pt("punktaufgerade({7,10.001},{1,2},{3,4})", "Randfall knapp daneben", [7, "10.001"], [1, 2], [3, 4], False)
pt("punktaufgerade({1+3/7,2+5/7},{1,2},{3,5})", "Brüche (Toleranz im Approximate-Modus)",
   [F(10, 7), F(19, 7)], [1, 2], [3, 5], True)
err("punktaufgerade", "punktaufgerade({1,2},{1,2},{0,0})", "Fehlerfall Nullvektor")
err("punktaufgerade", "punktaufgerade({1,2,3},{1,2},{3,4})", "Fehlerfall verschiedene Dimension")
err("punktaufgerade", "punktaufgerade({1},{2},{3})", "Fehlerfall 1 Koordinate")

# steigungswinkel --------------------------------------------------------
ANGLES = [45.0, 63.43494882292201, -26.56505117707799, 0, 60.0]      # reference values alpha = arctan(k)
for k_text, k_val, ref in zip(["1", "2", "-0.5", "0", "sqrt(3)"],
                              [mp.mpf(1), mp.mpf(2), mp.mpf("-0.5"), mp.mpf(0), mp.sqrt(3)], ANGLES):
    alpha = float(mp.degrees(mp.atan(k_val)))
    assert abs(alpha - ref) < 1e-12
    add("steigungswinkel", f"steigungswinkel({k_text})", "Lehrbuch",
        [{"value": alpha, "tol": ABS if alpha == 0 else REL}])
add("steigungswinkel", "steigungswinkel(0.75)", "Lehrbuch: 75 % Steigung",
    [{"value": float(mp.degrees(mp.atan(mp.mpf("0.75")))), "tol": REL}])
add("steigungswinkel", "steigungswinkel(-2/3)", "Lehrbuch: fallende Gerade",
    [{"value": float(mp.degrees(mp.atan(mp.mpf(-2) / 3))), "tol": REL}])
add("steigungswinkel", "steigungswinkel(10^6)", "Randfall fast senkrecht",
    [{"value": float(mp.degrees(mp.atan(mp.mpf(10) ** 6))), "tol": REL}])

# steigung ---------------------------------------------------------------
SLOPES = [1.0, 0.5773502691896257, 1.7320508075688772, 2.0056897082590197, -0.36397023426620234, -1.0]
for a_text, ref in zip(["45", "30", "60", "63.5", "-20", "135"], SLOPES):
    k_val = float(mp.tan(mp.radians(mp.mpf(a_text))))
    assert abs(k_val - ref) < 1e-12
    add("steigung", f"steigung({a_text})", "Lehrbuch", [{"value": k_val, "tol": REL}])
add("steigung", "steigung(0)", "Randfall waagrecht", [{"value": 0.0, "tol": ABS}])
add("steigung", "steigung(180)", "Randfall 180°", [{"value": 0.0, "tol": ABS}])
add("steigung", "steigung(36.86989764584402)", "Lehrbuch: Umkehrung",
    [{"value": float(mp.tan(mp.radians(mp.mpf("36.86989764584402")))), "tol": REL}])
err("steigung", "steigung(90)", "Fehlerfall senkrechte Gerade")
err("steigung", "steigung(-90)", "Fehlerfall senkrechte Gerade")
err("steigung", "steigung(270.)", "Fehlerfall senkrechte Gerade, Dezimalzahl")

# abstandpunktg ----------------------------------------------------------
def dist(q, p, g) -> mp.mpf:
    """Distance by orthogonal projection: |w - (w.g/g.g)*g| with w = Q - P."""
    q, p, g = ([fr(v) for v in w] for w in (q, p, g))
    w = [a - b for a, b in zip(q, p)]
    lam = sum(a * b for a, b in zip(w, g)) / sum(a * a for a in g)
    r = [a - lam * b for a, b in zip(w, g)]
    sq = sum(a * a for a in r)
    return mp.sqrt(mp.mpf(sq.numerator) / sq.denominator)


def hesse(q, a, b, c) -> mp.mpf:
    """Plane only: |a*q1 + b*q2 - c| / sqrt(a^2 + b^2) for the line a*x + b*y = c."""
    return abs(mp.mpf(a * q[0] + b * q[1] - c)) / mp.sqrt(a * a + b * b)


def dv(value) -> list[dict]:
    v = float(value)
    return [{"value": v, "tol": ABS if v == 0 else REL}]


d1 = dist([5, 0], [1, 2], [3, 4])
assert abs(d1 - hesse([5, 0], -4, 3, 2)) < mp.mpf(10) ** -30 and abs(d1 - mp.mpf("4.4")) < mp.mpf(10) ** -30
add("abstandpunktg", "abstandpunktg({5,0},{1,2},{3,4})", "Lehrbuch: Gerade -4x+3y=2", dv(d1))
d2 = dist([0, 0], [3, 1], [1, 2])
assert abs(d2 - hesse([0, 0], 2, -1, 5)) < mp.mpf(10) ** -30
add("abstandpunktg", "abstandpunktg({0,0},{3,1},{1,2})", "Lehrbuch: Y = (0|0) zur Geraden 2x-y=5",
    dv(d2) + [{"equals": "sqrt(5)", "at": {}}])
add("abstandpunktg", "abstandpunktg({4,7},{1,2},{3,4})", "Lehrbuch", dv(dist([4, 7], [1, 2], [3, 4])))
add("abstandpunktg", "abstandpunktg({7,10},{1,2},{3,4})", "Lehrbuch: Punkt auf g", dv(dist([7, 10], [1, 2], [3, 4])))
add("abstandpunktg", "abstandpunktg({5,-2,5},{1,0,-2},{2,-1,3})", "Lehrbuch: Raum",
    dv(dist([5, -2, 5], [1, 0, -2], [2, -1, 3])))
add("abstandpunktg", "abstandpunktg({-3,2,-8},{1,0,-2},{2,-1,3})", "Lehrbuch: Punkt auf g im Raum",
    dv(dist([-3, 2, -8], [1, 0, -2], [2, -1, 3])))
add("abstandpunktg", "abstandpunktg({1,2,3},{0,0,0},{1,0,0})", "Abstand von der x-Achse",
    dv(dist([1, 2, 3], [0, 0, 0], [1, 0, 0])) + [{"equals": "sqrt(13)", "at": {}}])
add("abstandpunktg", "abstandpunktg([1;2],[0,0],{1,1})", "Vektoren als Matrizen",
    dv(dist([1, 2], [0, 0], [1, 1])) + [{"equals": "sqrt(2)/2", "at": {}}])
add("abstandpunktg", "abstandpunktg([5,0],[1;2],[3;4])", "Zeilen- und Spaltenvektoren (Gerade -4x+3y=2)",
    dv(dist([5, 0], [1, 2], [3, 4])))
add("abstandpunktg", "abstandpunktg([5;-2;5],[1,0,-2],[2,-1,3])", "Lehrbuch: Vektoren als Matrizen",
    dv(dist([5, -2, 5], [1, 0, -2], [2, -1, 3])))
add("abstandpunktg", "abstandpunktg([5,-2,5],[1;0;-2],[2;-1;3])", "Lehrbuch: Zeilen- und Spaltenvektoren",
    dv(dist([5, -2, 5], [1, 0, -2], [2, -1, 3])))
add("abstandpunktg", "abstandpunktg({1.5,2},{0,0.25},{-2,0.5})", "Dezimalzahlen",
    dv(dist(["1.5", 2], [0, "0.25"], [-2, "0.5"])))
err("abstandpunktg", "abstandpunktg({7,10},{1,2},{0,0})", "Fehlerfall Nullvektor")
err("abstandpunktg", "abstandpunktg({7,10},{1,2,3},{1,0,0})", "Fehlerfall verschiedene Dimension")
err("abstandpunktg", "abstandpunktg({1,2,3,4},{1,2,3,5},{1,0,0,0})", "Fehlerfall 4 Koordinaten")


# wrong kind of argument: a number or a 2x2 matrix where a point / vector is expected ------------
# (name shown in the message, kind, valid example) for every point/vector parameter, in call order
ARGS = {
    "gerade2p": [("P", "P", "{1,2}"), ("Q", "P", "{4,8}")],
    "geradepr": [("P", "P", "{1,2}"), ("g", "V", "{3,4}")],
    "geradepn": [("P", "P", "{3,1}"), ("n", "V", "{2,-1}")],
    "schnittpar": [("P1", "P", "{1,2}"), ("g1", "V", "{3,4}"), ("P2", "P", "{0,0}"), ("g2", "V", "{1,0}")],
    "punktaufgerade": [("X", "P", "{7,10}"), ("P", "P", "{1,2}"), ("g", "V", "{3,4}")],
    "abstandpunktg": [("Q", "P", "{5,0}"), ("P", "P", "{1,2}"), ("g", "V", "{3,4}")],
}
for fn, params in ARGS.items():
    for i, (name, kind, _) in enumerate(params):
        message = (f"Fehler: {name} muss ein Punkt sein, z. B. {{1,2}}" if kind == "P"
                   else f"Fehler: {name} muss ein Vektor sein, z. B. {{3,4}}")
        for wrong, what in (("5", "Zahl"), ("[1,2;3,4]", "2x2-Matrix")):
            args = [wrong if j == i else example for j, (_, _, example) in enumerate(params)]
            add(fn, f"{fn}({','.join(args)})", f"Fehlerfall {what} statt {'Punkt' if kind == 'P' else 'Vektor'} ({name})",
                [{"string": message}])


def main() -> None:
    out = Path(__file__).with_name("p06a_geraden.json")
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
