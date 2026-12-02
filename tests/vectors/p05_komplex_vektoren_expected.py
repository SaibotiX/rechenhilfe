#!/usr/bin/env python3
"""Expected values for package p05 (komplex-vektoren): complex numbers and vectors.

Every number in ``p05_komplex_vektoren.json`` is produced by this script from the usual textbook
formulas (component, polar and exponential form, de Moivre; vector arithmetic, dot and cross
product, angle, normal and unit vector) with plain Python / mpmath / fractions - never by calling
the emulator.

    python p05_komplex_vektoren_expected.py            # writes p05_komplex_vektoren.json next to it
    python p05_komplex_vektoren_expected.py --check    # only compares with the existing JSON file
"""
from __future__ import annotations

import json
import re
import sys
from fractions import Fraction as F
from pathlib import Path

from mpmath import mp, mpc, mpf

mp.dps = 40
HERE = Path(__file__).resolve().parent
OUT = HERE / "p05_komplex_vektoren.json"

REL = "rel 1e-10"
ABS = "abs 1e-10"

VECTORS: list[dict] = []
KZ = "Lehrbuch: Komplexe Zahlen"      # source text of the textbook cases for complex numbers
VEK = "Lehrbuch: Vektoren"            # source text of the textbook cases for vectors


# ----------------------------------------------------------------------------- helpers
def fl(x) -> float:
    """Full-precision float of an mpmath / Fraction / int value."""
    if isinstance(x, F):
        return x.numerator / x.denominator
    return float(x)


def num(x):
    """JSON number: integers stay integers, everything else a float."""
    if isinstance(x, bool):
        raise TypeError("bool is not a number")
    if isinstance(x, int):
        return x
    if isinstance(x, F) and x.denominator == 1:
        return int(x)
    f = fl(x)
    return int(f) if f == int(f) and abs(f) < 1e15 and isinstance(x, F) else f


def cnum(z) -> dict:
    z = mpc(z)
    return {"re": fl(z.real), "im": fl(z.imag)}


def tol_for(x) -> str:
    """Relative tolerance for non-zero values, absolute tolerance for an expected zero."""
    return ABS if abs(mpc(x)) == 0 else REL


def val(x, label=None):
    c = {"value": num(x), "tol": tol_for(fl(x) if not isinstance(x, int) else x)}
    if label is not None:
        c = {"label": label, **c}
    return c


def cval(z, label=None):
    z = mpc(z)
    c = {"value": cnum(z) if z.imag != 0 else fl(z.real), "tol": tol_for(z)}
    if label is not None:
        c = {"label": label, **c}
    return c


def lst(xs):
    """List check; one absolute tolerance scaled to the largest element (zeros may occur)."""
    xs = list(xs)
    big = max([abs(mpc(x)) for x in xs] + [mpf(1)])
    items = []
    for x in xs:
        z = mpc(x)
        items.append(cnum(z) if z.imag != 0 else num(x) if not isinstance(x, (mpf, mpc)) else fl(z.real))
    return {"list": items, "tol": f"abs {fl(big) * 1e-10:.3g}"}


def add(fn, call, source, *checks):
    VECTORS.append({"fn": fn, "call": call, "source": source, "checks": list(checks)})


def fehler():
    return {"startswith": "Fehler: "}


def ctext(x) -> str:
    """Number as it is typed on the entry line (fractions stay fractions)."""
    if isinstance(x, F):
        return str(x.numerator) if x.denominator == 1 else f"{x.numerator}/{x.denominator}"
    return str(x)


def calc_list(v) -> str:
    return "{" + ",".join(ctext(x) for x in v) + "}"


# ----------------------------------------------------------- complex numbers: formulas
def polar(a, b):
    """r = sqrt(a^2+b^2); phi = principal argument in (-180 deg, 180 deg] from tan(phi) = b/a
    with the quadrant taken from the signs of a and b (usual conversion rules)."""
    a, b = mpf(fl(a)) if not isinstance(a, mpf) else a, mpf(fl(b)) if not isinstance(b, mpf) else b
    r = mp.sqrt(a * a + b * b)
    if a > 0:
        phi = mp.atan(b / a)
    elif a < 0:
        phi = mp.atan(b / a) + (mp.pi if b >= 0 else -mp.pi)
    else:
        phi = mp.pi / 2 if b > 0 else -mp.pi / 2
    deg = phi * 180 / mp.pi
    deg360 = deg + 360 if deg < 0 else deg
    return r, deg, deg360, phi


def from_polar_deg(r, deg):
    """a = r*cos(phi), b = r*sin(phi)."""
    phi = mpf(fl(deg)) * mp.pi / 180 if not isinstance(deg, mpf) else deg * mp.pi / 180
    return mpc(mpf(fl(r)) * mp.cos(phi), mpf(fl(r)) * mp.sin(phi))


def from_polar_rad(r, phi):
    return mpc(mpf(fl(r)) * mp.cos(phi), mpf(fl(r)) * mp.sin(phi))


def snap(z, eps=mpf(10) ** -30):
    """Removes the 1e-40 noise of the 40-digit evaluation in components that are exactly 0."""
    z = mpc(z)
    re = mpf(0) if abs(z.real) < eps else z.real
    im = mpf(0) if abs(z.imag) < eps else z.imag
    return mpc(re, im)


def cmul(z, w):
    """(a+bi)(c+di) = (ac-bd) + (ad+bc)i with exact fractions."""
    return (z[0] * w[0] - z[1] * w[1], z[0] * w[1] + z[1] * w[0])


def cpow_exact(z, n):
    """z^n for a Gaussian rational z = (a, b) and an integer n, by repeated multiplication."""
    out = (F(1), F(0))
    for _ in range(abs(n)):
        out = cmul(out, z)
    if n < 0:
        d = out[0] ** 2 + out[1] ** 2
        out = (out[0] / d, -out[1] / d)
    return out


