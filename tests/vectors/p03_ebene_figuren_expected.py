#!/usr/bin/env python3
"""Expected values of the test vectors of package P03 "ebene-figuren".

    python tests/vectors/p03_ebene_figuren_expected.py          # writes p03_ebene_figuren.json
    python tests/vectors/p03_ebene_figuren_expected.py --check  # compares with the file on disk

Every number in ``p03_ebene_figuren.json`` is produced here, independently of the
Basic sources and of the emulator, with mpmath (30 digits) from the usual textbook
formulas of plane geometry (triangles, quadrilaterals, circles) and trigonometry
(sine and cosine laws).

The triangle solver below deliberately uses OTHER formulas than ``dreieck.bas``:

* every case is reduced to the three side lengths (SWS: cosine law; WSW: sine law;
  SSW: the quadratic  c^2 - 2*b*cos(alpha)*c + b^2 - a^2 = 0  for the third side
  instead of arcsin and 180 - beta);
* the angles come from the half-angle formula tan(alpha/2) = rho/(s-a) with the
  inradius rho (instead of arccos), the area from Heron's formula (instead of
  a*b*sin(gamma)/2), R = a*b*c/(4*A), rho = A/s, h_a = 2*A/a.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from mpmath import atan2, cos, degrees, mp, mpf, pi, radians, sin, sqrt

mp.dps = 30
OUT = Path(__file__).with_name("p03_ebene_figuren.json")
REL = "rel 1e-9"
ABS = "abs 1e-9"
X = "x"

# labels exactly as in the .bas sources
L_TRI = ["a", "b", "c", "Winkel α (°)", "Winkel β (°)", "Winkel γ (°)", "Fläche A", "Umfang u",
         "Umkreis R", "Inkreis r", "ha", "hb", "hc"]


def f(v) -> float:
    return float(v)


def num(label, value, tol=REL, col=None):
    c = {"label": label, "value": f(value), "tol": tol}
    if col is not None:
        c["col"] = col
    return c


def eq(label, text, col=None):
    c = {"label": label, "equals": text, "at": {}}
    if col is not None:
        c["col"] = col
    return c


def cellstr(label, text, col=2):
    c = {"label": label, "string": text}
    if col != 2:
        c["col"] = col
    return c


FEHLER = [{"startswith": "Fehler: "}]


# --------------------------------------------------------------------------- triangle (reference)
def from_sides(a, b, c):
    """All quantities of the triangle with sides a, b, c (list in the order of L_TRI)."""
    a, b, c = mpf(a), mpf(b), mpf(c)
    assert a < b + c and b < a + c and c < a + b, "no triangle"
    s = (a + b + c) / 2
    area = sqrt(s * (s - a) * (s - b) * (s - c))                 # Heron's formula
    rho = area / s                                               # inradius
    al, be, ga = (2 * degrees(atan2(rho, s - side)) for side in (a, b, c))
    assert abs(al + be + ga - 180) < mpf(10) ** -25
    big_r = a * b * c / (4 * area)
    # cross-checks with the textbook formulas that the Basic code uses
    assert abs(a ** 2 - (b ** 2 + c ** 2 - 2 * b * c * cos(radians(al)))) < mpf(10) ** -22 * a ** 2
    assert abs(a / sin(radians(al)) - 2 * big_r) < mpf(10) ** -22 * big_r
    assert abs(area - a * b * sin(radians(ga)) / 2) < mpf(10) ** -22 * area
    return [a, b, c, al, be, ga, area, a + b + c, big_r, rho, 2 * area / a, 2 * area / b, 2 * area / c]


def sws(side1, side2, angle):
    """Third side opposite the included angle (degrees)."""
    side1, side2 = mpf(side1), mpf(side2)
    return sqrt(side1 ** 2 + side2 ** 2 - 2 * side1 * side2 * cos(radians(mpf(angle))))


def wsw(side, angle_opposite, angle_other):
    """Side opposite ``angle_other`` when ``side`` lies opposite ``angle_opposite`` (sine law)."""
    return mpf(side) * sin(radians(mpf(angle_other))) / sin(radians(mpf(angle_opposite)))


def ssw(side_opp, side_adj, angle):
    """Possible third sides when ``angle`` (degrees) lies opposite ``side_opp``; descending order
    (the larger third side belongs to the acute second angle = "Lösung 1")."""
    p, q, w = mpf(side_opp), mpf(side_adj), radians(mpf(angle))
    disc = p ** 2 - (q * sin(w)) ** 2
    if disc < 0:
        return []
    roots = {q * cos(w) + sqrt(disc), q * cos(w) - sqrt(disc)}
    return sorted((r for r in roots if r > 0), reverse=True)


def tri_checks(vals, col=2, tol=REL, labels=L_TRI):
    return [num(lab, v, tol, col if col != 2 else None) for lab, v in zip(L_TRI, vals) if lab in labels]


def one_solution(vals, labels=L_TRI):
    """One solution: ordinary 2-column label table (no "Lösung" row, no third column);
    the width itself is checked by the colDim vectors below."""
    return tri_checks(vals, labels=labels)


VEC: list[dict] = []


def add(fn, call, source, checks):
    VEC.append({"fn": fn, "call": call, "source": source, "checks": checks})


# =========================================================================== dreieck
# --- SSS
t = from_sides(70, 94, 46)
assert abs(t[3] - mpf("45.58783780411356")) < 1e-10 and abs(t[6] - mpf("1544.3688031037145")) < 1e-8
add("dreieck", "dreieck(70,94,46,x,x,x)", "Lehrbuch", one_solution(t))
t = from_sides(sqrt(3) / 2, sqrt(3) / 2, sqrt(2))
assert abs(cos(radians(t[5])) + mpf(1) / 3) < mpf(10) ** -25          # cos(alpha) = -1/3 (printed)
assert abs(t[5] - mpf("109.47")) < 0.005                               # printed: 109,47 Grad
add("dreieck", "dreieck(sqrt(3)/2,sqrt(3)/2,sqrt(2),x,x,x)", "Lehrbuch: Bindungswinkel Methan",
    one_solution(t))
t = from_sides(3, 4, 5)
assert t[5] == 90 or abs(t[5] - 90) < mpf(10) ** -25
add("dreieck", "dreieck(3,4,5,x,x,x)", "Lehrbuch: Kosinussatz/Sinussatz 2R",
    one_solution(t))
add("dreieck", "dreieck(13,14,15,x,x,x)", "Lehrbuch: Cosinussatz SSS; Heron, Höhen",
    one_solution(from_sides(13, 14, 15)))
add("dreieck", "dreieck(7,8,9,x,x,x)", "Lehrbuch: Cosinussatz SSS",
    one_solution(from_sides(7, 8, 9)))
add("dreieck", "dreieck(4,5,8,x,x,x)", "Lehrbuch: Cosinussatz SSS, stumpfer Winkel",
    one_solution(from_sides(4, 5, 8)))
add("dreieck", "dreieck(4.5,6.2,3.1,x,x,x)", "Lehrbuch: Heron, Höhen, Dezimalzahlen",
    one_solution(from_sides("4.5", "6.2", "3.1")))
add("dreieck", "dreieck(2,3,6,x,x,x)", "Lehrbuch: SSS: Dreiecksungleichung verletzt", FEHLER)
add("dreieck", "dreieck(1,2,3,x,x,x)", "edge: entartet a+b=c",
    [{"startswith": "Fehler: Dreieck ist entartet"}])
add("dreieck", "dreieck(0.1,0.2,0.3,x,x,x)", "edge: entartet a+b=c mit Dezimalzahlen",
    [{"startswith": "Fehler: Dreieck ist entartet"}])
# --- SWS (each position of the unknown side)
t = from_sides(sws(5, 7, 60), 5, 7)
assert abs(t[0] ** 2 - 39) < mpf(10) ** -25                            # a = sqrt(39)
add("dreieck", "dreieck(x,5,7,60,x,x)",
    "Lehrbuch: Cosinussatz SWS, Flächenformel", one_solution(t))
add("dreieck", "dreieck(6.5,4.2,x,x,x,112)", "Lehrbuch: Cosinussatz SWS, stumpfer Winkel",
    one_solution(from_sides("6.5", "4.2", sws("6.5", "4.2", 112))))
t = from_sides(4, sws(4, 9, 150), 9)
assert abs(t[6] - 9) < mpf(10) ** -25
add("dreieck", "dreieck(4,x,9,x,150,x)", "Lehrbuch: Trigonometrische Flächenformel", one_solution(t))
add("dreieck", "dreieck(3.2,5.5,x,x,x,73)", "Lehrbuch: Trigonometrische Flächenformel",
    one_solution(from_sides("3.2", "5.5", sws("3.2", "5.5", 73))))
# --- WSW / SWW (each position of the known side)
t = from_sides(wsw(10, 80, 40), wsw(10, 80, 60), 10)
add("dreieck", "dreieck(x,x,10,40,60,x)", "Lehrbuch: Sinussatz WSW", one_solution(t))
t = from_sides(8, wsw(8, 35, 100), wsw(8, 35, 45))
add("dreieck", "dreieck(8,x,x,35,100,x)", "Lehrbuch: Sinussatz SWW", one_solution(t))
add("dreieck", "dreieck(8,x,x,x,100,45)", "Lehrbuch: Sinussatz WSW (gleiches Dreieck wie)", one_solution(t))
t = from_sides(wsw(12, 60, 50), 12, wsw(12, 60, 70))
add("dreieck", "dreieck(x,12,x,50,x,70)", "Lehrbuch: Sinussatz SWW, Seite b gegeben", one_solution(t))
add("dreieck", "dreieck(x,x,10,100,90,x)", "edge: Winkelsumme >= 180", FEHLER)
add("dreieck", "dreieck(x,x,10,90,90,x)", "edge: Winkelsumme = 180", FEHLER)
# --- SSW
cs = ssw(133, 109, "47.4")
assert len(cs) == 1                                                     # a > b: unique
t = from_sides(133, 109, cs[0])
assert abs(t[4] - mpf("37.104277981936185")) < 1e-10 and abs(t[2] - mpf("179.85215282015844")) < 1e-9
add("dreieck", "dreieck(133,109,x,47.4,x,x)", "Lehrbuch", one_solution(t))
cs = ssw(7, 10, 30)
assert len(cs) == 2
t1, t2 = from_sides(7, 10, cs[0]), from_sides(7, 10, cs[1])
assert abs(t1[4] + t2[4] - 180) < mpf(10) ** -25                        # beta and 180 - beta
assert abs(t1[4] - mpf("45.584691402807024")) < 1e-10 and abs(t2[2] - mpf("3.76127455227803")) < 1e-10
add("dreieck", "dreieck(7,10,x,30,x,x)",
    "Lehrbuch: Sinussatz SSW, zwei Lösungen; Warnhinweis",
    [cellstr("Lösung", "1 von 2"), cellstr("Lösung", "2 von 2", 3)] + tri_checks(t1) + tri_checks(t2, col=3))
# same triangle with the roles rotated: b, c, beta given / c, a, gamma given
r1, r2 = from_sides(cs[0], 7, 10), from_sides(cs[1], 7, 10)
add("dreieck", "dreieck(x,7,10,x,30,x)", "Lehrbuch: Sinussatz SSW, zwei Lösungen (b, c, β gegeben)",
    [cellstr("Lösung", "1 von 2"), cellstr("Lösung", "2 von 2", 3)] + tri_checks(r1) + tri_checks(r2, col=3))
r1, r2 = from_sides(10, cs[0], 7), from_sides(10, cs[1], 7)
add("dreieck", "dreieck(10,x,7,x,x,30)", "Lehrbuch: Sinussatz SSW, zwei Lösungen (a, c, γ gegeben)",
    [cellstr("Lösung", "1 von 2"), cellstr("Lösung", "2 von 2", 3)] + tri_checks(r1) + tri_checks(r2, col=3))
# the known angle lies opposite the SECOND of the two known sides
cs = ssw(7, 10, 30)
r1, r2 = from_sides(10, 7, cs[0]), from_sides(10, 7, cs[1])
add("dreieck", "dreieck(10,7,x,x,30,x)", "Lehrbuch: Sinussatz SSW, zwei Lösungen (a, b, β gegeben)",
    [cellstr("Lösung", "1 von 2"), cellstr("Lösung", "2 von 2", 3)] + tri_checks(r1) + tri_checks(r2, col=3))
r1, r2 = from_sides(cs[0], 10, 7), from_sides(cs[1], 10, 7)
add("dreieck", "dreieck(x,10,7,x,x,30)", "Lehrbuch: Sinussatz SSW, zwei Lösungen (b, c, γ gegeben)",
    [cellstr("Lösung", "1 von 2"), cellstr("Lösung", "2 von 2", 3)] + tri_checks(r1) + tri_checks(r2, col=3))
r1, r2 = from_sides(7, cs[0], 10), from_sides(7, cs[1], 10)
add("dreieck", "dreieck(7,x,10,30,x,x)", "Lehrbuch: Sinussatz SSW, zwei Lösungen (a, c, α gegeben)",
    [cellstr("Lösung", "1 von 2"), cellstr("Lösung", "2 von 2", 3)] + tri_checks(r1) + tri_checks(r2, col=3))
cs = ssw(12, 10, 30)
assert len(cs) == 1
add("dreieck", "dreieck(12,10,x,30,x,x)", "Lehrbuch: Sinussatz SsW, eine Lösung",
    one_solution(from_sides(12, 10, cs[0])))
assert ssw(4, 10, 30) == []
add("dreieck", "dreieck(4,10,x,30,x,x)", "Lehrbuch: Sinussatz SSW, keine Lösung (sin β > 1)", FEHLER)
cs = ssw(5, 10, 30)                                                     # sin(beta) = 1: double root
t = from_sides(5, 10, 10 * cos(radians(mpf(30))))
assert abs(t[4] - 90) < mpf(10) ** -25 and abs(t[5] - 60) < mpf(10) ** -25
add("dreieck", "dreieck(5,10,x,30,x,x)", "Lehrbuch: Sinussatz SSW, Grenzfall β = 90°", one_solution(t))
cs = ssw(5, 5, 50)                                                      # equal sides: isosceles, one solution
assert len(cs) == 1
t = from_sides(5, 5, cs[0])
assert abs(t[4] - 50) < mpf(10) ** -25
add("dreieck", "dreieck(5,5,x,50,x,x)", "edge: SSW mit a = b (gleichschenkelig)", one_solution(t))
add("dreieck", "dreieck(5,5,x,90,x,x)", "edge: SSW mit a = b und α = 90°", FEHLER)
add("dreieck", "dreieck(4,10,x,120,x,x)", "edge: SSW, stumpfer Winkel gegenüber der kürzeren Seite", FEHLER)
cs = ssw(10, 4, 120)
assert len(cs) == 1
add("dreieck", "dreieck(10,4,x,120,x,x)", "edge: SSW, stumpfer Winkel gegenüber der längeren Seite",
    one_solution(from_sides(10, 4, cs[0])))
# --- table width: one solution -> 2 columns (CATALOG), two solutions -> 3 columns
for call in ("dreieck(70,94,46,x,x,x)", "dreieck(x,5,7,60,x,x)", "dreieck(8,x,x,35,100,x)",
             "dreieck(12,10,x,30,x,x)", "dreieck(5,10,x,30,x,x)", "dreieck(5,5,x,50,x,x)"):
    add("dreieck", "colDim(%s)" % call, "CATALOG: eine Lösung → 2-spaltige Tabelle", [{"value": 2, "tol": "abs 0"}])
    add("dreieck", "rowDim(%s)" % call, "eine Lösung: 13 Zeilen, keine Zeile Lösung", [{"value": 13, "tol": "abs 0"}])
add("dreieck", "colDim(dreieck(7,10,x,30,x,x))", "CATALOG: zwei Lösungen → 3-spaltige Tabelle",
    [{"value": 3, "tol": "abs 0"}])
add("dreieck", "rowDim(dreieck(7,10,x,30,x,x))", "zwei Lösungen: Zeile Lösung + 13 Zeilen",
    [{"value": 14, "tol": "abs 0"}])
# --- angle typed with the degree sign: in a Radian document 60° arrives as pi/3 (exact) -> error;
# in an Approximate document the decimal 60*pi = 188.5 is outside 0..180 -> also a Winkel error
add("dreieck", "dreieck(x,x,10,60*pi,60*pi,x)", "error: Winkel mit π (°-Zeichen im Bogenmaß-Dokument)",
    [{"startswith": "Fehler: Winkel"}])
# --- input errors
add("dreieck", "dreieck(3,4,5,90,x,x)", "error: vier Größen gegeben", FEHLER)
add("dreieck", "dreieck(3,4,x,x,x,x)", "error: nur zwei Größen gegeben", FEHLER)
add("dreieck", "dreieck(x,x,x,60,60,60)", "error: keine Seite gegeben (WWW)", FEHLER)
add("dreieck", "dreieck(-3,4,5,x,x,x)", "error: negative Seite", FEHLER)
add("dreieck", "dreieck(3,4,x,x,x,180)", "error: Winkel nicht zwischen 0° und 180°", FEHLER)
# x with a value: written with the | operator (the same effect as a stored x, but without storing
# anything - the vectors are also used for the self-test on the handheld)
add("dreieck", "dreieck(70,94,46,x,x,x)|x=5", "error: x hat einen Wert", FEHLER)
# --- right triangles solved as general triangles (γ = 90°)
t = from_sides(wsw(10, 90, 30), wsw(10, 90, 60), 10)
assert abs(t[0] - 5) < mpf(10) ** -25 and abs(t[1] - mpf("8.660254037844387")) < 1e-14
add("dreieck", "dreieck(x,x,10,30,x,90)", "Lehrbuch: sin/cos im rechtwinkeligen Dreieck", one_solution(t))
t = from_sides(wsw(8, "37.5", "52.5"), 8, wsw(8, "37.5", 90))
assert abs(t[0] - mpf("10.425802982729646")) < 1e-13 and abs(t[2] - mpf("13.141437053636652")) < 1e-13
add("dreieck", "dreieck(x,8,x,52.5,x,90)", "Lehrbuch: tan/cos im rechtwinkeligen Dreieck", one_solution(t))

# =========================================================================== heron
def heron(a, b, c):
    a, b, c = mpf(a), mpf(b), mpf(c)
    s = (a + b + c) / 2
    return sqrt(s * (s - a) * (s - b) * (s - c))


assert heron(13, 14, 15) == 84
add("heron", "heron(13,14,15)", "Lehrbuch: Heron'sche Flächenformel",
    [{"value": f(heron(13, 14, 15)), "tol": ABS}, {"equals": "84", "at": {}}])
add("heron", "heron(7,8,9)", "Lehrbuch: Heron'sche Flächenformel",
    [{"value": f(heron(7, 8, 9)), "tol": REL}, {"equals": "12*sqrt(5)", "at": {}}])
add("heron", "heron(4.5,6.2,3.1)", "Lehrbuch: Heron'sche Flächenformel, Dezimalzahlen",
    [{"value": f(heron("4.5", "6.2", "3.1")), "tol": REL}])
add("heron", "heron(70,94,46)", "Lehrbuch: Flächeninhalt",
    [{"value": f(heron(70, 94, 46)), "tol": REL}])
add("heron", "heron(3,4,5)", "Lehrbuch: Probe: A = a·b/2 = 6", [{"value": 6.0, "tol": ABS}])
assert abs(heron(sqrt(2), sqrt(2), 2) - 1) < mpf(10) ** -25
add("heron", "heron(sqrt(2),sqrt(2),2)", "edge: exakte Wurzeln als Seiten", [{"value": 1.0, "tol": REL}])
add("heron", "heron(1,2,5)", "Lehrbuch: Heron: Dreiecksungleichung verletzt",
    [{"startswith": "Fehler: kein Dreieck möglich"}])
add("heron", "heron(1,2,3)", "Lehrbuch: Heron: entartetes Dreieck a+b=c",
    [{"startswith": "Fehler: Dreieck ist entartet"}])
add("heron", "heron(0.1,0.2,0.3)", "edge: entartet a+b=c mit Dezimalzahlen",
    [{"startswith": "Fehler: Dreieck ist entartet"}])
add("heron", "heron(0,4,5)", "error: Seite 0", FEHLER)
add("heron", "heron(x,4,5)", "error: x ist hier nicht möglich", FEHLER)

# =========================================================================== dreieckgh
L_GH = ["Grundlinie g", "Höhe h", "Fläche A"]


def gh(call, source, g, h, a, tol=REL, extra=()):
    add("dreieckgh", call, source, [num(l, v, tol) for l, v in zip(L_GH, (g, h, a))] + list(extra))


gh("dreieckgh(6,4,x)", "Lehrbuch: Allgemeines Dreieck A = a·ha/2", 6, 4, mpf(6) * 4 / 2, ABS)
gh("dreieckgh(x,4,12)", "Lehrbuch: A = a·ha/2 nach der Seite umgeformt", mpf(2) * 12 / 4, 4, 12, ABS)
gh("dreieckgh(6,x,12)", "Lehrbuch: A = a·ha/2 nach der Höhe umgeformt", 6, mpf(2) * 12 / 6, 12, ABS)
gh("dreieckgh(13,x,84)", "Lehrbuch: Höhe ha des Dreiecks 13-14-15", 13, mpf(168) / 13, 84,
   extra=[eq("Höhe h", "168/13")])
gh("dreieckgh(15,x,84)", "Lehrbuch: Höhe hc des Dreiecks 13-14-15", 15, mpf(56) / 5, 84,
   extra=[eq("Höhe h", "56/5")])
a_ = heron("4.5", "6.2", "3.1")
assert repr(f(a_)) == "6.63698726833192"
gh("dreieckgh(6.2,x,6.63698726833192)", "Lehrbuch: Höhe hb aus der Heron-Fläche", mpf("6.2"),
   2 * a_ / mpf("6.2"), a_)
add("dreieckgh", "dreieckgh(6,4,12)", "error: kein x", FEHLER)
add("dreieckgh", "dreieckgh(x,x,12)", "error: zwei x", FEHLER)
add("dreieckgh", "dreieckgh(x,0,12)", "error: Höhe 0 (Division durch 0)", FEHLER)
add("dreieckgh", "dreieckgh(-6,4,x)", "error: negative Seite", FEHLER)

# =========================================================================== rechtwdreieck
L_RW = ["Kathete a", "Kathete b", "Hypotenuse c", "Winkel α (°)", "Winkel β (°)", "Fläche A", "Umfang u",
        "Höhe hc", "Abschnitt p", "Abschnitt q"]


def right_triangle(a=None, b=None, c=None):
    """Right triangle (c hypotenuse) from two of its sides -> values in the order of L_RW."""
    if c is None:
        a, b = mpf(a), mpf(b)
        c = sqrt(a ** 2 + b ** 2)
    elif b is None:
        a, c = mpf(a), mpf(c)
        b = sqrt(c ** 2 - a ** 2)
    else:
        b, c = mpf(b), mpf(c)
        a = sqrt(c ** 2 - b ** 2)
    hc = a * b / c
    p, q = a ** 2 / c, b ** 2 / c
    alpha, beta = degrees(atan2(a, b)), degrees(atan2(b, a))
    # Euclid / Pythagoras / sine identities as cross-checks
    assert abs(p + q - c) < mpf(10) ** -25 * c and abs(hc ** 2 - p * q) < mpf(10) ** -25 * c ** 2
    assert abs(sin(radians(alpha)) - a / c) < mpf(10) ** -25 and abs(alpha + beta - 90) < mpf(10) ** -25
    return [a, b, c, alpha, beta, a * b / 2, a + b + c, hc, p, q]


def rw(call, source, vals, tol=REL, extra=()):
    add("rechtwdreieck", call, source, [num(l, v, tol) for l, v in zip(L_RW, vals)] + list(extra))


v = right_triangle(a=3, b=4)
assert [f(z) for z in (v[2], v[5], v[7], v[8], v[9], v[6])] == [5.0, 6.0, 2.4, 1.8, 3.2, 12.0]
rw("rechtwdreieck(3,4,x)", "Lehrbuch: Rechtwinkeliges Dreieck", v,
   extra=[eq("Hypotenuse c", "5"), eq("Höhe hc", "12/5"), eq("Abschnitt p", "9/5"), eq("Abschnitt q", "16/5")])
rw("rechtwdreieck(5,12,x)", "Lehrbuch: Rechtwinkeliges Dreieck", right_triangle(a=5, b=12))
rw("rechtwdreieck(1,1,x)", "Lehrbuch: Rechtwinkeliges Dreieck, exakte Wurzeln; d² = 1² + 1²", right_triangle(a=1, b=1),
   extra=[eq("Hypotenuse c", "sqrt(2)"), eq("Höhe hc", "sqrt(2)/2"), eq("Umfang u", "2+sqrt(2)")])
rw("rechtwdreieck(2.5,6,x)", "Lehrbuch: Rechtwinkeliges Dreieck, Dezimalzahlen",
   right_triangle(a="2.5", b=6))
v = right_triangle(a=6, c=10)
assert f(v[1]) == 8.0 and f(v[5]) == 24.0
rw("rechtwdreieck(6,x,10)", "Lehrbuch: Satz des Pythagoras: Kathete b", v)
rw("rechtwdreieck(3,x,7)", "Lehrbuch: Satz des Pythagoras: irrationale Kathete", right_triangle(a=3, c=7),
   extra=[eq("Kathete b", "2*sqrt(10)")])
rw("rechtwdreieck(x,8,10)", "Lehrbuch: Satz des Pythagoras: Kathete a", right_triangle(b=8, c=10))
v = right_triangle(a=5, c=10)
assert abs(v[3] - 30) < mpf(10) ** -25 and abs(v[1] - mpf("8.660254037844387")) < 1e-14
rw("rechtwdreieck(5,x,10)", "Lehrbuch: sin/cos im rechtwinkeligen Dreieck: α = 30°", v)
v = right_triangle(a=5, c=13)
assert abs(v[3] - mpf("22.619864948040426")) < 1e-12
rw("rechtwdreieck(5,x,13)", "Lehrbuch: Winkel aus Gegenkathete und Hypotenuse", v)
v = right_triangle(a=1, b=sqrt(2))
assert abs(v[2] ** 2 - 3) < mpf(10) ** -25
rw("rechtwdreieck(1,sqrt(2),x)", "Lehrbuch: Raumdiagonale r des Einheitswürfels (r² = 1 + 2)", v,
   extra=[eq("Hypotenuse c", "sqrt(3)")])
v = right_triangle(a=17, b=100)
assert abs(v[3] - mpf("9.648045316098157")) < 1e-13
rw("rechtwdreieck(17,100,x)", "Lehrbuch: Steigungswinkel bei 17 % Steigung", v)
add("rechtwdreieck", "rechtwdreieck(3,4,5)", "error: kein x", FEHLER)
add("rechtwdreieck", "rechtwdreieck(x,x,5)", "error: zwei x", FEHLER)
add("rechtwdreieck", "rechtwdreieck(5,x,3)", "error: Hypotenuse kürzer als Kathete", FEHLER)
add("rechtwdreieck", "rechtwdreieck(x,5,5)", "error: Hypotenuse gleich Kathete", FEHLER)
add("rechtwdreieck", "rechtwdreieck(-3,4,x)", "error: negative Seite", FEHLER)

# =========================================================================== hoehensatz
L_HS = ["Abschnitt p", "Abschnitt q", "Höhe hc", "Hypotenuse c", "Kathete a", "Kathete b", "Fläche A"]


def hs_vals(p, q):
    p, q = mpf(p), mpf(q)
    h, c = sqrt(p * q), p + q
    a, b = sqrt(c * p), sqrt(c * q)
    assert abs(a ** 2 + b ** 2 - c ** 2) < mpf(10) ** -25 * c ** 2      # Pythagoras
    return [p, q, h, c, a, b, a * b / 2]


def hs(call, source, vals, tol=REL, extra=()):
    add("hoehensatz", call, source, [num(l, v, tol) for l, v in zip(L_HS, vals)] + list(extra))


v = hs_vals(4, 9)
assert [f(v[2]), f(v[3]), f(v[6])] == [6.0, 13.0, 39.0]
hs("hoehensatz(4,9,x)", "Lehrbuch: Höhensatz und Kathetensatz aus p, q", v,
   extra=[eq("Höhe hc", "6"), eq("Kathete a", "2*sqrt(13)")])
hs("hoehensatz(x,9,6)", "Lehrbuch: Höhensatz nach p umgeformt", v)
hs("hoehensatz(4,x,6)", "Lehrbuch: Höhensatz nach q umgeformt", v)
v = hs_vals("1.8", "3.2")
assert abs(v[2] - mpf("2.4")) < mpf(10) ** -25 and abs(v[4] - 3) < mpf(10) ** -25
hs("hoehensatz(1.8,3.2,x)", "Lehrbuch: Höhensatz im Dreieck 3-4-5", v)
hs("hoehensatz(x,3.2,2.4)", "Lehrbuch: Höhensatz im Dreieck 3-4-5, p gesucht", v)
add("hoehensatz", "hoehensatz(4,9,6)", "error: kein x", FEHLER)
add("hoehensatz", "hoehensatz(x,0,6)", "error: q = 0 (Division durch 0)", FEHLER)
add("hoehensatz", "hoehensatz(-4,9,x)", "error: negativer Abschnitt", FEHLER)
add("hoehensatz", "hoehensatz(x,x,6)", "error: zwei x", FEHLER)

# =========================================================================== kathetensatz
L_KS = ["Kathete a", "Hypotenuse c", "Abschnitt p", "Abschnitt q", "Kathete b", "Höhe hc", "Fläche A"]


def ks_vals(a, c):
    a, c = mpf(a), mpf(c)
    p = a ** 2 / c
    q = c - p
    b = sqrt(c ** 2 - a ** 2)                                           # Pythagoras (not c*q)
    hc = a * b / c
    assert abs(b ** 2 - c * q) < mpf(10) ** -25 * c ** 2 and abs(hc ** 2 - p * q) < mpf(10) ** -25 * c ** 2
    return [a, c, p, q, b, hc, a * b / 2]


def ks(call, source, vals, tol=REL, extra=()):
    add("kathetensatz", call, source, [num(l, v, tol) for l, v in zip(L_KS, vals)] + list(extra))


v = ks_vals(3, 5)
assert [f(z) for z in v] == [3.0, 5.0, 1.8, 3.2, 4.0, 2.4, 6.0]
ks("kathetensatz(3,5,x)", "Lehrbuch: Kathetensatz a² = c·p im Dreieck 3-4-5", v, extra=[eq("Abschnitt p", "9/5")])
ks("kathetensatz(x,5,1.8)", "Lehrbuch: Kathetensatz, a gesucht", v)
ks("kathetensatz(3,x,1.8)", "Lehrbuch: Kathetensatz, c gesucht", v)
v = ks_vals(4, 5)
assert f(v[2]) == 3.2
ks("kathetensatz(4,5,x)", "Lehrbuch: Kathetensatz b² = c·q (b und q statt a und p)", v)
v = ks_vals(5, 13)
assert abs(v[2] - mpf("1.9230769230769231")) < 1e-15 and abs(v[5] - mpf("4.615384615384615")) < 1e-14
ks("kathetensatz(5,13,x)", "Lehrbuch: Kathetensatz im Dreieck 5-12-13", v)
v = ks_vals(sqrt(52), 13)
assert abs(v[2] - 4) < mpf(10) ** -25 and abs(v[5] - 6) < mpf(10) ** -25
ks("kathetensatz(x,13,4)", "Lehrbuch: Höhensatz und Kathetensatz aus p = 4, q = 9", v,
   extra=[eq("Kathete a", "2*sqrt(13)")])
add("kathetensatz", "kathetensatz(3,5,1.8)", "error: kein x", FEHLER)
add("kathetensatz", "kathetensatz(5,3,x)", "error: Kathete länger als Hypotenuse", FEHLER)
add("kathetensatz", "kathetensatz(x,5,6)", "error: p länger als c", FEHLER)
add("kathetensatz", "kathetensatz(3,x,4)", "error: p länger als a", FEHLER)
add("kathetensatz", "kathetensatz(3,x,0)", "error: p = 0 (Division durch 0)", FEHLER)

# =========================================================================== istrechtwinklig
def largest_angle(p, q, h):
    """Angle (degrees) opposite the longest side h."""
    return from_sides(p, q, h)[5]


def s(call, source, text):
    add("istrechtwinklig", call, source, [{"string": text}])


assert 8 ** 2 + 15 ** 2 == 17 ** 2 and 4 ** 2 + 5 ** 2 != 6 ** 2
s("istrechtwinklig(8,15,17)", "Lehrbuch: Satz des Pythagoras, Probe",
  "Ja: rechtwinkelig, Hypotenuse c (a²+b²=c²)")
w = largest_angle(4, 5, 6)
assert abs(w - mpf("82.819244218")) < 1e-8
s("istrechtwinklig(4,5,6)", "Lehrbuch: Satz des Pythagoras, Probe",
  "Nein: nicht rechtwinkelig, größter Winkel γ = %.2f°" % f(w))
s("istrechtwinklig(5,3,4)", "Lehrbuch: Satz des Pythagoras: Hypotenuse ist a", "Ja: rechtwinkelig, Hypotenuse a (b²+c²=a²)")
s("istrechtwinklig(3,5,4)", "Lehrbuch: Satz des Pythagoras: Hypotenuse ist b", "Ja: rechtwinkelig, Hypotenuse b (a²+c²=b²)")
s("istrechtwinklig(1,1,sqrt(2))", "Lehrbuch: Satz des Pythagoras, exakte Wurzel",
  "Ja: rechtwinkelig, Hypotenuse c (a²+b²=c²)")
s("istrechtwinklig(1.5,2,2.5)", "Lehrbuch: Satz des Pythagoras, Dezimalzahlen", "Ja: rechtwinkelig, Hypotenuse c (a²+b²=c²)")
w = largest_angle(1, 1, "1.4142")
assert abs(w - 90) < mpf("0.5") and "%.4f" % f(w) == "89.9989"
s("istrechtwinklig(1,1,1.4142)", "edge: gerundete Hypotenuse",
  "Nein: nur fast rechtwinkelig, größter Winkel γ = %.4f° (gerundete Seiten?)" % f(w))
w = largest_angle(7, 5, 9)                                              # longest side is b = 9
assert abs(w - mpf("95.739170477")) < 1e-8
s("istrechtwinklig(7,9,5)", "edge: stumpfwinkelig, längste Seite b",
  "Nein: nicht rechtwinkelig, größter Winkel β = %.2f°" % f(w))
# needle triangles: isosceles, the largest angle is close to but not 90° (cos = 1/(2N))
for call, n in (("istrechtwinklig(1,100000,100000)", 100000), ("istrechtwinklig(100000,1,100000)", 100000)):
    w = largest_angle(1, n, n)
    assert 89.99 < w < 90 and abs(cos(radians(w)) - mpf(1) / (2 * n)) < mpf(10) ** -25
    s(call, "edge: Nadeldreieck, NICHT rechtwinkelig (1 + N² ≠ N²)",
      "Nein: nur fast rechtwinkelig, größter Winkel γ = %.4f° (gerundete Seiten?)" % f(w))
for call, n in (("istrechtwinklig(1,10^6,10^6)", 10 ** 6), ("istrechtwinklig(1,10^10,10^10)", 10 ** 10)):
    w = largest_angle(1, n, n)
    assert 0 < 90 - w < mpf("0.00005")
    s(call, "edge: Nadeldreieck, Abweichung von 90° unter 0.0001°",
      "Nein: nur fast rechtwinkelig, größter Winkel γ weicht um weniger als 0.0001° von 90° ab (a²+b²≠c²)")
assert abs(mpf("1.4142135623731") ** 2 - 2) < mpf(10) ** -13
s("istrechtwinklig(1,1,1.4142135623731)", "edge: √2 als 14-stellige Dezimalzahl",
  "Ja: rechtwinkelig, Hypotenuse c (a²+b²=c²)")
s("istrechtwinklig(3*10^7,5*10^7,4*10^7)", "edge: große Seiten, Hypotenuse b",
  "Ja: rechtwinkelig, Hypotenuse b (a²+c²=b²)")
s("istrechtwinklig(sqrt(3),sqrt(5),sqrt(8))", "edge: exakte Wurzeln 3 + 5 = 8",
  "Ja: rechtwinkelig, Hypotenuse c (a²+b²=c²)")
add("istrechtwinklig", "istrechtwinklig(1,2,3)", "error: entartet a+b=c",
    [{"startswith": "Fehler: Dreieck ist entartet"}])
add("istrechtwinklig", "istrechtwinklig(1,2,5)", "error: kein Dreieck", FEHLER)
add("istrechtwinklig", "istrechtwinklig(0,4,5)", "error: Seite 0", FEHLER)
add("istrechtwinklig", "istrechtwinklig(3,4,x)", "error: x ist hier nicht möglich", FEHLER)

# =========================================================================== gleichsdreieck
L_GS = ["Seite a", "Höhe h", "Fläche A", "Umfang u"]


def gs_vals(a):
    a = mpf(a)
    return [a, a / 2 * sqrt(3), a ** 2 / 4 * sqrt(3), 3 * a]


def gs(call, source, vals, tol=REL, extra=()):
    add("gleichsdreieck", call, source, [num(l, v, tol) for l, v in zip(L_GS, vals)] + list(extra))


v = gs_vals(6)
assert abs(v[2] - heron(6, 6, 6)) < mpf(10) ** -25                       # A = a·h/2 = Heron
gs("gleichsdreieck(6,x,x)", "Lehrbuch: Gleichseitiges Dreieck", v,
   extra=[eq("Höhe h", "3*sqrt(3)"), eq("Fläche A", "9*sqrt(3)")])
gs("gleichsdreieck(1,x,x)", "Lehrbuch: Gleichseitiges Dreieck", gs_vals(1))
gs("gleichsdreieck(2.4,x,x)", "Lehrbuch: Gleichseitiges Dreieck, Dezimalzahl", gs_vals("2.4"))
v = gs_vals(2 * mpf(5) / sqrt(3))
assert abs(v[1] - 5) < mpf(10) ** -25 and abs(v[0] - mpf("5.773502691896257")) < 1e-14
gs("gleichsdreieck(x,5,x)", "Lehrbuch: Gleichseitiges Dreieck aus der Höhe", v)
gs("gleichsdreieck(x,x,9*sqrt(3))", "Lehrbuch: Gleichseitiges Dreieck aus der Fläche", gs_vals(6),
   extra=[eq("Seite a", "6")])
gs("gleichsdreieck(x,x,10)", "Lehrbuch: Gleichseitiges Dreieck aus der Fläche A = 10", gs_vals(sqrt(4 * mpf(10) / sqrt(3))))
add("gleichsdreieck", "gleichsdreieck(x,x,x)", "error: nichts gegeben", FEHLER)
add("gleichsdreieck", "gleichsdreieck(6,5,x)", "error: zwei Größen gegeben", FEHLER)
add("gleichsdreieck", "gleichsdreieck(0,x,x)", "error: Seite 0", FEHLER)
add("gleichsdreieck", "gleichsdreieck(x,x,-4)", "error: negative Fläche", FEHLER)

# =========================================================================== quadrat
L_Q = ["Seite a", "Fläche A", "Umfang u", "Diagonale"]


def q_vals(a):
    a = mpf(a)
    return [a, a ** 2, 4 * a, sqrt(a ** 2 + a ** 2)]


def qd(call, source, vals, tol=REL, extra=()):
    add("quadrat", call, source, [num(l, v, tol) for l, v in zip(L_Q, vals)] + list(extra))


qd("quadrat(5,x,x)", "Lehrbuch: Quadrat", q_vals(5), extra=[eq("Diagonale", "5*sqrt(2)")])
qd("quadrat(2.5,x,x)", "Lehrbuch: Quadrat, Dezimalseite", q_vals("2.5"))
v = q_vals(sqrt(50))
assert abs(v[0] - mpf("7.0710678118654755")) < 1e-14
qd("quadrat(x,50,x)", "Lehrbuch: Quadrat: Seite aus der Fläche", v,
   extra=[eq("Seite a", "5*sqrt(2)"), eq("Diagonale", "10")])
qd("quadrat(x,x,20)", "Lehrbuch: Quadrat: Seite aus dem Umfang", q_vals(5))
add("quadrat", "quadrat(x,x,x)", "error: nichts gegeben", FEHLER)
add("quadrat", "quadrat(5,25,x)", "error: zwei Größen gegeben", FEHLER)
add("quadrat", "quadrat(x,-9,x)", "error: negative Fläche", FEHLER)
add("quadrat", "quadrat(0,x,x)", "error: Seite 0", FEHLER)

# =========================================================================== rechteck
L_R = ["Seite a", "Seite b", "Fläche A", "Umfang u", "Diagonale"]


def r_vals(a, b):
    a, b = mpf(a), mpf(b)
    return [a, b, a * b, 2 * a + 2 * b, sqrt(a ** 2 + b ** 2)]


def re_(call, source, vals, tol=REL, extra=()):
    add("rechteck", call, source, [num(l, v, tol) for l, v in zip(L_R, vals)] + list(extra))


v = r_vals(8, 3)
assert [f(v[2]), f(v[3])] == [24.0, 22.0]
re_("rechteck(8,3,x,x)", "Lehrbuch: Rechteck", v, extra=[eq("Diagonale", "sqrt(73)")])
re_("rechteck(4.2,1.5,x,x)", "Lehrbuch: Rechteck, Dezimalseiten", r_vals("4.2", "1.5"))
re_("rechteck(8,x,24,x)", "Lehrbuch: Rechteck: b aus a und A", v)
re_("rechteck(8,x,x,22)", "Lehrbuch: Rechteck: b aus a und u", v)
re_("rechteck(x,3,24,x)", "Lehrbuch: Rechteck: a aus b und A", v)
re_("rechteck(x,3,x,22)", "Lehrbuch: Rechteck: a aus b und u", v)
re_("rechteck(x,x,24,22)", "Lehrbuch: Rechteck: a, b aus A und u (quadratische Gleichung)", v)
re_("rechteck(x,x,25,20)", "edge: A und u eines Quadrats (Doppellösung)", r_vals(5, 5))
# a, b from A = 10, u = 14: roots of t^2 - 7 t + 10 -> 5 and 2; irrational case A = 10, u = 13
half = mpf(13) / 4
v = r_vals(half + sqrt(half ** 2 - 10), half - sqrt(half ** 2 - 10))
assert abs(v[2] - 10) < mpf(10) ** -25 and abs(v[3] - 13) < mpf(10) ** -25 and v[0] >= v[1]
re_("rechteck(x,x,10,13)", "edge: A und u mit irrationalen Seiten", v)
add("rechteck", "rechteck(x,x,30,20)", "error: u zu klein für A (u² < 16·A)", FEHLER)
add("rechteck", "rechteck(8,x,x,16)", "error: u = 2·a", FEHLER)
add("rechteck", "rechteck(8,3,24,x)", "error: drei Größen gegeben", FEHLER)
add("rechteck", "rechteck(x,x,x,22)", "error: nur eine Größe gegeben", FEHLER)
add("rechteck", "rechteck(0,3,x,x)", "error: Seite 0", FEHLER)

# =========================================================================== raute
L_RA = ["Fläche A", "Seite a", "Umfang u", "Höhe ha"]


def ra_vals(e, f_):
    e, f_ = mpf(e), mpf(f_)
    a = sqrt((e / 2) ** 2 + (f_ / 2) ** 2)                              # Pythagoras in a quarter of the rhombus
    area = e * f_ / 2
    return [area, a, 4 * a, area / a]


def ra(call, source, vals, tol=REL, extra=()):
    add("raute", call, source, [num(l, v, tol) for l, v in zip(L_RA, vals)] + list(extra))


v = ra_vals(8, 6)
assert [f(z) for z in v] == [24.0, 5.0, 20.0, 4.8]
ra("raute(8,6)", "Lehrbuch: Raute: A = e·f/2 = a·ha", v, extra=[eq("Höhe ha", "24/5")])
ra("raute(10,24)", "Lehrbuch: Raute (a = 13)", ra_vals(10, 24), extra=[eq("Höhe ha", "120/13")])
ra("raute(3.5,2)", "Lehrbuch: Raute, Dezimalzahlen", ra_vals("3.5", 2))
ra("raute(2,2)", "edge: Quadrat als Raute (exakte Wurzel)", ra_vals(2, 2), extra=[eq("Seite a", "sqrt(2)")])
add("raute", "raute(0,6)", "error: Diagonale 0", FEHLER)
add("raute", "raute(8,-6)", "error: negative Diagonale", FEHLER)
add("raute", "raute(x,6)", "error: x ist hier nicht möglich", FEHLER)

# =========================================================================== parallelogramm
L_P = ["Fläche A", "Umfang u", "Höhe hb"]


def pa(call, source, a, b, ha, tol=REL, extra=()):
    a, b, ha = mpf(a), mpf(b), mpf(ha)
    vals = [a * ha, 2 * a + 2 * b, a * ha / b]
    add("parallelogramm", call, source, [num(l, v, tol) for l, v in zip(L_P, vals)] + list(extra))


pa("parallelogramm(7,5,3)", "Lehrbuch: Parallelogramm", 7, 5, 3, extra=[eq("Höhe hb", "21/5")])
pa("parallelogramm(4.2,3,1.5)", "Lehrbuch: Parallelogramm, Dezimalzahlen", "4.2", 3, "1.5")
pa("parallelogramm(7,5,5)", "edge: ha = b (Rechteck)", 7, 5, 5)
pa("parallelogramm(5,5,4.8)", "Lehrbuch: Raute als Parallelogramm: A = a·ha", 5, 5, "4.8")
add("parallelogramm", "parallelogramm(7,5,6)", "error: ha größer als b", FEHLER)
add("parallelogramm", "parallelogramm(0,5,3)", "error: Seite 0", FEHLER)
add("parallelogramm", "parallelogramm(7,5,0)", "error: Höhe 0", FEHLER)
add("parallelogramm", "parallelogramm(7,x,3)", "error: x ist hier nicht möglich", FEHLER)

# =========================================================================== trapez
L_T = ["Seite a", "Seite c", "Höhe h", "Fläche A", "Mittellinie m"]


def tz_vals(a, c, h):
    a, c, h = mpf(a), mpf(c), mpf(h)
    return [a, c, h, (a + c) * h / 2, (a + c) / 2]


def tz(call, source, vals, tol=REL, extra=()):
    add("trapez", call, source, [num(l, v, tol) for l, v in zip(L_T, vals)] + list(extra))


v = tz_vals(10, 6, 4)
assert f(v[3]) == 32.0
tz("trapez(10,6,4,x)", "Lehrbuch: Trapez", v)
v2 = tz_vals("7.5", "3.5", "2.4")
assert abs(v2[3] - mpf("13.2")) < mpf(10) ** -25
tz("trapez(7.5,3.5,2.4,x)", "Lehrbuch: Trapez, Dezimalzahlen", v2)
v3 = tz_vals(7, 4, 6)
assert f(v3[3]) == 33.0
tz("trapez(7,4,x,33)", "Lehrbuch: Trapez: Höhe aus der Fläche", v3)
tz("trapez(x,6,4,32)", "Lehrbuch: Trapez: a aus c, h, A", v)
tz("trapez(10,x,4,32)", "Lehrbuch: Trapez: c aus a, h, A", v)
add("trapez", "trapez(10,6,4,32)", "error: kein x", FEHLER)
add("trapez", "trapez(x,6,4,10)", "error: a würde negativ", FEHLER)
add("trapez", "trapez(10,x,4,20)", "error: c würde 0", FEHLER)
add("trapez", "trapez(10,6,0,x)", "error: Höhe 0", FEHLER)
add("trapez", "trapez(x,6,0,32)", "error: Höhe 0 (Division durch 0)", FEHLER)
add("trapez", "trapez(10,6,4,x)|x=5", "error: x hat einen Wert", FEHLER)

# =========================================================================== deltoid
L_D = ["Diagonale e", "Diagonale f", "Fläche A"]


def de(call, source, e, f_, tol=REL, extra=()):
    e, f_ = mpf(e), mpf(f_)
    add("deltoid", call, source, [num(l, v, tol) for l, v in zip(L_D, (e, f_, e * f_ / 2))] + list(extra))


de("deltoid(14,24,x)", "Lehrbuch: Deltoid", 14, 24, ABS)
de("deltoid(x,24,168)", "Lehrbuch: Deltoid: e gesucht", 14, 24, ABS)
de("deltoid(14,x,168)", "Lehrbuch: Deltoid: f gesucht", 14, 24, ABS)
de("deltoid(8,6,x)", "Lehrbuch: Raute: A = e·f/2", 8, 6, ABS)
de("deltoid(3.5,x,4.2)", "Lehrbuch: Deltoid, Dezimalzahlen", "3.5", mpf("4.2") * 2 / mpf("3.5"))
add("deltoid", "deltoid(14,24,168)", "error: kein x", FEHLER)
add("deltoid", "deltoid(x,0,168)", "error: Diagonale 0 (Division durch 0)", FEHLER)
add("deltoid", "deltoid(-14,24,x)", "error: negative Diagonale", FEHLER)

# =========================================================================== kreis
L_K = ["Radius r", "Durchmesser d", "Fläche A", "Umfang u"]


def k_vals(r):
    r = mpf(r)
    d = 2 * r
    return [r, d, pi * d ** 2 / 4, pi * d]                              # A = π·d²/4, u = π·d


def kr(call, source, vals, tol=REL, extra=()):
    add("kreis", call, source, [num(l, v, tol) for l, v in zip(L_K, vals)] + list(extra))


v = k_vals(3)
assert abs(v[2] - mpf("28.274333882308138")) < 1e-13
kr("kreis(3,x,x)", "Lehrbuch: Kreis", v, extra=[eq("Fläche A", "9*pi"), eq("Umfang u", "6*pi")])
kr("kreis(2.5,x,x)", "Lehrbuch: Kreis, Dezimalradius", k_vals("2.5"))
kr("kreis(5,x,x)", "Lehrbuch: Kreis mit d = 10", k_vals(5), extra=[eq("Fläche A", "25*pi")])
v = k_vals(sqrt(50 / pi))
assert abs(v[0] - mpf("3.989422804014327")) < 1e-14
kr("kreis(x,50,x)", "Lehrbuch: Kreis: Radius aus der Fläche", v)
v = k_vals(20 / (2 * pi))
assert abs(v[0] - mpf("3.1830988618379066")) < 1e-14
kr("kreis(x,x,20)", "Lehrbuch: Kreis: Radius aus dem Umfang", v, extra=[eq("Radius r", "10/pi")])
add("kreis", "kreis(x,x,x)", "error: nichts gegeben", FEHLER)
add("kreis", "kreis(5,x,10)", "error: zwei Größen gegeben", FEHLER)
add("kreis", "kreis(-5,x,x)", "error: negativer Radius", FEHLER)
add("kreis", "kreis(x,-50,x)", "error: negative Fläche", FEHLER)
add("kreis", "kreis(5,x,x)|x=2", "error: x hat einen Wert", FEHLER)

# =========================================================================== kreissektor
L_S = ["Radius r", "Winkel α (°)", "Bogen b", "Fläche A"]


def s_vals(r, al):
    r, al = mpf(r), mpf(al)
    b = pi * r * al / 180
    area = pi * r ** 2 * al / 360
    assert abs(area - b * r / 2) < mpf(10) ** -25 * area                  # A = b·r/2
    return [r, al, b, area]


def se(call, source, vals, tol=REL, extra=()):
    add("kreissektor", call, source, [num(l, v, tol) for l, v in zip(L_S, vals)] + list(extra))


v = s_vals(6, 60)
se("kreissektor(6,60,x,x)", "Lehrbuch: Kreisbogen und Kreissektor", v,
   extra=[eq("Bogen b", "2*pi"), eq("Fläche A", "6*pi")])
se("kreissektor(2.5,135,x,x)", "Lehrbuch: Kreisbogen und Kreissektor", s_vals("2.5", 135))
v4 = s_vals(4, 360)
assert abs(v4[2] - 2 * pi * 4) < mpf(10) ** -25 and abs(v4[3] - pi * 16) < mpf(10) ** -25   # full circle
se("kreissektor(4,360,x,x)", "Lehrbuch: Kreissektor mit α = 360° = ganzer Kreis", v4)
se("kreissektor(10,22.5,x,x)", "Lehrbuch: Kreisbogen und Kreissektor", s_vals(10, "22.5"))
v5 = s_vals(4, 180 * mpf(5) / (pi * 4))
assert abs(v5[1] - mpf("71.6197243913529")) < 1e-12 and abs(v5[3] - 10) < mpf(10) ** -25
se("kreissektor(4,x,5,x)", "Lehrbuch: Kreissektor: Winkel aus Bogen und Radius", v5, extra=[eq("Fläche A", "10")])
v6 = s_vals(sqrt(360 * mpf(20) / (pi * 72)), 72)
assert abs(v6[0] - mpf("5.641895835477563")) < 1e-14 and abs(v6[2] - mpf("7.089815403622064")) < 1e-14
se("kreissektor(x,72,x,20)", "Lehrbuch: Kreissektor: Radius aus Fläche und Winkel", v6)
se("kreissektor(6,x,x,6*pi)", "Lehrbuch: Kreissektor: Winkel und Bogen aus r und A", v,
   extra=[eq("Winkel α (°)", "60")])
se("kreissektor(x,60,2*pi,x)", "Lehrbuch: Kreissektor: Radius aus Winkel und Bogen", v,
   extra=[eq("Radius r", "6")])
se("kreissektor(x,x,5,10)", "Lehrbuch: Kreissektor: r und α aus b und A", v5)
v7 = s_vals(1, 60)
assert abs(v7[2] - mpf("1.0471975511965976")) < 1e-15
se("kreissektor(1,60,x,x)", "Lehrbuch: Abbildung 1.1: Bogenlänge am Einheitskreis", v7,
   extra=[eq("Bogen b", "pi/3")])
add("kreissektor", "kreissektor(6,400,x,x)", "error: α > 360°", FEHLER)
# alpha typed with the degree sign in a Radian document arrives as a multiple of pi -> error;
# in an Approximate document 200*pi = 628.3 > 360 -> also an α error
add("kreissektor", "kreissektor(6,200*pi,x,x)", "error: α mit π (°-Zeichen im Bogenmaß-Dokument)",
    [{"startswith": "Fehler: α"}])
add("kreissektor", "kreissektor(1,x,10,x)", "error: Bogen länger als der Umfang", FEHLER)
add("kreissektor", "kreissektor(6,60,x,5)", "error: drei Größen gegeben", FEHLER)
add("kreissektor", "kreissektor(x,x,x,5)", "error: nur eine Größe gegeben", FEHLER)
add("kreissektor", "kreissektor(0,60,x,x)", "error: Radius 0", FEHLER)
add("kreissektor", "kreissektor(x,x,0,10)", "error: Bogen 0 (Division durch 0)", FEHLER)


def main(argv: list[str]) -> int:
    text = "[\n" + ",\n".join(" " + json.dumps(v, ensure_ascii=False) for v in VEC) + "\n]\n"
    if "--check" in argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        print("p03_ebene_figuren.json is up to date" if same else "p03_ebene_figuren.json DIFFERS from this script")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8")
    counts: dict[str, int] = {}
    for v in VEC:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    print(f"written: {OUT} ({len(VEC)} vectors)")
    print(", ".join(f"{k} {n}" for k, n in sorted(counts.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