def roots(a, b, n):
    """All n-th roots of z = a+bi: r^(1/n) * (cos((phi+k*360)/n) + i sin(...)), k = 0..n-1 (de Moivre)."""
    r, deg, _, _ = polar(a, b)
    rho = mp.root(r, n)
    out = []
    for k in range(n):
        t = (deg + 360 * k) / n * mp.pi / 180
        out.append(snap(mpc(rho * mp.cos(t), rho * mp.sin(t))))
    return out


def kpolar_checks(a, b, exact_rad=None):
    r, deg, deg360, rad = polar(a, b)
    checks = [val(a if isinstance(a, (int, F)) else fl(a), "Realteil a"),
              val(b if isinstance(b, (int, F)) else fl(b), "Imaginärteil b"),
              val(r, "Betrag r"), val(deg, "Argument φ (°)"), val(deg360, "φ (0° bis 360°)"),
              val(rad, "Argument φ (rad)")]
    if exact_rad is not None:
        checks.append({"label": "Argument φ (rad)", "equals": exact_rad, "at": {}})
    return checks, (r, deg, deg360, rad)


# ============================================================================ kpolar
S3 = mp.sqrt(3)
for topic, call, a, b, exact in [
    (KZ, "kpolar(3+4*@i)", 3, 4, None),
    (KZ, "kpolar(-3+4*@i)", -3, 4, None),
    (KZ, "kpolar(-3-4*@i)", -3, -4, None),
    (KZ, "kpolar(3-4*@i)", 3, -4, None),
    (KZ, "kpolar(2*@i)", 0, 2, "pi/2"),
    (KZ, "kpolar(-5)", -5, 0, "pi"),
    (KZ, "kpolar(-3*@i)", 0, -3, "-pi/2"),
    (KZ, "kpolar(1+@i)", 1, 1, "pi/4"),
    (KZ, "kpolar(-1+sqrt(3)*@i)", -1, S3, "2*pi/3"),
    (KZ, "kpolar(5/2-6/5*@i)", F(5, 2), F(-6, 5), None),
]:
    checks, (r, deg, deg360, rad) = kpolar_checks(a, b, exact)
    add("kpolar", call, topic, *checks)

checks, _ = kpolar_checks(F(5, 2), F(-6, 5))
add("kpolar", "kpolar(2.5-1.2*@i)", "Lehrbuch: Komplexe Zahlen", *checks)
checks, _ = kpolar_checks(7, 0, "0")
add("kpolar", "kpolar(7)", "Lehrbuch: positive reelle Zahl, φ = 0", *checks)
add("kpolar", "kpolar(0)", "edge: z = 0 hat kein Argument", fehler())
add("kpolar", "kpolar(3+4*i)", "edge: Buchstabe i (Variable) statt der imaginären Einheit", fehler())

# arithmetic in component form, result split with kpolar
z1, z2 = (F(3), F(4)), (F(1), F(-2))
prod = cmul(z1, z2)
d = z2[0] ** 2 + z2[1] ** 2
quot = cmul(z1, (z2[0] / d, -z2[1] / d))
src = KZ
checks, _ = kpolar_checks(prod[0], prod[1])
add("kpolar", "kpolar((3+4*@i)*(1-2*@i))", src + " Produkt", *checks)
checks, _ = kpolar_checks(quot[0], quot[1])
add("kpolar", "kpolar((3+4*@i)/(1-2*@i))", src + " Quotient", *checks)

# multiplication / division in polar form: multiply the moduli, add the arguments
pr, pphi = F(2) * F(3), F(30) + F(45)
qr, qphi = F(2) / F(3), F(30) - F(45)
src = KZ
zp = from_polar_deg(pr, pphi)
add("kpolar", "kpolar(kausgrad(2,30)*kausgrad(3,45))", src + " Produkt",
    val(zp.real, "Realteil a"), val(zp.imag, "Imaginärteil b"), val(pr, "Betrag r"),
    val(pphi, "Argument φ (°)"), val(pphi, "φ (0° bis 360°)"), val(mpf(75) * mp.pi / 180, "Argument φ (rad)"),
    {"label": "Argument φ (rad)", "equals": "5*pi/12", "at": {}})
zq = from_polar_deg(qr, qphi)
add("kpolar", "kpolar(kausgrad(2,30)/kausgrad(3,45))", src + " Quotient",
    val(zq.real, "Realteil a"), val(zq.imag, "Imaginärteil b"), val(qr, "Betrag r"),
    val(qphi, "Argument φ (°)"), val(qphi + 360, "φ (0° bis 360°)"),
    val(mpf(-15) * mp.pi / 180, "Argument φ (rad)"))

# ========================================================================== kausgrad
for topic, r, deg, exact in [
    (KZ, 2, 30, "sqrt(3)+@i"),
    (KZ, 5, 180, "-5"),
    (KZ, 3, -90, "-3*@i"),
    (KZ, 2, 240, "-1-sqrt(3)*@i"),
    (KZ, 4, 135, "-2*sqrt(2)+2*sqrt(2)*@i"),
    (KZ, F(15, 2), F(3687, 100), None),
    (KZ, 6, 450, "6*@i"),
]:
    z = snap(from_polar_deg(r, deg))
    call = f"kausgrad({fl(r) if isinstance(r, F) else r},{fl(deg) if isinstance(deg, F) else deg})"
    checks = [cval(z)]
    if exact:
        checks.append({"equals": exact, "at": {}})
    add("kausgrad", call, topic, *checks)
add("kausgrad", "kausgrad(2,20)", "Lehrbuch: a = r·cos(φ), b = r·sin(φ), kein Standardwinkel (dezimal)",
    cval(from_polar_deg(2, 20)))
add("kausgrad", "kausgrad(5,-126.86989764584)", "Lehrbuch: Umkehrung von (−3−4i)",
    cval(from_polar_deg(5, mpf("-126.86989764584"))))
add("kausgrad", "kausgrad(0,50)", "edge: r = 0", {"value": 0, "tol": ABS})
add("kausgrad", "kausgrad(-1,30)", "edge: negativer Betrag", fehler())
add("kausgrad", "kausgrad(r,30)", "edge: r ist keine Zahl", fehler())

# =========================================================================== kausrad
for topic, call, r, phi, exact in [
    (KZ, "kausrad(2,pi/3)", 2, mp.pi / 3, "1+sqrt(3)*@i"),
    (KZ, "kausrad(4,3*pi/4)", 4, 3 * mp.pi / 4, "-2*sqrt(2)+2*sqrt(2)*@i"),
    (KZ, "kausrad(1,pi)", 1, mp.pi, "-1"),
]:
    z = snap(from_polar_rad(r, phi))
    add("kausrad", call, topic, cval(z), {"equals": exact, "at": {}})
add("kausrad", "kausrad(2,1)", "Lehrbuch: φ = 1 rad, kein Standardwinkel (dezimal)", cval(from_polar_rad(2, mpf(1))))
add("kausrad", "kausrad(2.5,0.4)", "Lehrbuch: dezimale Eingabe", cval(from_polar_rad(F(5, 2), mpf("0.4"))))
add("kausrad", "kausrad(3,-pi/2)", "Lehrbuch: negative imaginäre Achse", cval(snap(from_polar_rad(3, -mp.pi / 2))),
    {"equals": "-3*@i", "at": {}})
add("kausrad", "kausrad(2,7*pi/6)", "Lehrbuch: 3. Quadrant", cval(snap(from_polar_rad(2, 7 * mp.pi / 6))),
    {"equals": "-sqrt(3)-@i", "at": {}})
add("kausrad", "kausrad(-2,1)", "edge: negativer Betrag", fehler())
add("kausrad", "kausrad(2,t)", "edge: φ ist keine Zahl", fehler())

# =========================================================================== kpotenz
def kpotenz_checks(a, b, n):
    w = cpow_exact((F(a), F(b)), n)
    r, deg, deg360, _ = polar(w[0], w[1])
    return [cval(mpc(fl(w[0]), fl(w[1])), "Ergebnis z^n"), val(r, "Betrag r"), val(deg, "Argument φ (°)"),
            val(deg360, "φ (0° bis 360°)")], w


POWERS_OF_I = {n: cpow_exact((F(0), F(1)), n) for n in (2, 3, 4, 5, 10)}
src = KZ
for n in POWERS_OF_I:
    checks, _ = kpotenz_checks(0, 1, n)
    add("kpotenz", f"kpotenz(@i,{n})", src, *checks)

# power in polar form (de Moivre): modulus r^n, argument n·φ
src = KZ
add("kpotenz", "kpotenz(kausgrad(2,30),3)", src + " Potenz",
    cval(snap(from_polar_deg(8, 90)), "Ergebnis z^n"), val(8, "Betrag r"), val(90, "Argument φ (°)"),
    val(90, "φ (0° bis 360°)"))
for call, a, b, n, source in [
    ("kpotenz(1+@i,10)", 1, 1, 10, "Lehrbuch: Moivre: (√2; 45°)^10 = (32; 450°) = 32i"),
    ("kpotenz(3+4*@i,2)", 3, 4, 2, "Lehrbuch: (3+4i)² = −7+24i"),
    ("kpotenz(3+4*@i,-2)", 3, 4, -2, "Lehrbuch: negativer Exponent"),
    ("kpotenz(1-@i,3)", 1, -1, 3, "Lehrbuch: Argument im 3. Quadranten (−135° bzw. 225°)"),
    ("kpotenz(-2,3)", -2, 0, 3, "Lehrbuch: reelle Basis, φ = 180°"),
    ("kpotenz(2-3*@i,0)", 2, -3, 0, "edge: n = 0 ergibt 1"),
    ("kpotenz(2.5-1.2*@i,3)", F(5, 2), F(-6, 5), 3, "Lehrbuch: dezimale Eingabe"),
]:
    checks, _ = kpotenz_checks(a, b, n)
    add("kpotenz", call, source, *checks)
add("kpotenz", "kpotenz(0,2)", "edge: z = 0, Argument nicht definiert",
    {"label": "Ergebnis z^n", "value": 0, "tol": ABS}, {"label": "Betrag r", "value": 0, "tol": ABS},
    {"label": "Argument φ (°)", "string": "nicht definiert"})
add("kpotenz", "kpotenz(0,0)", "edge: 0^0", fehler())
add("kpotenz", "kpotenz(0,-1)", "edge: Division durch 0", fehler())
add("kpotenz", "kpotenz(2,0.5)", "edge: n nicht ganzzahlig", fehler())
add("kpotenz", "kpotenz(1+@i,k)", "edge: n ist keine Zahl", fehler())
add("kpotenz", "kpotenz(2+3*i,2)", "edge: Buchstabe i (Variable) statt der imaginären Einheit", fehler())

# ========================================================================== kwurzeln
for call, a, b, n, source, exact in [
    ("kwurzeln(-8,3)", -8, 0, 3, "Lehrbuch: Moivre: 3. Wurzeln von −8: 1+√3·i, −2, 1−√3·i",
     "{1+sqrt(3)*@i,-2,1-sqrt(3)*@i}"),
    ("kwurzeln(16,4)", 16, 0, 4, "Lehrbuch: Moivre: 4. Wurzeln von 16: 2, 2i, −2, −2i", "{2,2*@i,-2,-2*@i}"),
    ("kwurzeln(@i,2)", 0, 1, 2, "Lehrbuch: Moivre: Quadratwurzeln von i",
     "{sqrt(2)/2+sqrt(2)/2*@i,-sqrt(2)/2-sqrt(2)/2*@i}"),
    ("kwurzeln(-4,2)", -4, 0, 2, "Lehrbuch: Moivre: Quadratwurzeln von −4: ±2i", "{2*@i,-2*@i}"),
    ("kwurzeln(3+4*@i,2)", 3, 4, 2, "Lehrbuch: Moivre: Quadratwurzeln von 3+4i: ±(2+i)", None),
    ("kwurzeln(-3-4*@i,2)", -3, -4, 2, "Lehrbuch: Moivre: Argument im 3. Quadranten: 1−2i, −1+2i", None),
    ("kwurzeln(1,5)", 1, 0, 5, "Lehrbuch: Moivre: 5. Einheitswurzeln", None),
    ("kwurzeln(1+@i,3)", 1, 1, 3, "Lehrbuch: Moivre: 3. Wurzeln von 1+i", None),
    ("kwurzeln(1,12)", 1, 0, 12, "Lehrbuch: Moivre: 12. Einheitswurzeln (Vielfache von 30°)", None),
    ("kwurzeln(-8.,3)", -8, 0, 3, "Lehrbuch: Moivre: dezimale Eingabe", None),
    ("kwurzeln(2.5-1.2*@i,4)", F(5, 2), F(-6, 5), 4, "Lehrbuch: Moivre: dezimale Eingabe, n = 4", None),
    ("kwurzeln(1,7)", 1, 0, 7, "Lehrbuch: Moivre: 7. Einheitswurzeln (Winkel 360°/7, dezimal)", None),
    ("kwurzeln(-2,9)", -2, 0, 9, "Lehrbuch: Moivre: 9. Wurzeln von −2 (Winkel 20°, 60°, ...)", None),
]:
    checks = [lst(roots(a, b, n))]
    if exact:
        checks.append({"equals": exact, "at": {}})
    add("kwurzeln", call, source, *checks)
add("kwurzeln", "kwurzeln(2-11*@i,3)^3", "Probe: jede 3. Wurzel hoch 3 ergibt wieder z = 2−11i",
    lst([mpc(2, -11)] * 3))
add("kwurzeln", "kwurzeln(5-2*@i,1)", "edge: n = 1", lst([mpc(5, -2)]))
add("kwurzeln", "kwurzeln(0,3)", "edge: z = 0 (dreifache Wurzel 0)", {"list": [0, 0, 0], "tol": ABS})
add("kwurzeln", "kwurzeln(2,0)", "edge: n = 0", fehler())
add("kwurzeln", "kwurzeln(2,2.5)", "edge: n nicht ganzzahlig", fehler())
add("kwurzeln", "kwurzeln(2,-3)", "edge: n negativ", fehler())
add("kwurzeln", "kwurzeln(z,3)", "edge: z ist keine Zahl", fehler())
add("kwurzeln", "kwurzeln(8,n)", "edge: n ist keine Zahl", fehler())


# ---------------------------------------------------------- vectors: formulas
def sub(q, p):
    return [b - a for a, b in zip(p, q)]


def dot(a, b):
    return sum((x * y for x, y in zip(a, b)), F(0))


def norm(a):
    return mp.sqrt(mpf(fl(dot(a, a))))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def parallel(a, b):
    """a = k*b with k != 0 for non-zero vectors <=> all 2x2 minors vanish."""
    return all(a[i] * b[j] - a[j] * b[i] == 0 for i in range(len(a)) for j in range(i + 1, len(a)))


def angle_deg(a, b):
    """cos(phi) = a*b / (|a|*|b|); exact 0 / 90 / 180 for parallel and orthogonal vectors."""
    if dot(a, b) == 0:
        return mpf(90)
    if parallel(a, b):
        return mpf(0) if dot(a, b) > 0 else mpf(180)
    return mp.acos(mpf(fl(dot(a, b))) / mp.sqrt(mpf(fl(dot(a, a) * dot(b, b))))) * 180 / mp.pi


def V(*xs):
    return [F(str(x)) for x in xs]


def vtext(v) -> str:
    """Vector as typed: decimals as decimals (as a student would type them)."""
    return "{" + ",".join(str(fl(x)) if x.denominator != 1 else str(int(x)) for x in v) + "}"


def nlist(v):
    """Exact rational list -> list check."""
    vals = [num(x) if x.denominator == 1 else fl(x) for x in v]
    big = max([abs(fl(x)) for x in v] + [1.0])
    return {"list": vals, "tol": f"abs {big * 1e-10:.3g}"}


# ========================================================================== vektorpq
for topic, p, q in [(VEK, V(1, 2), V(4, 6)), (VEK, V(1, -2, 3), V(4, 0, -1)),
                  (VEK, V(2, 0, -1, 5), V(-1, 3, 3, 5)), (VEK, V("1.5", -2), V("-0.5", "3.25"))]:
    pq = sub(q, p)
    src = topic
    add("vektorpq", f"vektorpq({vtext(p)},{vtext(q)})", src, nlist(pq))
    add("abstand", f"abstand({vtext(p)},{vtext(q)})", src, val(norm(pq)))
for topic, a, b in [(VEK, V(1, 2), V(3, -5)), (VEK, V(1, -2, 3), V(4, 0, -1)),
                  (VEK, V(1, 2, 3, 4), V("0.5", -1, 2, -4))]:
    plus, minus = [x + y for x, y in zip(a, b)], sub(a, b)
    src = topic
    add("vektorpq", f"vektorpq({vtext(b)},{vtext(a)})", src + ": a − b", nlist(minus))
    add("mittelpunkt", f"2*mittelpunkt({vtext(a)},{vtext(b)})", src + ": a + b = 2·Mittelpunkt", nlist(plus))
add("vektorpq", "vektorpq([1,-2,3],[4;0;-1])", "Lehrbuch: Zeilen- und Spaltenmatrix als Eingabe",
    nlist(sub(V(4, 0, -1), V(1, -2, 3))))
add("vektorpq", "vektorpq({a,b},{c,d})", "Lehrbuch: PQ = (q1−p1, q2−p2) symbolisch",
    {"equals": "{c-a,d-b}", "at": {"a": 1.3, "b": 0.7, "c": 2.1, "d": -0.4}})
add("vektorpq", "vektorpq({1,2},{1,2,3})", "edge: verschiedene Dimension", fehler())
add("vektorpq", "vektorpq(5,{1,2})", "edge: Zahl statt Punkt", fehler())
add("vektorpq", "vektorpq({1,2},[1,2;3,4])", "edge: 2×2-Matrix ist kein Punkt", fehler())

# =========================================================================== abstand
add("abstand", "abstand({1,2},{1,2})", "edge: gleicher Punkt, Abstand 0", {"value": 0, "tol": ABS})
add("abstand", "abstand([1;-2;3],[4,0,-1])", "Lehrbuch: Matrix-Eingabe", val(norm(sub(V(4, 0, -1), V(1, -2, 3)))),
    {"equals": "sqrt(29)", "at": {}})
add("abstand", "abstand({1,2},{4,6,0})", "edge: verschiedene Dimension", fehler())
add("abstand", "abstand(3,7)", "edge: Zahlen statt Punkte", fehler())

# ======================================================================= mittelpunkt
for p, q, source in [(V(1, 2), V(4, 6), "Lehrbuch: M = (P+Q)/2"), (V(1, -2, 3), V(4, 0, -1), "Lehrbuch: M = (P+Q)/2 im Raum"),
                     (V("1.5", -2), V("-0.5", "3.25"), "Lehrbuch: M = (P+Q)/2 dezimal")]:
    m = [(x + y) / 2 for x, y in zip(p, q)]
    add("mittelpunkt", f"mittelpunkt({vtext(p)},{vtext(q)})", source, nlist(m))
add("mittelpunkt", "mittelpunkt([2;4],[6;-8])", "Lehrbuch: Spaltenmatrizen", nlist([F(4), F(-2)]))
add("mittelpunkt", "mittelpunkt({1,2},{4,6,7})", "edge: verschiedene Dimension", fehler())

# =========================================================================== vbetrag
for topic, a in [(VEK, V(3, 4)), (VEK, V(1, 2, 2)), (VEK, V(2, -3, 6)),
               (VEK, V(1, 1, 1, 1)), (VEK, V(1, 2, 3)), (VEK, V("-2.5", 6))]:
    add("vbetrag", f"vbetrag({vtext(a)})", topic, val(norm(a)))
add("vbetrag", "vbetrag([1;2;2])", "Lehrbuch: Spaltenmatrix", val(norm(V(1, 2, 2))))
add("vbetrag", "vbetrag([2,-3,6])", "Lehrbuch: Zeilenmatrix", val(norm(V(2, -3, 6))))
add("vbetrag", "vbetrag({a,b})", "Lehrbuch: |a| = √(a1²+a2²) symbolisch",
    {"equals": "sqrt(a^2+b^2)", "at": {"a": 1.3, "b": 0.7}})
add("vbetrag", "vbetrag({0,0,0})", "edge: Nullvektor hat Betrag 0", {"value": 0, "tol": ABS})
add("vbetrag", "vbetrag([1,2;3,4])", "edge: 2×2-Matrix ist kein Vektor", fehler())
add("vbetrag", "vbetrag(5)", "edge: Zahl statt Vektor", fehler())

# ===================================================================== skalarprodukt
for topic, a, b in [(VEK, V(1, 2), V(3, 4)), (VEK, V(1, 2, 3), V(4, -5, 6)),
                  (VEK, V(1, 0, -2, 3), V(2, 5, 1, -1)), (VEK, V("1.5", "-2.5"), V(4, "0.8"))]:
    add("skalarprodukt", f"skalarprodukt({vtext(a)},{vtext(b)})", topic, val(dot(a, b)))
add("skalarprodukt", "skalarprodukt([1;2;3],[4;-5;6])", "Lehrbuch: Spaltenmatrizen", val(dot(V(1, 2, 3), V(4, -5, 6))))
add("skalarprodukt", "skalarprodukt({a,b},{c,d})", "Lehrbuch: a·b = a1·b1 + a2·b2 symbolisch",
    {"equals": "a*c+b*d", "at": {"a": 1.3, "b": 0.7, "c": 2.1, "d": -0.4}})
add("skalarprodukt", "skalarprodukt({1,2},{1,2,3})", "edge: verschiedene Dimension", fehler())
add("skalarprodukt", "skalarprodukt({1,2},3)", "edge: Zahl statt Vektor", fehler())

# ====================================================================== normalvektor
A34 = V(3, 4)
for topic, a, k, call in [(VEK, A34, 1, "normalvektor({3,4})"), (VEK, A34, -1, "-1*normalvektor({3,4})"),
                        (VEK, A34, 2, "2*normalvektor({3,4})"), (VEK, V(-2, 5), 1, "normalvektor({-2,5})"),
                        (VEK, V(0, -3), 1, "normalvektor({0,-3})")]:
    n = [k * -a[1], k * a[0]]
    add("normalvektor", call, topic, nlist(n))
add("normalvektor", "skalarprodukt({3,4},normalvektor({3,4}))", VEK + ": a·n = 0", {"value": 0, "tol": ABS})
add("normalvektor", "normalvektor([1.5;-2])", "Lehrbuch: Spaltenmatrix, dezimal", nlist([F(2), F(3, 2)]))
add("normalvektor", "normalvektor({a,b})", "Lehrbuch: n = (−a2, a1) symbolisch",
    {"equals": "{-b,a}", "at": {"a": 1.3, "b": 0.7}})
add("normalvektor", "normalvektor({1,2,3})", "edge: nur in der Ebene definiert", fehler())
add("normalvektor", "normalvektor({0,0})", "edge: Nullvektor", fehler())

# ==================================================================== einheitsvektor
for topic, a in [(VEK, V(3, 4)), (VEK, V(1, 2, 2)), (VEK, V(2, -3, 6)),
               (VEK, V(1, 1)), (VEK, V(1, -2, 3))]:
    a0 = [mpf(fl(x)) / norm(a) for x in a]
    src = topic
    add("einheitsvektor", f"einheitsvektor({vtext(a)})", src, {"list": [fl(x) for x in a0], "tol": "abs 1e-10"})
add("einheitsvektor", "vbetrag(einheitsvektor({1,-2,3}))", VEK + ": |a0| = 1",
    {"value": 1, "tol": REL})
add("einheitsvektor", "einheitsvektor([0,-2.5])", "Lehrbuch: Zeilenmatrix, dezimal", {"list": [0, -1], "tol": "abs 1e-10"})
add("einheitsvektor", "einheitsvektor({0,0,0})", "edge: Nullvektor", fehler())
add("einheitsvektor", "einheitsvektor(4)", "edge: Zahl statt Vektor", fehler())
add("einheitsvektor", "einheitsvektor({a,b})", "Lehrbuch: a0 = a/|a| symbolisch",
    {"equals": "{a/sqrt(a^2+b^2),b/sqrt(a^2+b^2)}", "at": {"a": 1.3, "b": 0.7}})

# ====================================================================== kreuzprodukt
for topic, a, b in [(VEK, V(1, 2, 3), V(4, 5, 6)), (VEK, V(1, 0, 0), V(0, 1, 0)),
                  (VEK, V(2, -1, 3), V(0, 4, -2)), (VEK, V(2, -4, 6), V(-1, 2, -3)),
                  (VEK, V("1.5", 2, "-0.5"), V(4, "-2.5", 1))]:
    ab, ba = cross(a, b), cross(b, a)
    src = topic
    add("kreuzprodukt", f"kreuzprodukt({vtext(a)},{vtext(b)})", src, nlist(ab))
    add("kreuzprodukt", f"kreuzprodukt({vtext(b)},{vtext(a)})", src + ": b×a = −(a×b)", nlist(ba))
    add("kreuzprodukt", f"vbetrag(kreuzprodukt({vtext(a)},{vtext(b)}))", src + ": |a×b|", val(norm(ab)))
add("kreuzprodukt", "skalarprodukt({2,-1,3},kreuzprodukt({2,-1,3},{0,4,-2}))",
    "Lehrbuch: a×b steht normal auf a", {"value": 0, "tol": ABS})
add("kreuzprodukt", "kreuzprodukt([1;2;3],[4,5,6])", "Lehrbuch: Matrix-Eingabe", nlist(cross(V(1, 2, 3), V(4, 5, 6))))
add("kreuzprodukt", "kreuzprodukt({a,b,c},{d,e,f})", "Lehrbuch: Formel des Vektorprodukts symbolisch",
    {"equals": "{b*f-c*e,c*d-a*f,a*e-b*d}",
     "at": {"a": 1.3, "b": 0.7, "c": -0.9, "d": 2.1, "e": -0.4, "f": 1.7}})
add("kreuzprodukt", "kreuzprodukt({1,2},{3,4})", "edge: nur für 3 Komponenten", fehler())
add("kreuzprodukt", "kreuzprodukt({1,2,3},{4,5})", "edge: verschiedene Dimension", fehler())

# ===================================================================== istorthogonal
for topic, a, b in [(VEK, V(2, 3), V(-3, 2)), (VEK, V(1, 2, 3), V(4, 5, 6)),
                  (VEK, V(1, 2, -1), V(3, -1, 1)), (VEK, V(2, 1), V(1, 2))]:
    orth = dot(a, b) == 0
    src = topic
    add("istorthogonal", f"istorthogonal({vtext(a)},{vtext(b)})", src, {"bool": orth})
    add("skalarprodukt", f"skalarprodukt({vtext(a)},{vtext(b)})", src, val(dot(a, b)))
add("istorthogonal", "istorthogonal({sqrt(2),1},{1,-sqrt(2)})", "Lehrbuch: a·b = √2 − √2 = 0", {"bool": True})
add("istorthogonal", "istorthogonal({0.6,0.8},{-0.8,0.6})", "Lehrbuch: dezimale Eingabe", {"bool": True})
add("istorthogonal", "istorthogonal([1;2;-1],[3,-1,1])", "Lehrbuch: Matrix-Eingabe", {"bool": True})
add("istorthogonal", "istorthogonal({0,0},{1,2})", "edge: Nullvektor (Kriterium gilt nur für |a|, |b| ≠ 0)", fehler())
add("istorthogonal", "istorthogonal({1,2},{1,2,3})", "edge: verschiedene Dimension", fehler())
add("istorthogonal", "istorthogonal({a,1},{1,2})", "edge: Komponente ist keine Zahl", fehler())

# ======================================================================= istparallel
for topic, a, b, k in [(VEK, V(2, -4, 6), V(-1, 2, -3), F(-2)), (VEK, V(1, 2), V(2, 5), None),
                     (VEK, V(3, 6), V(2, 4), F(3, 2)), (VEK, V(1, 2, 3), V(2, 4, 5), None),
                     (VEK, V(0, 3, 0), V(0, -2, 0), F(-3, 2))]:
    par = parallel(a, b)
    if k is not None:
        assert par and all(x == k * y for x, y in zip(a, b))
    else:
        assert not par
    add("istparallel", f"istparallel({vtext(a)},{vtext(b)})", topic, {"bool": par})
add("istparallel", "istparallel({1,2,3,4},{-2.5,-5,-7.5,-10})", "Lehrbuch: a = k·b mit k = −0.4 im R^4", {"bool": True})
add("istparallel", "istparallel({1,2,3,4},{2,4,6,9})", "Lehrbuch: letzte Komponente passt nicht", {"bool": False})
add("istparallel", "istparallel([0.1,0.2],[0.3;0.6])", "Lehrbuch: dezimal, Matrix-Eingabe", {"bool": True})
add("istparallel", "istparallel({0,0},{1,1})", "edge: Nullvektor (Kriterium gilt nur für |a|, |b| ≠ 0)", fehler())
add("istparallel", "istparallel({1,2},{1,2,3})", "edge: verschiedene Dimension", fehler())
add("istparallel", "istparallel({a,1},{1,2})", "edge: Komponente ist keine Zahl", fehler())

# =========================================================================== vwinkel
ANGLES = [(VEK, V(1, 0), V(1, 1)), (VEK, V(1, 2, 2), V(3, 4, 0)), (VEK, V(3, 4), V(-4, 3)),
          (VEK, V(1, 2), V(-2, -4)), (VEK, V(1, 2, 3), V(4, -5, 6)),
          (VEK, V(2, -1, 2), V(-1, 1, 0)), (VEK, V(1, 2), V(3, 6))]
for topic, a, b in ANGLES:
    phi = angle_deg(a, b)
    src = topic
    add("vwinkel", f"vwinkel({vtext(a)},{vtext(b)})", src, val(phi))
src42 = VEK
add("vwinkel", "vwinkel({0,0},{1,2})", src42, fehler())
add("vwinkel", "vwinkel({0.1,0.2},{0.3,0.6})", "Lehrbuch: parallele Dezimalvektoren, φ = 0", {"value": 0, "tol": ABS})
add("vwinkel", "vwinkel([1;2;3],[4,-5,6])", "Lehrbuch: Matrix-Eingabe", val(angle_deg(V(1, 2, 3), V(4, -5, 6))))
add("vwinkel", "vwinkel({1,2},{1,2,3})", "edge: verschiedene Dimension", fehler())
add("vwinkel", "vwinkel({a,b},{1,2})", "edge: Komponenten sind keine Zahlen", fehler())


# ========================================================================== vektoren
def vektoren_checks(a, b):
    checks = [val(norm(a), "Betrag |a|"), val(norm(b), "Betrag |b|"), val(dot(a, b), "Skalarprodukt"),
              val(angle_deg(a, b), "Winkel φ (°)"), {"label": "orthogonal?", "bool": dot(a, b) == 0},
              {"label": "parallel?", "bool": parallel(a, b)}]
    if len(a) == 3:
        checks.append(val(norm(cross(a, b)), "Parallelogramm A"))
    return checks


for topic, a, b in ANGLES:
    add("vektoren", f"vektoren({vtext(a)},{vtext(b)})", topic, *vektoren_checks(a, b))
for topic, a, b in [(VEK, V(1, 2, 3), V(4, 5, 6)), (VEK, V(2, -4, 6), V(-1, 2, -3)),
                  (VEK, V("1.5", 2, "-0.5"), V(4, "-2.5", 1))]:
    src = topic
    add("vektoren", f"vektoren({vtext(a)},{vtext(b)})", src, *vektoren_checks(a, b))
    add("vektoren", f"expr(vektoren({vtext(a)},{vtext(b)})[7,2])", src + ": Zeile Vektorprodukt (Text) als Liste gelesen",
        nlist(cross(a, b)))
add("vektoren", "vektoren({1,0,-2,3},{2,5,1,-1})", "Lehrbuch: R^4 (ohne Vektorprodukt)", *vektoren_checks(V(1, 0, -2, 3), V(2, 5, 1, -1)))
add("vektoren", "rowDim(vektoren({1,0,-2,3},{2,5,1,-1}))", "Lehrbuch: R^4, Tabelle hat 6 Zeilen (kein Vektorprodukt)",
    {"value": 6, "tol": "abs 0"})
add("vektoren", "vektoren([1;2;2],[3,4,0])", "Lehrbuch: Matrix-Eingabe", *vektoren_checks(V(1, 2, 2), V(3, 4, 0)))
add("vektoren", "vektoren({0,0},{1,2})", src42, fehler())
add("vektoren", "vektoren({1,2},{1,2,3})", "edge: verschiedene Dimension", fehler())
add("vektoren", "vektoren({a,1},{1,2})", "edge: Komponente ist keine Zahl", fehler())



# ======================================== regression: irrational / rounded input (also Approximate mode)
# Every vector runs in the Approximate document mode too, where sqrt(3) etc. arrive as 14-digit decimals
# and a mathematically zero minor or dot product comes out as ~1E-14. The criteria a×b = 0 and a·b = 0
# must therefore be decided with a relative tolerance; the exact truth is decided here with mpmath at
# 40 digits (zero below 10^-30·|a|·|b|), the functions use 10^-12·|a|·|b|.
def rv(*xs: str):
    """Vector given as calculator expressions -> (call text, mpmath values at 40 digits)."""
    env = {"sqrt": mp.sqrt, "mpf": mpf}
    vals = [mpf(eval(re.sub(r"\d+", r"mpf(\g<0>)", x).replace("^", "**"), env)) for x in xs]
    return "{" + ",".join(xs) + "}", vals


def r_dot(a, b):
    return mp.fsum(x * y for x, y in zip(a, b))


def r_norm(a):
    return mp.sqrt(r_dot(a, a))


def r_zero(x, a, b):
    return abs(x) <= mpf(10) ** -30 * r_norm(a) * r_norm(b)


def r_parallel(a, b):
    return all(r_zero(a[i] * b[j] - a[j] * b[i], a, b) for i in range(len(a)) for j in range(i + 1, len(a)))


def r_orth(a, b):
    return r_zero(r_dot(a, b), a, b)


def r_angle(a, b):
    if r_orth(a, b):
        return mpf(90)
    if r_parallel(a, b):
        return mpf(0) if r_dot(a, b) > 0 else mpf(180)
    return mp.acos(r_dot(a, b) / (r_norm(a) * r_norm(b))) * 180 / mp.pi


def r_val(x, label=None):
    c = {"value": 0 if x == 0 else fl(x), "tol": ABS if x == 0 else REL}
    return c if label is None else {"label": label, **c}


R_PAR = [  # (a, b, source): parallel or deliberately almost parallel
    (("1", "sqrt(3)"), ("sqrt(3)", "3"), "regression: k = √3, Minor im Modus Approximiert ≈ 1E-13"),
    (("sqrt(2)", "sqrt(6)"), ("1", "sqrt(3)"), "regression: k = √2 mit Wurzelkomponenten"),
    (("1", "sqrt(2)", "sqrt(3)"), ("sqrt(6)", "2*sqrt(3)", "3*sqrt(2)"), "regression: k = 1/√6 im R³"),
    (("1", "1/3", "2/7"), ("3", "1", "6/7"), "regression: Brüche, im Modus Approximiert gerundet"),
    (("10^(-8)", "sqrt(3)*10^(-8)"), ("sqrt(3)*10^8", "3*10^8"), "regression: Toleranz skaliert mit |a|·|b|"),
    (("1", "0"), ("1000000", "1"), "regression: fast parallel (φ ≈ 5.7E-5°) ist nicht parallel"),
    (("10^(-9)", "0"), ("0", "10^(-9)"), "regression: sehr kleine Vektoren, keine absolute Toleranz"),
]
R_ORTH = [  # (a, b, source): orthogonal or deliberately almost orthogonal
    (("1/3", "2/3", "2/3"), ("2", "-2", "1"), "regression: Einheitsvektor von (1,2,2) normal auf (2,-2,1)"),
    (("1/sqrt(3)", "1/sqrt(3)", "1/sqrt(3)"), ("1", "-2", "1"), "regression: a·b = 0 mit Wurzelkomponenten"),
    (("sqrt(5)", "sqrt(7)"), ("sqrt(7)", "-sqrt(5)"), "regression: a·b = √35 − √35 = 0"),
    (("sqrt(2)*10^(-9)", "10^(-9)"), ("10^(-9)", "-sqrt(2)*10^(-9)"), "regression: sehr kleine Vektoren, orthogonal"),
    (("1", "0"), ("1", "1000000"), "regression: fast orthogonal ist nicht orthogonal"),
    (("10^(-9)", "10^(-9)"), ("10^(-9)", "0"), "regression: sehr kleine Vektoren, nicht orthogonal"),
]
for (xa, xb, source) in R_PAR + R_ORTH:
    ta, a = rv(*xa)
    tb, b = rv(*xb)
    if (xa, xb, source) in R_PAR:
        add("istparallel", f"istparallel({ta},{tb})", source, {"bool": r_parallel(a, b)})
    else:
        add("istorthogonal", f"istorthogonal({ta},{tb})", source, {"bool": r_orth(a, b)})
    add("vwinkel", f"vwinkel({ta},{tb})", source, r_val(r_angle(a, b)))
    checks = [r_val(r_norm(a), "Betrag |a|"), r_val(r_norm(b), "Betrag |b|"),
              r_val(0 if r_orth(a, b) else r_dot(a, b), "Skalarprodukt"), r_val(r_angle(a, b), "Winkel φ (°)"),
              {"label": "orthogonal?", "bool": r_orth(a, b)}, {"label": "parallel?", "bool": r_parallel(a, b)}]
    if len(a) == 3:
        c = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
        checks.append(r_val(0 if r_parallel(a, b) else r_norm(c), "Parallelogramm A"))
    add("vektoren", f"vektoren({ta},{tb})", source, *checks)
ta, a = rv("1", "sqrt(3)")
tb, b = rv("-sqrt(3)", "-3")
add("vwinkel", f"vwinkel({ta},{tb})", "regression: antiparallel mit Wurzelkomponenten, φ = 180°", r_val(r_angle(a, b)))
add("istparallel", f"istparallel({ta},{tb})", "regression: k = −√3", {"bool": r_parallel(a, b)})

# ------------------------------------------------------------------------------ output
def main() -> int:
    text = json.dumps(VECTORS, ensure_ascii=False, indent=1) + "\n"
    counts: dict[str, int] = {}
    for v in VECTORS:
        counts[v["fn"]] = counts.get(v["fn"], 0) + 1
    if "--check" in sys.argv:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print("JSON is up to date" if same else "JSON DIFFERS from this script")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.name}: {len(VECTORS)} vectors")
    for fn in sorted(counts):
        print(f"  {fn}: {counts[fn]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
